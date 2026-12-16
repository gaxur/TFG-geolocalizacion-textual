"""Egreso de Atlas por dos nombres TLS. Sin ruta al host ni claves de la cuenta."""
from contextlib import ExitStack
import errno
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import select
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time

HOSTS = ("auth.openai.com", "chatgpt.com")
CONTROL = Path("/run/atlas-tfg-egreso/entrada")
LIMIT = threading.BoundedSemaphore(16)


def require(ok):
    if not ok:
        raise ValueError("Egreso de Atlas fuera de contrato")


def resolve(resolver, name):
    """Solo estas dos consultas A fijas salen al DNS de PGX."""
    require(name in HOSTS)
    result = subprocess.run(
        ["/usr/bin/dig", "+short", "+tcp", "+time=2", "+tries=1", "@" + str(IPv4Address(resolver)), name, "A"],
        capture_output=True, check=True, timeout=4, text=True, env={"PATH": "/usr/bin:/bin", "HOME": "/"},
    )
    ips = [IPv4Address(row) for row in result.stdout.splitlines() if row and not row.endswith(".")]
    require(ips and all(ip.is_global and not ip.is_multicast for ip in ips))
    return list(dict.fromkeys(map(str, ips)))


def dns_reply(data, names):
    """Responde localmente a A, sin reenviar datos del cliente ni aceptar recursión."""
    require(17 <= len(data) <= 1024)
    key, flags, count, answers, extra, _ = struct.unpack("!6H", data[:12])
    require(count == 1 and not (flags & 0xf800) and answers == extra == 0)
    end = data.index(b"\0", 12) + 1
    kind, family = struct.unpack("!2H", data[end:end+4])
    question = data[12:end+4]
    labels = data[12:end].lower()
    for name in HOSTS:
        encoded = b"".join(bytes([len(part)]) + part.encode("ascii") for part in name.split(".")) + b"\0"
        if family == 1 and labels == encoded:
            answer = b""
            if kind == 1:
                answer = struct.pack("!HHHIH", 0xc00c, 1, 1, 15, 4) + socket.inet_aton(names[name])
            return struct.pack("!6H", key, 0x8180, 1, bool(answer), 0, 0) + question + answer
    return struct.pack("!6H", key, 0x8185, 1, 0, 0, 0) + question


def take(channel, size):
    require(0 < size <= 18432)
    block = channel.recv(size, socket.MSG_WAITALL)
    require(len(block) == size)
    return block


def hello(channel, names):
    """OpenSSL lee SNI en memoria. Nunca se emiten bytes TLS ni certificados locales."""
    found = []

    def inspect(_, name, __):
        found.append(name)
        return ssl.ALERT_DESCRIPTION_ACCESS_DENIED

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.sni_callback = inspect
    incoming = ssl.MemoryBIO()
    handshake = context.wrap_bio(incoming, ssl.MemoryBIO(), server_side=True)
    raw = bytearray()
    for _ in range(4):
        header = take(channel, 5)
        require(header[:2] == b"\x16\x03")
        raw.extend(header + take(channel, int.from_bytes(header[3:], "big")))
        incoming.write(raw[-(5 + int.from_bytes(header[3:], "big")):])
        try:
            handshake.do_handshake()
        except ssl.SSLWantReadError:
            continue
        except ssl.SSLError:
            break
    require(len(found) == 1 and found[0] in HOSTS and names[found[0]] == channel.getsockname()[0])
    return found[0], raw


def exchange(channel, resolver, names):
    channel.settimeout(6)
    if channel.getsockname()[1] == 53:
        size = int.from_bytes(take(channel, 2), "big")
        require(size <= 1024)
        response = dns_reply(take(channel, size), names)
        channel.sendall(len(response).to_bytes(2, "big") + response)
        return
    name, initial = hello(channel, names)
    # La dirección del bucle local solo identifica el servicio. La salida se resuelve de nuevo.
    for address in resolve(resolver, name):
        try:
            upstream = socket.create_connection((address, 443), timeout=5)
            break
        except OSError:
            continue
    else:
        return
    with upstream:
        upstream.sendall(initial)
        deadline = time.monotonic() + 1800
        while time.monotonic() < deadline:
            ready = select.select([channel, upstream], [], [], 90)[0]
            if not ready:
                return
            for source in ready:
                chunk = source.recv(65536)
                if not chunk:
                    return
                (channel if source is upstream else upstream).sendall(chunk)


ERRORS = (OSError, ValueError, struct.error, subprocess.SubprocessError)


def handle(channel, resolver, names):
    try:
        with channel:
            exchange(channel, resolver, names)
    except ERRORS:
        pass
    finally:
        LIMIT.release()


def endpoints(resolver, names):
    return [(resolver, 53, socket.SOCK_DGRAM), (resolver, 53, socket.SOCK_STREAM),
            *((address, 443, socket.SOCK_STREAM) for address in sorted(set(names.values())))]


def check_isolation(config):
    """Comprobación adicional del canal local. No se acepta un timeout como veto."""
    require(config["allow_https"] == list(HOSTS))
    devices = Path("/proc/self/net/dev").read_text().splitlines()[2:]
    require([row.partition(":")[0].strip() for row in devices] == ["lo"])
    require(len(Path("/proc/self/net/route").read_text().splitlines()) == 1)
    for probe in config["deny_probes"].values():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as channel:
            channel.settimeout(3)
            require(channel.connect_ex((probe["address"], probe["port"])) == errno.ENETUNREACH)
    # La consulta reservada nunca debe reenviarse. Exigir REFUSED con el mismo ID.
    question = (os.urandom(2) + struct.pack("!5H", 0x0100, 1, 0, 0, 0)
                + b"\x05atlas\x07invalid\0" + struct.pack("!HH", 1, 1))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as channel:
        channel.settimeout(3)
        channel.connect((config["resolver"], 53))
        channel.send(question)
        require(channel.recv(1025) == dns_reply(question, {}))
    # Solo cuenta el cierre del canal. Un certificado ajeno o un timeout es un fallo.
    tls = ssl.create_default_context()
    for host in HOSTS:
        with socket.create_connection((host, 443), timeout=5) as channel:
            try:
                with tls.wrap_socket(channel, server_hostname="atlas.invalid"):
                    raise ValueError("SNI ajeno aceptado")
            except (ssl.SSLEOFError, ConnectionResetError):
                pass
    print(json.dumps(dict(loopback_only=True, direct_unreachable=2, dns_refused=True, sni_rejected=2)))


def deliver(control, resolver, names, original):
    """Solo en un namespace recién creado, con lo como única interfaz."""
    require(os.stat("/proc/self/ns/net").st_ino != original and socket.if_nameindex() == [(1, "lo")])
    require(set(names) == set(HOSTS))
    for ip in names.values():
        require(IPv4Address(ip).is_global and not IPv4Address(ip).is_multicast)
    def ip(*args):
        subprocess.run(["/usr/sbin/ip", *args], check=True, timeout=4)
    ip("link", "set", "lo", "up")
    with ExitStack() as stack:
        fds = []
        for address, port, kind in endpoints(resolver, names):
            if kind == socket.SOCK_STREAM:
                ip("address", "add", str(IPv4Address(address)) + "/32", "dev", "lo")
        for address, port, kind in endpoints(resolver, names):
            channel = stack.enter_context(socket.socket(socket.AF_INET, kind))
            channel.bind((address, port))
            if kind == socket.SOCK_STREAM:
                channel.listen(16)
            fds.append(channel.fileno())
        link = stack.enter_context(socket.socket(socket.AF_UNIX))
        link.settimeout(6)
        link.connect(str(control))
        socket.send_fds(link, [json.dumps(names).encode()], fds)
        require(link.recv(1) == b"1")


def receive(control, resolver, uid):
    with socket.socket(socket.AF_UNIX) as server:
        server.settimeout(25)
        server.bind(str(control))
        server.listen(1)
        link, _ = server.accept()
        control.unlink()
        with link:
            link.settimeout(6)
            _, peer, _ = struct.unpack("3i", link.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            require(peer == uid)
            raw, fds, flags, _ = socket.recv_fds(link, 1024, 4)
            names = json.loads(raw)
            require(not flags and set(names) == set(HOSTS))
            channels = [socket.socket(fileno=fd) for fd in fds]
            require([(s.getsockname()[0], s.getsockname()[1], s.type) for s in channels] == endpoints(resolver, names))
            for name in HOSTS:
                require(names[name] in resolve(resolver, name))
            link.sendall(b"1")
    return channels, names


def serve(control, resolver, uid=0):
    channels, names = receive(control, resolver, uid)
    while True:
        for listener in select.select(channels, [], [])[0]:
            try:
                if listener.type == socket.SOCK_DGRAM:
                    query, peer = listener.recvfrom(1025)
                    listener.sendto(dns_reply(query, names), peer)
                    continue
                client, _ = listener.accept()
                if not LIMIT.acquire(blocking=False):
                    client.close()
                    continue
                threading.Thread(target=handle, args=(client, resolver, names), daemon=True).start()
            except ERRORS:
                continue


if __name__ == "__main__":
    os.umask(0o077)
    action, dns, *args = sys.argv[1:]
    if action == "--servir" and not args:
        require(os.getuid() == os.geteuid() and os.getuid() not in {0, 994, 995, 996, 1000})
        serve(CONTROL, dns)
    elif action == "--entregar" and len(args) == 2:
        deliver(CONTROL, dns, json.loads(args[0]), int(args[1]))
    elif action == "--verificar" and not args:
        require(os.getuid() == os.geteuid() == 995)
        config = json.loads(Path(dns).read_bytes())
        require(os.path.samefile("/proc/self/ns/net", config["network_namespace"])
                and os.stat("/proc/self/ns/net").st_ino != config["host_namespace_inode"])
        check_isolation(config)
    else:
        sys.exit(2)
