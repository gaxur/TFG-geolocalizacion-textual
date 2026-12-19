"""Compone una entrega nueva e inactiva desde el exterior verificado, sin permisos ni datos."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0 import pgx_campaign as campaign
from src.tfg_phase0.development_dialogue_profile import ENVIRONMENT, file_sha, read_profile


def build(base, destination, *, source=ROOT):
    base = base.resolve(strict=True)
    parent = read_profile(base, expected=campaign.PARENT, environment=ENVIRONMENT)
    if (destination.resolve() != destination or destination.is_relative_to(base)
            or destination.exists() or destination.is_symlink()):
        raise ValueError("Se requiere un destino nuevo, separado del perfil instalado")
    destination.mkdir(mode=0o700)

    def put(name, raw):
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".py"):
            compile(raw, name, "exec")
        with target.open("xb") as stream:
            stream.write(raw)
        return sha256(raw).hexdigest()

    put(campaign.ORIGIN, (base / "config/dialogue-exterior-development.json").read_bytes())
    # El tercer intento de campaña también pide redacción libre a DQ-Pilot.
    # El catálogo del piloto permanece únicamente en la entrega de desarrollo.
    adaptations = {
        "backend/atlas_api/dialogue_sessions.py": (b"ATLAS_DEVELOPMENT_DIALOGUE_SHA256", campaign.VARIABLE.encode()),
        "scripts/pgx_exterior.py": (b"development-local-photo-pool/v1", b"campaign-local-photo-pool/v1"),
    }
    files = {}
    for name in sorted(parent["files"].keys() | set(campaign.OVERLAY) | {campaign.BINDING}):
        if name == campaign.BINDING:
            raw = Path(__file__).with_name("alcance_campana.py").read_bytes()
        elif name in campaign.OVERLAY:
            raw = (source / name).read_bytes()
        else:
            raw = (base / name).read_bytes()
            if sha256(raw).hexdigest() != parent["files"][name]:
                raise ValueError(f"Origen alterado en {name}")
            if name in adaptations:
                before, after = adaptations[name]
                if raw.count(before) != 1:
                    raise ValueError(f"Adaptación ambigua en {name}")
                raw = raw.replace(before, after)
            if name == "backend/atlas_api/dialogue_sessions.py":
                selection = (b'            if maximum == 3 and len(previous) == 2:\n'
                             b'                recovery["contingency"] = True\n')
                if raw.count(selection) != 1:
                    raise ValueError("No se reconoce la selección de catálogo del perfil padre")
                raw = raw.replace(selection, b"")
        files[name] = put(name, raw)
    for name, pin in {**parent["pgx_dq_files"], **parent["pgx_osm_files"],
                      "config/visual_quality_gate_v1.json": file_sha(source / "config/visual_quality_gate_v1.json")}.items():
        if put(name, (base / name).read_bytes()) != pin:
            raise ValueError(f"Configuración divergente en {name}")
    document = campaign.profile_document(parent, files)
    return put(campaign.PROFILE, (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False)+"\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    print(build(args.base, args.destino.absolute()))
