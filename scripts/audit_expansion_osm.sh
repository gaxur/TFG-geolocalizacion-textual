#!/usr/bin/env bash
# Audita dos recortes del PBF con el runtime cartográfico instalado.
set -euo pipefail

if (($# < 3 || $# > 4)) || [[ ${4:-} != "" && ${4:-} != "--stage" ]]; then
  printf '%s\n' "Uso: $0 PBF AUDITORIA_BASE_JSON DIRECTORIO_NUEVO [--stage]" >&2
  exit 2
fi
pbf=$(realpath "$1")
audit=$(realpath "$2")
mkdir "$3"
output=$(realpath "$3")
centre=$(jq -er '.regions.centro.mapillary_required_bbox_with_100m_margin | [.west,.south,.east,.north] | join(",")' "$audit")
retiro=$(jq -er '.regions.retiro.mapillary_required_bbox_with_100m_margin | [.west,.south,.east,.north] | join(",")' "$audit")
image=tfg-f4-osm-carto-arm64:ubuntu24.04
docker image inspect "$image" --format '{{.Id}}' > "$output/runtime-image.txt"

docker run --rm --pull never --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --cpus 1 --memory 4g --memory-swap 4g \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,nosuid,nodev,size=256m \
  -v "$pbf:/source.pbf:ro" -v "$output:/out:rw" --entrypoint /bin/bash "$image" -c '
set -euo pipefail
osmium fileinfo -j /source.pbf > /out/osm-header.json
for region in centro retiro; do
  if [ "$region" = centro ]; then bbox=$1; else bbox=$2; fi
  start=$SECONDS
  osmium extract -b "$bbox" -s complete_ways /source.pbf -o "/tmp/$region.pbf"
  osmium fileinfo -j -e "/tmp/$region.pbf" > "/out/osm-$region-inventory.json"
  osmium export -f geojsonseq "/tmp/$region.pbf" -o "/tmp/$region.geojsonseq"
  if [ "$3" = "--stage" ]; then cp "/tmp/$region.pbf" "/out/$region-source.osm.pbf"; fi
  python3 - "$region" "$bbox" "$((SECONDS - start))" "$3" <<'"'"'PY'"'"'
from collections import Counter
from pathlib import Path
import json
import sys

region, bbox, seconds, option = sys.argv[1:]
counts, tags = Counter(), Counter()
with Path(f"/tmp/{region}.geojsonseq").open() as stream:
    for line in stream:
        feature = json.loads(line.lstrip("\x1e"))
        kind = feature["geometry"]["type"]
        props = feature["properties"]
        counts[kind] += 1
        for key, value in (("place", "square"), ("leisure", "park"), ("leisure", "garden"), ("natural", "tree")):
            if props.get(key) == value:
                tags[f"{key}={value}/{kind}"] += 1
        for key in ("building", "highway"):
            if key in props:
                tags[f"{key}/*/{kind}"] += 1
if option == "--stage":
    with Path(f"/tmp/{region}.geojsonseq").open() as source, Path(f"/out/{region}-osm-semantic.geojsonl").open("x") as output:
        for line in source:
            feature = json.loads(line.lstrip("\x1e"))
            props = feature["properties"]
            if (props.get("place") == "square" or props.get("leisure") in ("park", "garden")
                    or feature["geometry"]["type"] == "LineString" and "highway" in props):
                output.write(json.dumps(feature, separators=(",", ":"), ensure_ascii=False) + "\n")
data = dict(bbox_wgs84=[float(value) for value in bbox.split(",")], elapsed_seconds=int(seconds),
            geometry_counts=counts, tagged_features=tags, extract_bytes=Path(f"/tmp/{region}.pbf").stat().st_size)
Path(f"/out/osm-{region}-geometry.json").write_text(json.dumps(data, indent=2) + "\n")
PY
done
' audit "$centre" "$retiro" "${4:-}"
