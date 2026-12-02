#!/usr/bin/env bash
# Ejecuta Carto dentro del contenedor supervisado. Los activos de D004 son de solo lectura.
set -euo pipefail
export PGDATABASE=gis PGUSER=root HOME=/tmp PYTHONDONTWRITEBYTECODE=1
staging=$1
image_id=$2
carto=external/openstreetmap-carto-v5.9.0
source_dir=data/raw/osm/f4_sources/madrid-geofabrik-20261014
downloads=data/raw/osm/f4_renderer/osm-carto-v5.9.0/downloads
db=/var/lib/postgresql/16/expansion

python3 scripts/verify_f4_osm_pbf.py --pbf "$source_dir/source.osm.pbf" --provenance "$source_dir/provenance.json"
test -s "$carto/project.xml"
test ! -e "$db"
install -d -o postgres -g postgres "$db" /var/run/postgresql
runuser -u postgres -- /usr/lib/postgresql/16/bin/initdb -D "$db" --encoding=UTF8 --locale=C.UTF-8
runuser -u postgres -- /usr/lib/postgresql/16/bin/pg_ctl -D "$db" -o "-c listen_addresses='' -c jit=off" -w start
trap 'runuser -u postgres -- /usr/lib/postgresql/16/bin/pg_ctl -D "$db" -m fast -w stop' EXIT
runuser -u postgres -- createuser --username postgres --superuser root
createdb --username root gis
psql --username root -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION postgis; CREATE EXTENSION hstore;'

osm2pgsql --create --slim --drop --cache 2048 --number-processes 4 \
  --multi-geometry --hstore --style "$carto/openstreetmap-carto.style" \
  --tag-transform-script "$carto/openstreetmap-carto.lua" --database gis "$source_dir/source.osm.pbf"
psql -v ON_ERROR_STOP=1 -f "$carto/functions.sql"
psql -v ON_ERROR_STOP=1 -f "$carto/indexes.sql"
python3 scripts/import_carto_auxiliaries.py "$carto/scripts/get-external-data.py" \
  docker/f4-osm-carto-arm64/external-data.local.yml
psql -Atc "SELECT pg_database_size(current_database())" > /run-output/postgis-bytes.txt

for region in centro retiro; do
  SECONDS=0
  python3 scripts/render_f4_osm_images.py \
    --manifest "$staging/f1/$region-f1-50m.json" \
    --config "$staging/f1/$region-region.json" \
    --selection "$staging/f1/$region-f4-full-selection.json" \
    --source-dir "$source_dir" --carto-root "$carto" \
    --renderer-root "${3}/renderer" --downloads-dir "$downloads" \
    --operation-script scripts/run_expansion_carto_worker.sh \
    --operation-script scripts/import_carto_auxiliaries.py \
    --container-image-digest "$image_id" --output-root "${3}/raster" --no-resume-cache --reuse-map-style \
    > "/run-output/$region.result.json"
  printf '%s\n' "$SECONDS" > "/run-output/$region.wall-seconds.txt"
done
chown -R "$4:$5" /run-output
