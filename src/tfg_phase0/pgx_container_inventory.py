"""Veto Atlas de contenedores con una operación de telemetría fija."""

import http.client
import os
from pathlib import Path
import socket
from socketserver import StreamRequestHandler, UnixStreamServer
import stat

from .pgx_supervisor_dispatch import decode, must, peer_uid


DOCKER_SOCKET = "/run/docker.sock"
CONTAINER_MARKERS = ("dq-pilot", "crosstext2loc", "dialogue-worker")
MAX_INVENTORY = 4 * 1024**2
QUERY = b"check-container-veto\n"
RESULT = {b"clear\n": True, b"busy\n": False}


class DockerInventory(http.client.HTTPConnection):
    def __init__(self):
        super().__init__("localhost", timeout=3)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(DOCKER_SOCKET)

    def pipeline_absent(self):
        """Coteja los mismos nombres e imágenes que la guarda histórica."""
        try:
            self.request("GET", "/containers/json?all=0", headers={"Connection": "close"})
            response = self.getresponse()
            must(response.status == 200 and response.headers.get_content_type() == "application/json",
                 "PGX_CONTAINER_INVENTORY_UNAVAILABLE")
            raw = response.read(MAX_INVENTORY + 1)
            must(len(raw) <= MAX_INVENTORY, "PGX_CONTAINER_INVENTORY_INVALID")
            rows = decode(raw)
            must(isinstance(rows, list), "PGX_CONTAINER_INVENTORY_INVALID")
            clear = True
            for row in rows:
                must(isinstance(row, dict) and isinstance(row.get("Image"), str)
                     and isinstance(row.get("Names"), list)
                     and all(isinstance(name, str) for name in row["Names"]), "PGX_CONTAINER_INVENTORY_INVALID")
                # Incluye el caso de nombres cualificados y de imágenes con tag.
                clear = clear and not any(marker in value.casefold()
                                          for value in [row["Image"], *row["Names"]]
                                          for marker in CONTAINER_MARKERS)
            return clear
        finally:
            self.close()


def pipeline_absent(endpoint, *, telemetry_uid):
    """Usado por el supervisor sin acceso al socket del daemon."""
    location = Path(endpoint)
    info = location.lstat()
    must(location.is_absolute() and location.parent.resolve(strict=True) == location.parent
         and stat.S_ISSOCK(info.st_mode) and info.st_uid == telemetry_uid
         and stat.S_IMODE(info.st_mode) == 0o660, "PGX_CONTAINER_TELEMETRY_UNTRUSTED")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(4)
        connection.connect(str(location))
        must(peer_uid(connection) == telemetry_uid, "PGX_CONTAINER_TELEMETRY_PEER_MISMATCH")
        connection.sendall(QUERY)
        with connection.makefile("rb") as stream:
            response = stream.readline(len(b"unavailable\n") + 1)
    must(response in RESULT, "PGX_CONTAINER_INVENTORY_UNAVAILABLE")
    return RESULT[response]


def serve(endpoint, supervisor_uid, *, inventory_factory=DockerInventory, authorize_peer=None):
    """En un contexto de telemetría separado, expone solo el veredicto."""
    location = Path(endpoint)
    parent = location.parent.lstat()
    must(location.is_absolute() and location.parent.resolve(strict=True) == location.parent
         and stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.geteuid()
         and parent.st_mode & 0o2000 and not parent.st_mode & 0o027, "PGX_CONTAINER_TELEMETRY_UNTRUSTED")

    class Handler(StreamRequestHandler):
        timeout = 2

        def handle(self):
            if peer_uid(self.connection) != supervisor_uid:
                return
            if authorize_peer is not None and not authorize_peer(self.connection):
                return
            try:
                if self.rfile.readline(len(QUERY) + 1) != QUERY:
                    return
            except OSError:
                return
            try:
                clear = inventory_factory().pipeline_absent()
            except (OSError, ValueError, http.client.HTTPException):
                verdict = b"unavailable\n"
            else:
                verdict = b"clear\n" if clear else b"busy\n"
            self.wfile.write(verdict)

    must(not location.exists() and not location.is_symlink(), "PGX_CONTAINER_TELEMETRY_UNTRUSTED")
    with UnixStreamServer(str(location), Handler) as server:
        location.chmod(0o660)
        identity = location.lstat()
        try:
            server.serve_forever()
        finally:
            if location.lstat() == identity:
                location.unlink()
