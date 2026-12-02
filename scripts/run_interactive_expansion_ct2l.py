"""Worker nativo de la galería conjunta dentro del contenedor CT2L."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.validate_expansion_gallery import rank_in_worker
from src.tfg_phase0.expansion_profile import ExpansionProfile


def main():
    profile_path, image, utils_sha, text_runtime, operation_sha = sys.argv[1:]
    output = Path("/run-output")
    expected = json.loads((output / "expected.json").read_bytes())
    binding = expected["input"]
    profile = ExpansionProfile(Path.cwd(), Path(profile_path), expected["configuration_sha256"])
    if binding["catalog_identity"] != profile.area["catalog_identity"]:
        raise ValueError("El worker recibió un catálogo distinto al de la sesión")
    rank_in_worker(profile.catalog.parent.parent, None, image, utils_sha, None, text_runtime,
                   output=output / "expanded-ranking.json", query=binding["text"],
                   manifests=profile.manifests, deep_validate=False,
                   evidence={"operation_sha256": operation_sha,
                             "profile_sha256": profile.seal,
                             "catalog_identity": binding["catalog_identity"],
                             "query_id": binding["query_id"]})


if __name__ == "__main__":
    main()
