#!/usr/bin/env python3
"""Comprueba la red aprobada desde el UID y namespace efectivos del observador."""

import argparse
import errno
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import socket
import ssl
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, must


DOMAIN = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
MANAGER_SOCKETS = (Path("/run/docker.sock"), Path("/run/systemd/private"),
                   Path("/run/user/1000/bus"), Path("/run/user/1000/systemd/private"))


def load_config(path):
    settings = decode(bounded_file(path, 0))
    must(isinstance(settings, dict)
         and settings.keys() == {"observer_uid", "network_namespace", "host_namespace_inode", "resolver",
                                 "allow_https", "deny_probes"}
         and type(settings["observer_uid"]) is int and settings["observer_uid"] > 0
         and type(settings["host_namespace_inode"]) is int and settings["host_namespace_inode"] > 0
         and Path(settings["network_namespace"]).is_absolute(), "PGX_EGRESS_CONFIG_INVALID")
    ip_address(settings["resolver"])
    hosts = settings["allow_https"]
    must(isinstance(hosts, list) and hosts and all(isinstance(host, str) and DOMAIN.fullmatch(host) for host in hosts)
         and len(set(hosts)) == len(hosts), "PGX_EGRESS_CONFIG_INVALID")
    probes = settings["deny_probes"]
    must(isinstance(probes, dict) and probes.keys() == {"lan", "outside_allowlist"}, "PGX_EGRESS_CONFIG_INVALID")
    for kind, probe in probes.items():
        must(isinstance(probe, dict) and probe.keys() == {"address", "port"}
             and type(probe["port"]) is int and 0 < probe["port"] <= 65535, "PGX_EGRESS_CONFIG_INVALID")
        address = ip_address(probe["address"])
        must(not address.is_loopback and not address.is_unspecified and not address.is_multicast
             and address.is_global == (kind == "outside_allowlist"), "PGX_EGRESS_CONFIG_INVALID")
    return settings


def verify(settings):
    must(os.getuid() == os.geteuid() == settings["observer_uid"]
         and os.path.samefile("/proc/self/ns/net", settings["network_namespace"])
         and Path("/proc/self/ns/net").stat().st_ino != settings["host_namespace_inode"], "PGX_EGRESS_CONTEXT_DIVERGENT")
    nameservers = [line.split()[1] for line in Path("/etc/resolv.conf").read_text().splitlines()
                   if line.split()[:1] == ["nameserver"]]
    must(nameservers == [settings["resolver"]], "PGX_EGRESS_RESOLVER_DIVERGENT")
    for path in MANAGER_SOCKETS:
        try:
            path.stat()
        except (FileNotFoundError, PermissionError):
            continue
        must(False, "PGX_EGRESS_MANAGER_VISIBLE")
    tls = ssl.create_default_context()
    for host in settings["allow_https"]:
        addresses = tuple(dict.fromkeys(info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)))
        must(addresses and all(ip_address(address).is_global for address in addresses), "PGX_EGRESS_DNS_DIVERGENT")
        for address in addresses[:4]:
            try:
                with socket.create_connection((address, 443), timeout=5) as raw:
                    with tls.wrap_socket(raw, server_hostname=host):
                        break
            except OSError:
                continue
        else:
            must(False, "PGX_EGRESS_TLS_UNVERIFIED")
    for probe in settings["deny_probes"].values():
        try:
            connection = socket.create_connection((probe["address"], probe["port"]), timeout=3)
        except TimeoutError:
            continue
        except OSError as error:
            must(error.errno in {errno.EACCES, errno.EPERM, errno.ENETUNREACH, errno.EHOSTUNREACH},
                 "PGX_EGRESS_DENIAL_UNVERIFIED")
            continue
        with connection:
            must(False, "PGX_EGRESS_UNEXPECTED_CONNECTION")
    return {"https_verified": len(settings["allow_https"]), "negative_probes": len(settings["deny_probes"]),
            "resolver_verified": True, "manager_sockets_hidden": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--check-config", action="store_true")
    args = parser.parse_args()
    settings = load_config(args.config)
    result = {"config_validated": True} if args.check_config else verify(settings)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
