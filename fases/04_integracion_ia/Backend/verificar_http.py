#!/usr/bin/env python3
"""Consulta HTTP del piloto de dos galerías, con o sin frontend y transformación."""

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

GALLERIES = {"madrid-50m": 253, "madrid-25m": 1115}
RETRIEVAL = "/api/v1/retrievals"


def call(base, method, path, body=None, *, request_id):
    raw = None if body is None else json.dumps(body).encode()
    request = Request(base + path, data=raw, method=method,
                      headers={"Content-Type": "application/json", "X-Request-ID": request_id})
    try:
        response = urlopen(request, timeout=45)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.headers.get("X-Request-ID"), json.loads(response.read())


def payload(query_id, gallery, mode="no_llm"):
    return {
        "schema_version": "1.0", "contract_version": "atlas-experimental-retrieval-request-v2",
        "query": {"query_id": query_id, "language": "es",
                  "text": "Estoy en una plaza urbana amplia rodeada de edificios y calles estrechas"},
        "gallery_id": gallery, "processing_mode": mode, "top_k": 10,
    }


def rows(document, gallery, mode):
    if len(document["retrievals"]) != 1:
        raise RuntimeError("Se esperaba una única galería")
    item = document["retrievals"][0]
    values = [(r["candidate_id"], r["rank"], r["cosine_similarity"], r["latitude"], r["longitude"])
              for r in item["results"]]
    if (item["gallery_id"] != gallery or item["gallery_count"] != GALLERIES[gallery]
            or document["processing"]["mode"] != mode
            or [r[1] for r in values] != list(range(1, 11)) or len({r[0] for r in values}) != 10
            or not all(-90 <= r[3] <= 90 and -180 <= r[4] <= 180 and -1 <= r[2] <= 1 for r in values)):
        raise RuntimeError("Galería, coordenadas, puntuaciones o Top-10 incompatibles con la consulta")
    return values


def verify(base, *, api_only=False):
    request_id = "mvp1-smoke" if api_only else "mvp3-smoke"

    def read(path, body=None, expected=200):
        status, echoed, data = call(base, "GET" if body is None else "POST", path, body, request_id=request_id)
        if status != expected or echoed != request_id:
            raise RuntimeError(f"Estado HTTP o X-Request-ID inesperado en {path} (HTTP {status})")
        return data

    report = {}
    if not api_only:
        with urlopen(base + "/", timeout=10) as response:
            if response.status != 200 or b'id="app"' not in response.read():
                raise RuntimeError("No se encontró el frontend en el origen de la API")
        report["same_origin_frontend"] = True
    report["live"] = read("/api/v1/health/live")
    report["ready"] = read("/api/v1/health/ready")
    capabilities = read("/api/v1/capabilities")
    galleries = {item["gallery_id"]: item["candidate_count"] for item in capabilities["galleries"]}
    if galleries != GALLERIES or len(capabilities["galleries"]) != len(GALLERIES):
        raise RuntimeError("El perfil no corresponde al piloto de dos galerías")
    report["galleries"] = galleries
    if api_only:
        report["capabilities"] = capabilities
    for gallery in galleries:
        size = gallery.removeprefix("madrid-")
        request = payload("mvp-" + size, gallery)
        original = rows(read(RETRIEVAL, request), gallery, "no_llm")
        repeated = rows(read(RETRIEVAL, request), gallery, "no_llm")
        if repeated != original:
            raise RuntimeError(f"Ranking no reproducible para {gallery}")
        report[f"case_{size}_no_llm"] = dict(requested_k=10, returned=len(original), rows=original)
        if not api_only:
            transformed = read(RETRIEVAL, payload("mvp-llm-" + size, gallery, "with_llm"))
            result = rows(transformed, gallery, "with_llm")
            report[f"case_{size}_with_llm"] = dict(returned=len(result), processing=transformed["processing"])
    read(RETRIEVAL, dict(payload("mvp-invalid", "madrid-50m"), top_k=0), expected=422)
    read(RETRIEVAL, payload("mvp-missing", "missing"), expected=422)
    return dict(report, status="pass", repeated_ranking_identical=True, request_id_propagated=True,
                coordinates_valid=True, invalid_request_status=422, missing_gallery_status=422)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--api-only", action="store_true", help="Solo consultas sin transformación y sin frontend")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(args.base_url.rstrip("/"), api_only=args.api_only), ensure_ascii=False, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data + "\n", encoding="utf-8")
    print(data)


if __name__ == "__main__":
    main()
