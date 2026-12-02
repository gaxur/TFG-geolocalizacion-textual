#!/usr/bin/env python3
"""Expone el veredicto fijo de contenedores al supervisor Atlas."""

import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.pgx_container_inventory import serve
from src.tfg_phase0.pgx_restricted_launcher import SUPERVISOR_CGROUP, supervisor_peer
from src.tfg_phase0.pgx_supervisor_dispatch import must


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supervisor-uid", type=int, required=True)
    options = parser.parse_args()
    must(os.getuid() == os.geteuid() == 0 and options.supervisor_uid > 0, "PGX_INVALID_TELEMETRY_IDENTITY")

    def authorize(connection):
        return supervisor_peer(connection, SUPERVISOR_CGROUP)

    serve("/run/atlas-tfg-container-inventory/veto.sock", options.supervisor_uid, authorize_peer=authorize)


if __name__ == "__main__":
    main()
