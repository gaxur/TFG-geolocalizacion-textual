"""Pasarela Unix de una consulta personal y de su única rama manual autorizada."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
from uuid import UUID

import httpx
import uvicorn
from starlette.applications import Starlette
from starlette.background import BackgroundTask
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route


def fail(status, code, message):
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def gateway(case, branch_dir, branch, legacy_socket, *, published_origin=None, clarify_answer=None):
    start = json.loads((case / "start-request.json").read_bytes())
    parent = str(UUID(start["id"]))
    branch = str(UUID(branch))
    if parent == branch or start["mode"] != "normal":
        raise ValueError("Expediente personal divergente.")
    sessions = "/api/v1/dialogue/sessions/"
    start_path = "/api/v1/dialogue/interactive/sessions"
    ids = {parent, branch}
    fixed_read = {"/api/v1/health/ready", "/api/v1/health/live", "/api/v1/dialogue/settings"}

    def branch_view(binding):
        return (isinstance(binding, dict) and binding.get("id") == branch and binding.get("parent_id") == parent
                and binding.get("manual") is True and binding.get("official") is False)

    def branch_exists():
        try:
            checkpoint = json.loads((branch_dir / "expanded/sessions" / f"{parent}.json").read_bytes())
        except FileNotFoundError:
            return False
        return branch_view(checkpoint.get("personal_branch"))

    def public_review(review):
        keys = {"round", "source", "units", "raw_output", "source_sha256", "output_sha256", "offer_sha256"}
        if (not isinstance(review, dict) or not keys <= review.keys() or type(review["round"]) is not int
                or not isinstance(review["source"], str) or not isinstance(review["raw_output"], str)
                or not isinstance(review["units"], list) or not all(isinstance(t, str) for t in review["units"])
                or not all(isinstance(review[k], str) and re.fullmatch(r"[a-f0-9]{64}", review[k])
                           for k in ("source_sha256", "output_sha256", "offer_sha256"))):
            return None
        # Se publica únicamente la salida final de unidades estructuradas del traductor.
        try:
            blocks = json.loads(review["raw_output"])
        except ValueError:
            return None
        if not isinstance(blocks, list) or not blocks or not 0 <= review["round"] <= 3:
            return None
        # En las respuestas Flexible, Qwen puede devolver directamente las unidades del turno.
        if review["round"] > 0 and all(isinstance(item, dict) and "text" in item for item in blocks):
            blocks = [{"turn": review["round"], "units": blocks}]
        if not all(
                isinstance(block, dict) and set(block) == {"turn", "units"} and type(block["turn"]) is int
                and isinstance(block["units"], list) and block["units"] and all(
                    isinstance(unit, dict) and set(unit) <= {"text", "replaces"}
                    and unit.get("replaces", []) == []
                    and isinstance(unit.get("text"), str) and "<" not in unit["text"] and ">" not in unit["text"]
                    for unit in block["units"]) for block in blocks):
            return None
        return {key: review[key] for key in keys}

    def branch_stamp():
        return {"id": branch, "parent_id": parent, "manual": True, "official": False}

    def origin_for(request):
        # Nginx usa $host sin puerto. La pasarela contrasta el puerto publicado por el operador.
        headers = request.headers
        if (headers.getlist("host") != ["127.0.0.1"] or headers.getlist("x-forwarded-host") not in ([], ["127.0.0.1"])
                or headers.getlist("x-forwarded-proto") != ["http"]
                or headers.getlist("sec-fetch-site") != ["same-origin"]):
            return None
        if published_origin is not None:
            return published_origin if headers.getlist("origin") == [published_origin] else None
        lines = (case / "proxy.log").read_text().splitlines()
        for line in reversed(lines):
            match = re.fullmatch(r"Abrir (http://127\.0\.0\.1:[1-9][0-9]{0,4})/\?(?:start|session)=([\da-f-]{36})#dialogue", line)
            if match:
                origin = match[1]
                return origin if match[2] == parent and headers.getlist("origin") == [origin] else None
        return None

    async def upstream(uds, method, url, *, body=None, headers=None, stream=False):
        client = httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds=str(uds)),
                                   timeout=httpx.Timeout(25.0, connect=3, read=900))
        try:
            req = client.build_request(method, "http://localhost" + url, content=body, headers=headers)
            result = await client.send(req, stream=stream)
        except BaseException:
            await client.aclose()
            raise
        allowed = {k: v for k, v in result.headers.items() if k in
                   {"content-type", "cache-control", "x-content-type-options", "x-accel-buffering"}}
        if stream:
            async def close():
                await result.aclose()
                await client.aclose()
            return StreamingResponse(result.aiter_bytes(), status_code=result.status_code, headers=allowed,
                                     background=BackgroundTask(close))
        await client.aclose()
        return Response(result.content, status_code=result.status_code, headers=allowed)

    async def route(request: Request):
        missing = fail(404, "SESSION_NOT_FOUND", "No se encontró la sesión.")
        path = request.scope["path"]
        method = request.method
        if method not in {"GET", "HEAD", "POST"} or request.scope["raw_path"] != path.encode():
            return missing
        if request.headers.getlist("host") not in (["localhost"], ["127.0.0.1"]):
            return fail(403, "ORIGIN_DENIED", "Origen ajeno a esta pasarela local.")
        session_id, _, suffix = path.removeprefix(sessions).partition("/")
        known = path.startswith(sessions) and session_id in ids
        review = known and suffix == "personal-review"
        events = known and suffix == "events"
        query = request.scope["query_string"]
        if query and not (events and re.fullmatch(rb"after=[0-9]{1,15}", query)):
            return missing
        uri = path + ("?" + query.decode() if query else "")
        headers = {}
        body = None
        if method == "POST":
            if path != start_path and not (known and suffix in {"personal-review", "answers", "finish", "cancel"}):
                return missing
            origin = origin_for(request)
            if not origin:
                return fail(403, "ORIGIN_DENIED", "El envío requiere el navegador de esta pasarela local.")
            if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                return fail(415, "INVALID_CONTENT_TYPE", "Se requiere JSON.")
            data = bytearray()
            async for chunk in request.stream():
                if len(data) + len(chunk) > 16000:
                    return fail(413, "BODY_TOO_LARGE", "La petición excede el límite.")
                data.extend(chunk)
            body = bytes(data)
            try:
                fields = json.loads(body)
            except (UnicodeDecodeError, ValueError):
                return fail(400, "INVALID_JSON", "JSON no válido.")
            if not isinstance(fields, dict):
                return fail(400, "INVALID_JSON", "Se requiere un objeto JSON.")
            if path == start_path and (fields != start or any(type(v) is not bool for v in fields["modules"].values())):
                return fail(409, "SESSION_CONFLICT", "El inicio difiere del permiso de esta consulta.")
            if review and (set(fields) != {"round", "source_sha256", "output_sha256", "offer_sha256", "confirm"}
                           or fields["confirm"] is not True or type(fields["round"]) is not int or not 0 <= fields["round"] <= 3
                           or not all(isinstance(fields[k], str) and re.fullmatch(r"[a-f0-9]{64}", fields[k])
                                      for k in ("source_sha256", "output_sha256", "offer_sha256"))):
                return fail(422, "INVALID_REVIEW", "La confirmación debe identificar el texto y su ronda.")
            headers = {"Host": "127.0.0.1", "Origin": origin, "X-Forwarded-Host": origin.removeprefix("http://"),
                       "X-Forwarded-Proto": "http", "Sec-Fetch-Site": "same-origin", "Content-Type": "application/json"}
        elif path not in fixed_read and not (known and (
                not suffix or events or re.fullmatch(r"evidence/[0-2]/(?:[1-9]|10)", suffix))):
            return missing
        try:
            if known and session_id == branch and not branch_exists():
                return missing
            if (method == "POST" and known and suffix == "answers" and clarify_answer
                    and set(fields) == {"answer", "round"} and type(fields["round"]) is int
                    and isinstance(fields["answer"], str) and (note := clarify_answer(fields["answer"]))):
                directory = branch_dir if session_id == branch else case
                checkpoint = directory / "expanded/sessions" / f"{parent}.json"
                if checkpoint.exists():
                    state = json.loads(checkpoint.read_bytes())
                    turn = state["turns"][-1] if state["turns"] else None
                    # Una respuesta anterior se reenvía al controlador para su cotejo idempotente.
                    if (state["status"] == "awaiting_answer" and turn and turn["answer"] is None
                            and turn["round"] == fields["round"]):
                        return fail(422, "TEXT_CLARIFICATION_NEEDED", note)
            if review or (known and session_id == branch):
                uds = Path(json.loads((branch_dir / "endpoints.json").read_bytes())["uds"])
                response = await upstream(uds, method, uri, body=body, headers=headers, stream=events)
                if response.status_code < 300 and ((method == "GET" and not suffix) or method == "POST"):
                    view = json.loads(response.body)
                    if view["id"] != branch or not branch_view(view.get("personal_branch")) or not branch_exists():
                        return fail(502, "BRANCH_DIVERGENT", "La vista de la rama no corresponde a esta consulta.")
                    view["personal_branch"] = branch_stamp()
                    if "personal_review" in view:
                        approved = public_review(view.pop("personal_review"))
                        if approved:
                            view["personal_review"] = approved
                    return JSONResponse(view, status_code=response.status_code, headers={"Cache-Control": "no-store"})
                return response
            response = await upstream(legacy_socket, method, uri, body=body, headers=headers, stream=events)
            if method == "GET" and path == sessions + parent and response.status_code == 200:
                view = json.loads(response.body)
                if (view["id"] == parent and view["mode"] == "normal" and view["source"] == "supervised"
                        and view["status"] == "stopped" and view.get("stop_code") == "TEXT_UNVERIFIED"):
                    try:
                        uds = Path(json.loads((branch_dir / "endpoints.json").read_bytes())["uds"])
                        appendix = await upstream(uds, method, path)
                        if appendix.status_code == 200:
                            extra = json.loads(appendix.body)
                            if extra.get("id") == parent:
                                if branch_view(extra.get("personal_branch")) and branch_exists():
                                    view["personal_branch"] = branch_stamp()
                                elif approved := public_review(extra.get("personal_review")):
                                    view["personal_review"] = approved
                                return JSONResponse(view, headers={"Cache-Control": "no-store"})
                    except (FileNotFoundError, httpx.HTTPError):
                        pass
            return response
        except (FileNotFoundError, httpx.HTTPError):
            return fail(503, "BACKEND_UNAVAILABLE", "El controlador de esta sesión todavía no está disponible.")

    return Starlette(routes=[Route("/{path:path}", route, methods=["GET", "HEAD", "POST"])])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("case", "branch-dir", "legacy-socket", "listen"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--branch", type=UUID, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    app = gateway(args.case, args.branch_dir, str(args.branch), args.legacy_socket)
    sock = socket.socket(socket.AF_UNIX)
    sock.bind(str(args.listen))
    args.listen.chmod(0o600)
    uvicorn.Server(uvicorn.Config(app, access_log=False, proxy_headers=False)).run(sockets=[sock])


if __name__ == "__main__":
    main()
