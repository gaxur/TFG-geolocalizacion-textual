const MAP_ASSETS_CONTRACT = 'madrid-map-assets-v1';
export const EXPANDED_REGION = 'madrid_centro_retiro';
export const EXPANDED_GALLERY = 'madrid-centro-retiro-50m';
const GALLERY_SIZES = Object.freeze({ 'madrid-25m': 25, 'madrid-50m': 50, [EXPANDED_GALLERY]: 50 });
const GALLERY_COUNTS = Object.freeze({ 'madrid-25m': 1115, 'madrid-50m': 253, [EXPANDED_GALLERY]: 1671 });

const isNumber = value => typeof value === 'number' && Number.isFinite(value);
const boundsKeys = ['north', 'south', 'east', 'west'];
const sameBounds = (left, right) => left && right
  && boundsKeys.every(key => isNumber(left[key]) && left[key] === right[key]);

function verifySubregions(regions, expected) {
  const names = ['centro', 'retiro'];
  if (!Array.isArray(regions) || !Array.isArray(expected) || regions.length !== 2 || expected.length !== 2
      || names.some(name => {
        const area = regions.find(region => region.id === name);
        return !area || !sameBounds(area.bbox, expected.find(region => region.id === name)?.bbox)
          || !(area.bbox.east > area.bbox.west && area.bbox.north > area.bbox.south);
      })) {
    throw new TypeError('Las regiones Centro y Retiro no corresponden al perfil ampliado.');
  }
}

export function validateMapAssetsManifest(document, searchArea) {
  if (document?.schema_version !== '1.0' || document?.contract_version !== MAP_ASSETS_CONTRACT) {
    throw new TypeError('Contrato de recursos cartográficos incompatible.');
  }
  if (document.region_id !== searchArea?.region_id || !['madrid_pilot', EXPANDED_REGION].includes(document.region_id)) {
    throw new TypeError('Los recursos cartográficos pertenecen a otra región.');
  }
  const bbox = document.region_bbox_wgs84;
  const expected = searchArea?.bbox;
  if (!sameBounds(bbox, expected)) {
    throw new TypeError('La bbox cartográfica no coincide exactamente con las capacidades de la API.');
  }
  if (!document.galleries || typeof document.galleries !== 'object') {
    throw new TypeError('El manifest cartográfico no contiene galerías.');
  }
  const expanded = document.region_id === EXPANDED_REGION;
  if (expanded) verifySubregions(document.subregions, searchArea.subregions);
  const galleryIds = expanded ? [EXPANDED_GALLERY] : ['madrid-25m', 'madrid-50m'];
  for (const galleryId of galleryIds) {
    const gallery = document.galleries[galleryId];
    if (!gallery || gallery.cell_size_m !== GALLERY_SIZES[galleryId] || gallery.candidate_count !== GALLERY_COUNTS[galleryId] || typeof gallery.geojson_file !== 'string' || !/^[a-z0-9-]+\.geojson$/.test(gallery.geojson_file) || !/^[0-9a-f]{64}$/.test(gallery.geojson_sha256 || '')) {
      throw new TypeError(`Metadatos de geometría inválidos para ${galleryId}.`);
    }
    if (!/^[0-9a-f]{64}$/.test(gallery.manifest_sha256 || '') ||
        gallery.manifest_sha256 !== gallery.expected_f4_manifest_sha256 ||
        (gallery.f4_manifest_sha256 && gallery.f4_manifest_sha256 !== gallery.expected_f4_manifest_sha256)) {
      throw new TypeError(`La geometría de ${galleryId} no corresponde al manifest comprometido por F4.`);
    }
    if (expanded && (gallery.manifest_sha256 !== searchArea.catalog_identity?.catalog_manifest_sha256
        || gallery.candidate_count !== searchArea.catalog_identity?.candidate_count)) {
      throw new TypeError('El catálogo visual difiere de la identidad fijada por la sesión.');
    }
  }
  return document;
}

export function validateCellGeoJSON(document, { galleryId, searchArea }) {
  const cellSize = GALLERY_SIZES[galleryId];
  if (!cellSize || document?.type !== 'FeatureCollection' || !Array.isArray(document.features)) {
    throw new TypeError(`GeoJSON de celdas inválido para ${galleryId}.`);
  }
  if (document.features.length !== GALLERY_COUNTS[galleryId]) {
    throw new TypeError(`El número de celdas no coincide con el catálogo ${galleryId}.`);
  }
  const seen = new Set();
  for (const feature of document.features) {
    const properties = feature?.properties;
    const ring = feature?.geometry?.type === 'Polygon' && feature.geometry.coordinates?.length === 1
      ? feature.geometry.coordinates[0]
      : null;
    if (!properties || properties.gallery_id !== galleryId || properties.cell_size_m !== cellSize ||
        typeof properties.candidate_id !== 'string' || !properties.candidate_id ||
        properties.candidate_key !== `${galleryId}:${properties.candidate_id}` ||
        feature.id !== properties.candidate_key || !ring || ring.length !== 5 ||
        JSON.stringify(ring[0]) !== JSON.stringify(ring[ring.length - 1]) || seen.has(properties.candidate_id)) {
      throw new TypeError(`Geometría de celda inválida en ${galleryId}.`);
    }
    const bbox = galleryId === EXPANDED_GALLERY
      ? searchArea.subregions?.find(region => region.id === properties.region)?.bbox : searchArea.bbox;
    if (!bbox) throw new TypeError(`Región de celda inválida: ${properties.candidate_id}.`);
    const { north, south, east, west } = bbox;
    for (const point of ring) {
      if (!Array.isArray(point) || point.length !== 2 || !isNumber(point[0]) || !isNumber(point[1]) ||
          point[0] < west - 1e-9 || point[0] > east + 1e-9 || point[1] < south - 1e-9 || point[1] > north + 1e-9) {
        throw new TypeError(`Coordenada de celda fuera de su región: ${properties.candidate_id}.`);
      }
    }
    seen.add(properties.candidate_id);
  }
  return document;
}

export function regionBoundaryGeoJSON(searchArea) {
  if (searchArea.region_id === EXPANDED_REGION) {
    return { type: 'FeatureCollection', features: searchArea.subregions.flatMap(({ id, bbox }) =>
      regionBoundaryGeoJSON({ region_id: id, bbox }).features) };
  }
  const { north, south, east, west } = searchArea.bbox;
  return {
    type: 'FeatureCollection',
    features: [{
      type: 'Feature',
      id: searchArea.region_id,
      properties: { region_id: searchArea.region_id },
      geometry: {
        type: 'Polygon',
        coordinates: [[[west, south], [east, south], [east, north], [west, north], [west, south]]],
      },
    }],
  };
}

export function buildRankedCandidatesGeoJSON(retrievals, selectedKey, catalogs) {
  const features = [];
  const missingCellKeys = [];
  for (const retrieval of retrievals || []) {
    const catalog = catalogs?.[retrieval.galleryId];
    for (const candidate of retrieval.results || []) {
      const selected = candidate.key === selectedKey;
      const base = {
        candidate_key: candidate.key,
        candidate_id: candidate.id,
        gallery_id: candidate.galleryId,
        rank: candidate.rank,
        selected,
        similarity: candidate.similarity,
      };
      const cell = catalog?.get(candidate.id);
      if (cell) {
        features.push({
          type: 'Feature',
          id: `${candidate.key}:cell`,
          properties: { ...base, feature_key: `${candidate.key}:cell`, feature_kind: 'cell' },
          geometry: cell.geometry,
        });
      } else {
        missingCellKeys.push(candidate.key);
      }
    }
  }
  return {
    data: { type: 'FeatureCollection', features },
    missingCellKeys,
  };
}

export const SPATIAL_GROUP_COLORS = ['#6043a2', '#036d8b', '#a34062', '#796215', '#394f91'];

export function spatialConsensusGeoJSON(summary, retrievals, galleryId, visible = true) {
  const ranked = retrievals.find(row => row.galleryId === galleryId)?.results || [];
  const top = new Map(ranked.slice(0, 10).map((row, index) => [row.id, index + 1]));
  const features = visible && summary?.type === 'FeatureCollection' && Array.isArray(summary.features)
    ? summary.features.filter(feature => {
      const ids = feature?.properties?.candidate_ids;
      const ranks = feature?.properties?.ranks;
      return feature?.type === 'Feature'
        && ['Polygon', 'MultiPolygon', 'MultiPoint'].includes(feature.geometry?.type)
        && Array.isArray(ids) && Array.isArray(ranks) && ids.length >= 2 && ids.length === ranks.length
        && new Set(ids).size === ids.length
        && ids.every((id, index) => top.has(id) && top.get(id) === ranks[index]);
    }) : [];
  return { type: 'FeatureCollection', features };
}

export function catalogIndex(document) {
  return new Map(document.features.map(feature => [feature.properties.candidate_id, feature]));
}

export const galleryCellSize = galleryId => GALLERY_SIZES[galleryId] || null;
