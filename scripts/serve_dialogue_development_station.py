#!/usr/bin/env python3
"""Sirve la estación DQ-DEV.1 CPU-only; no carga ejecutores ni modelos."""
from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn

from backend.atlas_api.dialogue_development_main import create_development_app


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument('--cohort',type=Path,required=True);parser.add_argument('--session-root',type=Path,required=True);parser.add_argument('--host',default='127.0.0.1');parser.add_argument('--port',type=int,default=18768);args=parser.parse_args()
    if args.host not in {'127.0.0.1','localhost'}:raise ValueError('estación development solo admite loopback')
    app=create_development_app(cohort_path=args.cohort,session_root=args.session_root,enabled=True);uvicorn.run(app,host=args.host,port=args.port,workers=1,access_log=True);return 0
if __name__=='__main__':raise SystemExit(main())
