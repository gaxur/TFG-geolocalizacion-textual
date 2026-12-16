import {
  addProtocol,
  Map as MapLibreMap,
  Marker as MapLibreMarker,
  MercatorCoordinate,
  Popup,
  NavigationControl,
  ScaleControl,
  FullscreenControl,
  setWorkerUrl,
} from 'maplibre-gl';
import { PMTiles, Protocol, TileType } from 'pmtiles';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import {
  buildRankedCandidatesGeoJSON,
  catalogIndex,
  EXPANDED_GALLERY,
  EXPANDED_REGION,
  regionBoundaryGeoJSON,
  spatialConsensusGeoJSON,
  SPATIAL_GROUP_COLORS,
  validateCellGeoJSON,
  validateMapAssetsManifest,
} from './map-data.js';
import { coordinateExtent, fitProjectedRegion, frameMargins, selectVisibleRegion } from './region-camera.js';

const REGION_STROKE_2D = 3.5;
const REGION_STROKE_3D = 5;
const ASSET_BASE = '/map-assets';
const ASSET_MANIFEST_URL = `${ASSET_BASE}/map-assets.json`;
const PMTILES_FILE = 'madrid.pmtiles';
const CONTEXT_PMTILES_FILE = 'madrid-context.pmtiles';
const RETIRO_EAST_PMTILES = 'madrid-retiro-este.pmtiles';
// Envolvente del recinto OSM 13616929 en el PBF de Madrid del 14-10-2026.
const RETIRO_PARK = [[-3.6888201, 40.4082704], [-3.6766055, 40.4082704],
  [-3.6766055, 40.4214566], [-3.6888201, 40.4214566]];
const HERITAGE_PMTILES_FILE = 'madrid-heritage.pmtiles';
const ORTHOPHOTO = 'madrid-pnoa-2023';
const ORTHOPHOTO_HD = 'madrid-pnoa-2023-hd';
const BUILDING_COLOR = '#bfc3c8';
const VEGETATION = 'madrid-vegetation';
const TREE_POINTS = 'madrid-tree-points';
const TREE_DETAIL_ZOOM = 16.2;
const TREE_ROWS = 'madrid-tree-rows';
const TREE_VOLUMES = [
  ['madrid-tree-trunks', 'trunk', '#896c53'],
  ['madrid-tree-crowns', 'crown', '#709663'],
  ['madrid-tree-tops', 'top', '#83a873'],
];
const METRES_PER_LEVEL = 3;
const DEFAULT_BUILDING_HEIGHT = 9;
const LOW_BUILDING_TYPES = ['garage', 'garages', 'shed', 'roof'];
const BUILDING_FOOTPRINTS = 'madrid-building-footprints';
const AUDITED_OSM_SHA256 = '9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8';
const EXPLICIT_BUILDINGS = 'madrid-buildings-3d';
const ESTIMATED_BUILDINGS = 'madrid-buildings-estimated';
const MAX_PITCH = 54;
const PMTILES_PROTOCOL_KEY = Symbol.for('atlas.maplibre.pmtiles.protocol');
let mapInstanceCounter = 0;
const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

setWorkerUrl(workerUrl);
if (!globalThis[PMTILES_PROTOCOL_KEY]) {
  const protocol = new Protocol({ metadata: true });
  addProtocol('pmtiles', protocol.tile);
  globalThis[PMTILES_PROTOCOL_KEY] = protocol;
}

function emptyFeatureCollection() {
  return { type: 'FeatureCollection', features: [] };
}

function boundsFrom(searchArea) {
  const { west, south, east, north } = searchArea.bbox;
  return [[west, south], [east, north]];
}

// En Mercator la huella de las esquinas escala con 2^-zoom, también con
// la cámara girada, inclinada o con padding asimétrico.
function constrainToArchive([sw, ne]) {
  const { x: west, y: south } = MercatorCoordinate.fromLngLat(sw);
  const { x: east, y: north } = MercatorCoordinate.fromLngLat(ne);
  return transform => {
    if (!transform.width || !transform.height) return {};
    const footprint = transform.getBounds();
    const topLeft = MercatorCoordinate.fromLngLat(footprint.getNorthWest());
    const bottomRight = MercatorCoordinate.fromLngLat(footprint.getSouthEast());
    const center = MercatorCoordinate.fromLngLat(transform.center);
    const dx = (east - west) / Math.max(1000, transform.width);
    const dy = (south - north) / Math.max(1000, transform.height);
    const scale = Math.max(1, (bottomRight.x - topLeft.x) / (east - west - 2 * dx),
      (bottomRight.y - topLeft.y) / (south - north - 2 * dy));
    const x = Math.max(west + dx + (center.x - topLeft.x) / scale,
      Math.min(center.x, east - dx - (bottomRight.x - center.x) / scale));
    const y = Math.max(north + dy + (center.y - topLeft.y) / scale,
      Math.min(center.y, south - dy - (bottomRight.y - center.y) / scale));
    return { center: new MercatorCoordinate(x, y).toLngLat(), zoom: transform.zoom + Math.log2(scale) };
  };
}

function baseStyle(basemap, overview) {
  const sources = {};
  const layers = [{
    id: 'atlas-background',
    type: 'background',
    paint: { 'background-color': '#f0f0e8' },
  }];

  if (!basemap.available) return { version: 8, sources, layers };

  if (overview) {
    sources['madrid-overview'] = overview;
    layers.push({ id: 'madrid-overview', type: 'raster', source: 'madrid-overview',
      paint: { 'raster-fade-duration': 0, 'raster-opacity-transition': { duration: 0, delay: 0 } } });
  }
  sources['madrid-local'] = {
    type: 'vector',
    url: `pmtiles://${basemap.url}`,
    attribution: basemap.attribution,
  };
  return { version: 8, sources, layers };
}

function createBoundaryLayers(map, boundaries) {
  map.addSource('madrid-region', { type: 'geojson', data: boundaries });
  const firstSymbol = map.getStyle().layers.find(layer => layer.type === 'symbol')?.id;
  map.addLayer({
    id: 'madrid-region-fill', type: 'fill', source: 'madrid-region',
    paint: { 'fill-color': '#568278', 'fill-opacity': 0 },
  }, firstSymbol);
  map.addLayer({
    id: 'madrid-region-outline-halo', type: 'line', source: 'madrid-region',
    layout: { 'line-join': 'round' },
    paint: { 'line-color': '#fff', 'line-width': 7, 'line-opacity': .96 },
  }, firstSymbol);
  map.addLayer({
    id: 'madrid-region-outline', type: 'line', source: 'madrid-region',
    layout: { 'line-join': 'round' },
    paint: { 'line-color': '#080808', 'line-width': REGION_STROKE_2D },
  }, firstSymbol);
}

function createCandidateLayers(map) {
  map.addSource('catalog-cells', {
    type: 'geojson',
    data: emptyFeatureCollection(),
    promoteId: 'candidate_key',
  });
  map.addLayer({
    id: 'catalog-cell-grid', type: 'line', source: 'catalog-cells',
    layout: { visibility: 'none' },
    paint: { 'line-color': '#608776', 'line-width': 0.8, 'line-opacity': 0.22 },
  }, map.getStyle().layers.find(layer => layer.type === 'symbol')?.id);

  map.addSource('ranked-candidates', {
    type: 'geojson',
    data: emptyFeatureCollection(),
    promoteId: 'feature_key',
  });
  const firstSymbol = map.getStyle().layers.find(layer => layer.type === 'symbol')?.id;
  map.addLayer({
    id: 'ranked-cells', type: 'fill', source: 'ranked-candidates',
    filter: ['==', ['get', 'feature_kind'], 'cell'],
    paint: {
      'fill-color': ['case', ['get', 'selected'], '#d99a3d', ['==', ['get', 'rank'], 1], '#a96542', '#3d806b'],
      'fill-opacity': ['case', ['get', 'selected'], 0.34, 0.18],
    },
  }, firstSymbol);
  map.addLayer({
    id: 'ranked-cell-outlines', type: 'line', source: 'ranked-candidates',
    filter: ['==', ['get', 'feature_kind'], 'cell'],
    paint: {
      'line-color': ['case', ['get', 'selected'], '#8e5a1c', ['==', ['get', 'rank'], 1], '#71482f', '#285d4b'],
      'line-width': ['case', ['get', 'selected'], 3, ['==', ['get', 'rank'], 1], 2.2, 1.4],
      'line-opacity': 0.94,
    },
  }, firstSymbol);
  const selectFeature = event => {
    const feature = event.features?.[0];
    const key = feature?.properties?.candidate_key;
    if (typeof key === 'string') map.fire('atlas-candidate-select', { candidateKey: key });
  };
  for (const layerId of ['ranked-cells', 'ranked-cell-outlines']) {
    map.on('click', layerId, selectFeature);
    map.on('mouseenter', layerId, () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', layerId, () => { map.getCanvas().style.cursor = ''; });
  }
}

function createSpatialConsensusLayers(map) {
  const source = 'top10-spatial-consensus';
  const color = ['match', ['get', 'group_id'],
    ...SPATIAL_GROUP_COLORS.flatMap((value, index) => [index + 1, value]), SPATIAL_GROUP_COLORS[0]];
  map.addSource(source, { type: 'geojson', data: emptyFeatureCollection() });
  map.addLayer({
    id: 'top10-spatial-consensus-fill', source, type: 'fill',
    filter: ['==', ['geometry-type'], 'Polygon'],
    paint: { 'fill-color': color, 'fill-opacity': 0.24 },
  }, 'ranked-cells');
  map.addLayer({
    id: 'top10-spatial-consensus-outline', source, type: 'line',
    filter: ['==', ['geometry-type'], 'Polygon'],
    paint: { 'line-color': color, 'line-width': 3, 'line-opacity': 0.95 },
  });
  map.addLayer({
    id: 'top10-spatial-consensus-points', source, type: 'circle',
    filter: ['==', ['geometry-type'], 'Point'],
    paint: { 'circle-radius': 10, 'circle-color': color, 'circle-opacity': 0.24 },
  });
}

function addBasemapLayers(map, basemap, vegetation) {
  const available = new Set(basemap.layers.map(layer => layer.id));
  const add = (id, layer) => {
    if (available.has(id)) map.addLayer(layer);
  };
  add('landuse', {
    id: 'madrid-landuse', type: 'fill', source: 'madrid-local', 'source-layer': 'landuse',
    paint: { 'fill-color': ['match', ['get', 'class'], 'park', '#c9ddb8', 'garden', '#d2e2bd',
      ['pitch', 'playground', 'allotments', 'grass'], '#dce8cd', 'square', '#e7e5df', '#eeece3'],
      'fill-opacity': .8 },
  });
  add('landcover', {
    id: 'madrid-landcover', type: 'fill', source: 'madrid-local', 'source-layer': 'landcover',
    paint: { 'fill-color': ['match', ['get', 'class'], 'wood', '#a8c49a', 'forest', '#99b78a',
      'scrub', '#b1c5a0', 'grassland', '#dce8cd', '#dce8cd'], 'fill-opacity': .9 },
  });
  add('water', {
    id: 'madrid-water', type: 'fill', source: 'madrid-local', 'source-layer': 'water',
    paint: { 'fill-color': '#afd2dd', 'fill-opacity': 0.94 },
  });
  if (available.has('building')) {
    const buildingMinZoom = basemap.extendedRetiro ? 13 : 14;
    const heritage = ['==', ['get', 'patrimonial'], true];
    const buildingColor = ['case', heritage, '#858b93', BUILDING_COLOR];
    map.addLayer({
      id: BUILDING_FOOTPRINTS, type: 'fill', source: 'madrid-local', 'source-layer': 'building',
      minzoom: buildingMinZoom,
      paint: { 'fill-color': buildingColor, 'fill-outline-color': ['case', heritage, '#686e75', '#a4a9b0'], 'fill-opacity': .9 },
    });
    const height = ['to-number', ['get', 'height'], 0];
    const base = ['to-number', ['get', 'min_height'], 0];
    const explicitHeight = ['all', ['in', ['get', 'height_source'], ['literal', ['height', 'building:height']]],
      ['>', height, 0], ['>=', base, 0], ['<', base, height]];
    // Las partes extruidas cubren la huella de esta relación en el PBF auditado.
    const covered = basemap.auditedArchive
      ? ['all', ['==', ['get', 'osm_type'], 'relation'], ['==', ['get', 'osm_id'], 4545711]]
      : ['==', ['get', 'osm_id'], -1];
    const aboveGround = ['to-number', ['get', 'building:levels:aboveground'], 0];
    const taggedLevels = ['to-number', ['get', 'building:levels'], 0];
    const levels = ['case', ['>', aboveGround, 0], aboveGround, taggedLevels];
    const levelHeight = ['*', levels, METRES_PER_LEVEL];
    const positiveBase = ['max', base, 0];
    const builtFromLevels = ['all', ['>', levels, 0], ['<=', levels, 60], ['<', positiveBase, levelHeight]];
    const defaultHeight = ['match', ['get', 'building'], LOW_BUILDING_TYPES, 3, DEFAULT_BUILDING_HEIGHT];
    // Separa superficies estimadas coplanares sin cambiar la altura almacenada.
    const renderOffset = ['*', .025, ['%', ['to-number', ['get', 'osm_id'], 0], 17]];
    const fallbackHeight = ['+', ['max', defaultHeight, ['+', positiveBase, 3]], renderOffset];
    for (const [id, filter, top, floor] of [
      [ESTIMATED_BUILDINGS, ['all', ['!', explicitHeight], ['!', covered]],
        ['case', builtFromLevels, levelHeight, fallbackHeight], positiveBase],
      [EXPLICIT_BUILDINGS, ['all', explicitHeight, ['!', covered]], height, base],
    ]) {
      map.addLayer({
        id, filter, type: 'fill-extrusion', source: 'madrid-local',
        'source-layer': 'building', minzoom: buildingMinZoom, layout: { visibility: 'none' },
        paint: {
          'fill-extrusion-color': buildingColor, 'fill-extrusion-height': top,
          'fill-extrusion-base': floor, 'fill-extrusion-opacity': 1, 'fill-extrusion-vertical-gradient': true,
        },
      });
    }
  }
  const roadKind = ['match', ['coalesce', ['get', 'highway'], ['get', 'class'], ''],
    ['motorway', 'trunk', 'primary', 'secondary', 'tertiary'], 'main',
    ['pedestrian', 'living_street', 'footway', 'path', 'steps', 'cycleway'], 'walk', 'local'];
  const roadWeight = ['match', roadKind, 'main', 1.35, 'walk', .65, 1];
  const roadWidth = ['interpolate', ['linear'], ['zoom'], 12, ['*', .7, roadWeight], 16, ['*', 3.4, roadWeight], 18, ['*', 8, roadWeight]];
  add('transportation', {
    id: 'madrid-road-outlines', type: 'line', source: 'madrid-local', 'source-layer': 'transportation',
    minzoom: 14,
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-width': ['interpolate', ['linear'], ['zoom'], 14, 2, 16, 4.9, 18, 10], 'line-color': '#c8bdac', 'line-opacity': .5 },
  });
  add('transportation', {
    id: 'madrid-roads', type: 'line', source: 'madrid-local', 'source-layer': 'transportation',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: {
      'line-color': ['match', roadKind, 'main', '#fffefa', 'walk', '#f2f1ed', '#fafafa'],
      'line-width': roadWidth,
    },
  });
  add('place', {
    id: 'madrid-place-labels', type: 'symbol', source: 'madrid-local', 'source-layer': 'place',
    filter: ['match', ['get', 'class'], ['city', 'neighbourhood', 'square', 'marketplace', 'museum', 'monument'], true, false],
    layout: { 'text-field': ['coalesce', ['get', 'name:latin'], ['get', 'name'], ''], 'text-font': ['Noto Sans Regular'], 'text-size': ['interpolate', ['linear'], ['zoom'], 11, 10, 16, 13], 'text-max-width': 8 },
    paint: { 'text-color': '#35453e', 'text-halo-color': 'rgba(255,255,255,0.88)', 'text-halo-width': 1.1 },
  });
  add('urban_detail', {
    id: 'madrid-urban-details', type: 'circle', source: 'madrid-local', 'source-layer': 'urban_detail',
    ...(vegetation ? { filter: ['!=', ['get', 'class'], 'tree'] } : {}),
    minzoom: 16.6,
    paint: {
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 16.6, 2, 19, 4],
      'circle-color': ['match', ['get', 'class'], 'fountain', '#669bb1', '#7fa187'],
      'circle-stroke-color': '#ffffff', 'circle-stroke-width': .6, 'circle-opacity': .85,
    },
  });
  add('transportation_name', {
    id: 'madrid-road-labels', type: 'symbol', source: 'madrid-local', 'source-layer': 'transportation_name',
    minzoom: 13,
    layout: { 'symbol-placement': 'line', 'text-field': ['coalesce', ['get', 'name:latin'], ['get', 'name'], ''], 'text-font': ['Noto Sans Regular'], 'text-size': ['interpolate', ['linear'], ['zoom'], 13, 9, 17, 12], 'text-max-width': 7 },
    paint: { 'text-color': '#536057', 'text-halo-color': 'rgba(255,255,255,0.9)', 'text-halo-width': 1 },
  });
}

function supportsWebGL2() {
  try {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('webgl2', { failIfMajorPerformanceCaveat: false });
    if (!context) return false;
    context.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch {
    return false;
  }
}

async function loadAssetsManifest(searchArea) {
  const manifestUrl = searchArea?.region_id === EXPANDED_REGION
    ? `${ASSET_BASE}/map-assets-expansion.json` : ASSET_MANIFEST_URL;
  const response = await fetch(manifestUrl, { headers: { Accept: 'application/json' } });
  if (!response.ok) throw new Error(`No se encontró ${manifestUrl} (HTTP ${response.status}).`);
  const manifest = await response.json();
  const bounds = searchArea ?? { region_id: manifest.region_id, bbox: manifest.region_bbox_wgs84 };
  return validateMapAssetsManifest(manifest, bounds);
}

async function loadCatalog(assetManifest, galleryId) {
  const gallery = assetManifest.galleries[galleryId];
  const hashBytes = gallery.geojson_sha256.match(/.{2}/g).map(pair => parseInt(pair, 16));
  const cellResponse = await fetch(`${ASSET_BASE}/${encodeURIComponent(gallery.geojson_file)}`, {
    headers: { Accept: 'application/geo+json, application/json' },
    ...(galleryId === EXPANDED_GALLERY ? { integrity: `sha256-${btoa(String.fromCharCode(...hashBytes))}` } : {}),
  });
  if (!cellResponse.ok) throw new Error(`No se encontró la geometría ${gallery.geojson_file} (HTTP ${cellResponse.status}).`);
  const cells = validateCellGeoJSON(await cellResponse.json(), { galleryId, searchArea: {
    region_id: assetManifest.region_id, bbox: assetManifest.region_bbox_wgs84, subregions: assetManifest.subregions,
  } });
  return { assetManifest, catalog: catalogIndex(cells), gallery };
}

async function inspectLocalBasemap(searchArea, assetManifest, personalMap) {
  if (assetManifest?.basemap?.expected_tile_schema !== 'madrid-osm-explicit-height-v1') {
    throw new Error('map-assets.json no declara el esquema local de alturas explícitas esperado.');
  }
  let file, url, archiveHead;
  const candidates = searchArea.region_id === EXPANDED_REGION
    ? [CONTEXT_PMTILES_FILE] : [HERITAGE_PMTILES_FILE, CONTEXT_PMTILES_FILE, PMTILES_FILE];
  if (personalMap && searchArea.region_id === EXPANDED_REGION) candidates.unshift(RETIRO_EAST_PMTILES);
  for (const candidate of candidates) {
    file = candidate;
    url = new URL(`${ASSET_BASE}/${file}`, window.location.origin).href;
    archiveHead = await fetch(url, { method: 'HEAD' });
    if (archiveHead.status !== 404) break;
  }
  if (!archiveHead.ok) throw new Error(`No se encontró el mapa local (HTTP ${archiveHead.status}).`);
  const archive = new PMTiles(url);
  const [header, metadata] = await Promise.all([archive.getHeader(), archive.getMetadata()]);
  if (header.minLon > searchArea.bbox.west || header.minLat > searchArea.bbox.south ||
      header.maxLon < searchArea.bbox.east || header.maxLat < searchArea.bbox.north) {
    throw new Error('La cobertura del archivo PMTiles no incluye todo el ámbito de búsqueda.');
  }
  const layers = Array.isArray(metadata?.vector_layers) ? metadata.vector_layers : [];
  const layerIds = new Set(layers.map(layer => layer?.id));
  const expectedLayers=assetManifest.basemap.expected_source_layers;
  if (!Array.isArray(expectedLayers) || expectedLayers.some(id=>!layerIds.has(id))) {
    throw new Error('PMTiles no contiene todas las capas declaradas por map-assets.json.');
  }
  const building = layers.find(layer => layer?.id === 'building');
  const fields = building?.fields || {};
  const heightProperty = Object.hasOwn(fields, 'height') && /number|integer|string/i.test(String(fields.height))
    ? 'height'
    : null;
  const baseHeightProperty = Object.hasOwn(fields, 'min_height') && /number|integer|string/i.test(String(fields.min_height))
    ? 'min_height'
    : null;
  if (header.tileType !== TileType.Mvt || !layers.length) throw new Error('El archivo local no contiene teselas vectoriales con metadatos de capas.');
  const provenanceResponse = await fetch(`${ASSET_BASE}/${file}.provenance.json`, {
    headers: { Accept: 'application/json' },
  });
  if (!provenanceResponse.ok) throw new Error('Falta la procedencia del archivo PMTiles local.');
  const provenance = await provenanceResponse.json();
  if (provenance?.contract_version !== 'madrid-osm-vector-cartography-v1' ||
      provenance?.profile !== 'madrid-osm-explicit-height-v1' ||
      !/^[0-9a-f]{64}$/.test(provenance?.pmtiles?.sha256 || '') ||
       provenance?.pmtiles?.path !== file ||
      !/^[0-9a-f]{64}$/.test(provenance?.source?.source_pbf_sha256 || '') ||
      provenance?.source?.license !== 'ODbL-1.0') {
    throw new Error('La provenance del PMTiles local no coincide con el perfil/licencia esperados.');
  }
  const heightAudit = provenance?.feature_audit?.height_coverage_base_buildings;
  const partsAudit = provenance?.feature_audit?.height_coverage_building_parts;
  if (!Number.isInteger(heightAudit?.denominator) || !Number.isInteger(heightAudit?.explicit_numeric_metre_height) ||
      !Number.isInteger(partsAudit?.denominator) || !Number.isInteger(partsAudit?.explicit_numeric_metre_height)) {
    throw new Error('La provenance PMTiles no contiene el resumen verificable de alturas.');
  }
  const explicitHeightCount = heightAudit.explicit_numeric_metre_height + partsAudit.explicit_numeric_metre_height;
  const declaredHeightCount = provenance?.pmtiles?.validation?.explicit_height_features_in_tiles;
  const heightsVerified = Boolean(heightProperty && explicitHeightCount && Number.isInteger(declaredHeightCount) && declaredHeightCount > 0);
  if (!archiveHead.ok || Number(archiveHead.headers.get('content-length')) !== provenance.pmtiles.size_bytes) {
    throw new Error('El tamaño servido de madrid.pmtiles no coincide con su provenance.');
  }
  const extendedRetiro = file === RETIRO_EAST_PMTILES;
  const bounds = extendedRetiro ? provenance.extent.navigation_bounds_wgs84
    : [[header.minLon, header.minLat], [header.maxLon, header.maxLat]];
  if (!Array.isArray(bounds) || bounds.length !== 2 ||
      !bounds.every(point => Array.isArray(point) && point.length === 2 && point.every(Number.isFinite)) ||
      bounds[0][0] < header.minLon || bounds[0][1] < header.minLat ||
      bounds[1][0] > header.maxLon || bounds[1][1] > header.maxLat ||
      bounds[0][0] > searchArea.bbox.west || bounds[0][1] > searchArea.bbox.south ||
      bounds[1][0] < searchArea.bbox.east || bounds[1][1] < searchArea.bbox.north) {
    throw new Error('Los límites de navegación no corresponden a la cartografía servida.');
  }
  return {
    available: true,
    url,
    layers,
    heightProperty,
    baseHeightProperty,
    heightAudit: { base: heightAudit, parts: partsAudit, explicitTileFeatures: declaredHeightCount },
    buildings3dAvailable: heightsVerified,
    auditedArchive: provenance.source.source_pbf_sha256 === AUDITED_OSM_SHA256,
    extendedRetiro, navigationBounds: bounds,
    minZoom: header.minZoom,
    maxZoom: header.maxZoom,
    attribution: '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors · ODbL 1.0</a>',
  };
}

async function loadVegetation() {
  try {
    const response = await fetch(`${ASSET_BASE}/${VEGETATION}.json`);
    if (!response.ok) return null;
    const info = await response.json();
    if (info.archive !== `${VEGETATION}.pmtiles` || info.license !== 'ODbL-1.0'
        || info.source_sha256 !== AUDITED_OSM_SHA256) return null;
    const url = new URL(`${ASSET_BASE}/${info.archive}`, window.location.origin).href;
    const head = await fetch(url, { method: 'HEAD' });
    if (!head.ok || Number(head.headers.get('content-length')) !== info.size_bytes) return null;
    const header = await new PMTiles(url).getHeader();
    return header.tileType === TileType.Mvt ? `pmtiles://${url}` : null;
  } catch {
    return null;
  }
}

function addVegetationLayers(map, url) {
  map.addSource(VEGETATION, { type: 'vector', url, minzoom: 16, maxzoom: 17 });
  const before = map.getStyle().layers.find(layer => layer.type === 'symbol')?.id;
  map.addLayer({
    id: TREE_ROWS, type: 'line', source: VEGETATION, 'source-layer': 'tree_row', minzoom: TREE_DETAIL_ZOOM,
    paint: { 'line-color': '#719b62', 'line-width': 1.5, 'line-opacity': .8, 'line-dasharray': [2, 2] },
  }, before);
  map.addLayer({
    id: TREE_POINTS, type: 'circle', source: VEGETATION, 'source-layer': 'tree_point', minzoom: TREE_DETAIL_ZOOM,
    paint: {
      'circle-radius': ['interpolate', ['linear'], ['zoom'], TREE_DETAIL_ZOOM, 2, 19, 4],
      'circle-color': '#719b62', 'circle-opacity': .88,
      'circle-stroke-color': '#527d49', 'circle-stroke-width': .5,
    },
  }, before);
  for (const [id, part, color] of TREE_VOLUMES) {
    map.addLayer({
      id, type: 'fill-extrusion', source: VEGETATION, 'source-layer': 'tree_volume', minzoom: TREE_DETAIL_ZOOM,
      filter: ['==', ['get', 'part'], part], layout: { visibility: 'none' },
      paint: {
        'fill-extrusion-color': color, 'fill-extrusion-base': ['get', 'base'],
        'fill-extrusion-height': ['get', 'top'], 'fill-extrusion-vertical-gradient': true,
      },
    }, before);
  }
}

function inspectTree(map, point, coordinates) {
  if (!map.getSource(VEGETATION) || map.queryRenderedFeatures(point, { layers: ['ranked-cells'] }).length) return false;
  const hit = map.queryRenderedFeatures(point, { layers: [TREE_POINTS, ...TREE_VOLUMES.map(layer => layer[0])] })[0];
  if (!hit) return false;
  const tree = hit.layer.id === TREE_POINTS ? hit.properties : map.querySourceFeatures(VEGETATION, {
    sourceLayer: 'tree_point', filter: ['==', ['get', 'osm_id'], hit.properties.osm_id],
  })[0]?.properties;
  if (!tree) return false;
  const popup = document.createElement('div');
  const title = document.createElement('strong');
  title.textContent = tree.species || 'Árbol registrado en OSM';
  popup.append(title);
  for (const value of [
    `Posición registrada en OSM · nodo ${tree.osm_id}`,
    `Altura: ${tree.height_m} m · ${tree.height_osm ? 'declarada en OSM' : 'simbólica'}`,
    `Copa: ${tree.diameter_m} m de diámetro · ${tree.diameter_osm ? 'declarado en OSM' : 'simbólico'}`,
  ]) {
    const row = document.createElement('p');
    row.textContent = value;
    popup.append(row);
  }
  new Popup({ maxWidth: '255px' }).setLngLat(coordinates).setDOMContent(popup).addTo(map);
  return true;
}

async function loadOrthophotoHD(name = ORTHOPHOTO_HD, bbox) {
  try {
    const response = await fetch(`${ASSET_BASE}/${name}.json`);
    if (!response.ok) return null;
    const info = await response.json();
    if (info.archive !== `${name}.pmtiles` || info.year !== 2023 || info.license !== 'CC BY 4.0'
        || info.tile_size !== 512 || info.bounds?.length !== 4 || !info.bounds.every(Number.isFinite)) return null;
    if (bbox && [bbox.west, bbox.south, bbox.east, bbox.north].some((value, index) => value !== info.bounds[index])) return null;
    const url = new URL(`${ASSET_BASE}/${info.archive}`, window.location.origin).href;
    const head = await fetch(url, { method: 'HEAD' });
    if (!head.ok || Number(head.headers.get('content-length')) !== info.size_bytes) return null;
    const header = await new PMTiles(url).getHeader();
    const headerBounds = [header.minLon, header.minLat, header.maxLon, header.maxLat];
    if (header.tileType !== TileType.Webp || headerBounds.some((v, i) => Math.abs(v - info.bounds[i]) > 1e-7)) return null;
    return { type: 'raster', url: `pmtiles://${url}`, tileSize: info.tile_size, bounds: info.bounds };
  } catch {
    return null;
  }
}

async function loadOrthophoto() {
  const highResolution = await loadOrthophotoHD();
  if (highResolution) return highResolution;
  try {
    const response = await fetch(`${ASSET_BASE}/${ORTHOPHOTO}.json`);
    if (!response.ok) return null;
    const data = await response.json();
    if (data.image !== `${ORTHOPHOTO}.jpg` || data.year !== 2023 || data.license !== 'CC BY 4.0'
        || data.coordinates?.length !== 4
        || !data.coordinates.every(point => point.length === 2 && point.every(Number.isFinite))) return null;
    const url = `${ASSET_BASE}/${data.image}`;
    const image = await fetch(url, { method: 'HEAD' });
    if (!image.ok || image.headers.get('content-type') !== 'image/jpeg'
        || Number(image.headers.get('content-length')) !== data.size_bytes) return null;
    return {
      type: 'image', url, coordinates: data.coordinates,
    };
  } catch {
    return null;
  }
}

async function loadOrthophotoLayers(searchArea) {
  if (searchArea.region_id !== EXPANDED_REGION) {
    const source = await loadOrthophoto();
    return source ? [[ORTHOPHOTO, source]] : [];
  }
  const layers = await Promise.all(searchArea.subregions.map(async ({ id, bbox }) => {
    const name = `madrid-${id}-pnoa-2023-hd`;
    return [name, await loadOrthophotoHD(name, bbox)];
  }));
  return layers.every(([, source]) => source) ? layers : [];
}

function inspectBuilding(map, point, coordinates) {
  const layers = [EXPLICIT_BUILDINGS, ESTIMATED_BUILDINGS, BUILDING_FOOTPRINTS].filter(layer => map.getLayer(layer));
  if (!layers.length || map.queryRenderedFeatures(point, { layers: ['ranked-cells'] }).length) return;
  const building = map.queryRenderedFeatures(point, { layers })[0]?.properties;
  if (!building) return;
  const popup = document.createElement('div');
  const title = document.createElement('strong');
  title.textContent = building.name || 'Edificio OSM';
  popup.append(title);
  const detail = document.createElement('p');
  const height = Number(building.height) || 0;
  const base = Number(building.min_height) || 0;
  const aboveGround = Number(building['building:levels:aboveground']);
  const levels = aboveGround > 0 ? aboveGround : Number(building['building:levels']);
  if (['height', 'building:height'].includes(building.height_source) && base >= 0 && base < height) {
    detail.textContent = `Altura declarada en OSM · ${height} m`;
  } else if (levels > 0 && levels <= 60 && Math.max(base, 0) < levels * METRES_PER_LEVEL) {
    detail.textContent = `Altura estimada · ${levels * METRES_PER_LEVEL} m a partir de ${levels} plantas`;
  } else {
    const nominal = LOW_BUILDING_TYPES.includes(building.building) ? 3 : DEFAULT_BUILDING_HEIGHT;
    detail.textContent = `Altura orientativa · ${Math.max(nominal, Math.max(base, 0) + 3)} m · faltan datos de altura o plantas`;
  }
  popup.append(detail);
  if (building.patrimonial) {
    const heritage = document.createElement('p');
    heritage.textContent = building.heritage_source === 'contained_in_osm_heritage'
      ? 'Parte de un edificio patrimonial según su huella OSM'
      : 'Patrimonio indicado en etiquetas OSM';
    popup.append(heritage);
  }
  new Popup({ maxWidth: '230px' }).setLngLat(coordinates).setDOMContent(popup).addTo(map);
}

function currentCameraView(map) {
  const center = map.getCenter();
  return { center: [center.lng, center.lat], zoom: map.getZoom(), pitch: map.getPitch(), bearing: map.getBearing() };
}

async function createLeafletFallback({ element, searchArea, galleryId, assetManifest, basemap, catalogs, onSelect, onViewChange, onStatus, status }) {
  const [{ default: L }] = await Promise.all([
    import('leaflet'),
    import('leaflet/dist/leaflet.css'),
  ]);
  const bounds = L.latLngBounds(
    [searchArea.bbox.south, searchArea.bbox.west],
    [searchArea.bbox.north, searchArea.bbox.east],
  );
  element.dataset.renderer = 'leaflet-2d';
  element.dataset.mapInstanceId = String(++mapInstanceCounter);
  element.dataset.mapMode = '2d';
  element.classList.add('map-fallback-2d');
  const coverage = basemap.navigationBounds
    ? L.latLngBounds(basemap.navigationBounds.map(([lon, lat]) => [lat, lon])) : bounds;
  const map = L.map(element, { zoomControl: false, attributionControl: true, maxBounds: coverage,
    maxBoundsViscosity: 1, maxZoom: 19, keyboard: true, inertia: false, zoomAnimation: false });
  const span = map.project(coverage.getSouthEast(), 0).subtract(map.project(coverage.getNorthWest(), 0));
  const fitCoverage = () => {
    const size = map.getSize();
    const scale = Math.max((size.x + 2) / span.x, (size.y + 2) / span.y);
    map.setMinZoom(Math.ceil(map.getScaleZoom(scale, 0)));
  };
  fitCoverage();
  map.on('resize', () => {
    fitCoverage();
    map.panInsideBounds(coverage, { animate: false });
  });
  if (basemap.available) {
    const { localVectorLayer } = await import('./leaflet-basemap.js');
    const layer = localVectorLayer(L, basemap, coverage);
    layer.on('tileerror', () => onStatus?.({ ...status, basemap: 'error', message: 'No se pudo leer una tesela local.' }));
    layer.addTo(map);
  }
  L.control.zoom({ position: 'bottomright' }).addTo(map);
  L.control.scale({ imperial: false, position: 'bottomleft' }).addTo(map);
  const outlines = regionBoundaryGeoJSON(searchArea);
  for (const [color, weight] of [['#fff', 7], ['#080808', REGION_STROKE_2D]]) {
    L.geoJSON(outlines, { interactive: false, style: { color, weight, opacity: 1, fill: false } }).addTo(map);
  }
  map.fitBounds(bounds, { animate: false });
  const gridLayer = L.featureGroup().addTo(map);
  const consensusLayer = L.featureGroup().addTo(map);
  const group = L.featureGroup().addTo(map);
  let gridVisible = false;
  let currentCatalogs = catalogs || {};
  let currentGalleryId = galleryId;
  let currentData = { retrievals: [], selectedKey: '', spatialConsensus: null, spatialConsensusVisible: true };
  map.on('moveend', () => onViewChange?.({ center: [map.getCenter().lng, map.getCenter().lat], zoom: map.getZoom(), pitch: 0, bearing: 0 }));

  function update({ retrievals = currentData.retrievals, selectedKey = currentData.selectedKey, catalogs = currentCatalogs,
    galleryId: nextGalleryId = currentGalleryId, spatialConsensus = currentData.spatialConsensus,
    spatialConsensusVisible = currentData.spatialConsensusVisible } = {}) {
    if (nextGalleryId && nextGalleryId !== currentGalleryId) {
      currentGalleryId = nextGalleryId;
      void loadFallbackGallery(nextGalleryId);
    }
    currentData = { retrievals, selectedKey, spatialConsensus, spatialConsensusVisible };
    currentCatalogs = catalogs;
    element.dataset.mapCandidateCount = String(retrievals.reduce((sum, row) => sum + row.results.length, 0));
    element.dataset.mapCellCount = String(retrievals.reduce((sum, row) => sum + row.results.filter(candidate => currentCatalogs?.[row.galleryId]?.has(candidate.id)).length, 0));
    element.dataset.selectedKey = selectedKey || '';
    drawGrid();
    consensusLayer.clearLayers();
    const areas = spatialConsensusGeoJSON(spatialConsensus, retrievals, currentGalleryId, spatialConsensusVisible);
    element.dataset.mapSpatialGroupCount = String(areas.features.length);
    L.geoJSON(areas, { interactive: false,
      style: feature => ({ color: SPATIAL_GROUP_COLORS[feature.properties.group_id - 1] || SPATIAL_GROUP_COLORS[0],
        weight: 3, fillOpacity: 0.24 }),
      pointToLayer: (_feature, latlng) => L.circleMarker(latlng, { radius: 10, interactive: false }),
    }).addTo(consensusLayer);
    group.clearLayers();
    for (const retrieval of retrievals || []) {
      const catalog = currentCatalogs?.[retrieval.galleryId];
      for (const candidate of retrieval.results || []) {
        const cell = catalog?.get(candidate.id);
        if (cell) {
          L.geoJSON(cell, {
            style: {
              color: candidate.key === selectedKey ? '#8e5a1c' : '#356d59',
              weight: candidate.key === selectedKey ? 3 : 1.5,
              fillColor: candidate.rank === 1 ? '#a96542' : '#3d806b',
              fillOpacity: candidate.key === selectedKey ? 0.32 : 0.14,
            },
            onEachFeature: (_feature, layer) => layer.on('click', () => onSelect?.(candidate.key)),
          }).addTo(group);
        }
        const markerButton = document.createElement('button');
        markerButton.type = 'button';
        markerButton.className = `map-result-marker${candidate.rank === 1 ? ' is-top-result' : ''}${candidate.key === selectedKey ? ' is-selected' : ''}`;
        markerButton.textContent = String(candidate.rank).padStart(2, '0');
        markerButton.dataset.candidateKey = candidate.key;
        markerButton.setAttribute('aria-label', `Seleccionar candidato ${candidate.rank}: ${candidate.id}`);
        markerButton.setAttribute('aria-pressed', String(candidate.key === selectedKey));
        markerButton.title = `Top-${candidate.rank} · ${candidate.id}`;
        markerButton.addEventListener('click', event => {
          event.preventDefault();
          event.stopPropagation();
          onSelect?.(candidate.key);
        });
        L.marker([candidate.lat, candidate.lon], {
          keyboard: false,
          icon: L.divIcon({ className: 'map-result-marker-shell', html: markerButton, iconSize: [38, 38], iconAnchor: [19, 19] }),
        }).addTo(group);
      }
    }
  }

  function drawGrid() {
    gridLayer.clearLayers();
    const catalog = currentCatalogs[currentGalleryId];
    if (!gridVisible || !catalog) return;
    L.geoJSON({ type: 'FeatureCollection', features: [...catalog.values()] }, {
      interactive: false,
      style: { color: '#608776', weight: 0.7, opacity: 0.38, fillColor: '#608776', fillOpacity: 0.015 },
    }).addTo(gridLayer);
  }

  async function loadFallbackGallery(nextGalleryId) {
    if (currentCatalogs[nextGalleryId]) { update(currentData); return; }
    status.cells = 'loading';
    status.message = `Cargando las celdas canónicas de ${nextGalleryId}…`;
    onStatus?.(status);
    try {
      if (!assetManifest) throw new Error('Falta map-assets.json.');
      const loaded = await loadCatalog(assetManifest, nextGalleryId);
      if (currentGalleryId !== nextGalleryId) return;
      currentCatalogs = { ...currentCatalogs, [nextGalleryId]: loaded.catalog };
      status.cells = 'ready';
      status.message = 'Geometrías canónicas cargadas desde los recursos locales.';
    } catch (error) {
      if (currentGalleryId !== nextGalleryId) return;
      status.cells = 'missing';
      status.message = `No se cargó la geometría canónica: ${error.message}`;
      status.detail = error.message;
    }
    onStatus?.(status);
    update(currentData);
  }

  return {
    renderer: 'leaflet-2d',
    ready: Promise.resolve(true),
    status,
    update,
    async setGallery(nextGalleryId) {
      if (!nextGalleryId || nextGalleryId === currentGalleryId) return;
      currentGalleryId = nextGalleryId;
      await loadFallbackGallery(nextGalleryId);
    },
    resize: () => map.invalidateSize({ pan: false }),
    flyTo: candidate => map.setView([candidate.lat, candidate.lon], Math.max(map.getZoom(), 17), { animate: false }),
    hasRegion: id => id === 'retiro' && basemap.extendedRetiro,
    setMode(_mode, camera) {
      if (camera?.regionId === 'retiro' && basemap.extendedRetiro) {
        map.fitBounds(RETIRO_PARK.map(([lon, lat]) => [lat, lon]), { padding: [24, 32], animate: false });
        element.dataset.mapFrameRegion = 'retiro';
      }
    },
    setBuildings: () => {},
    setGrid(visible) { gridVisible = Boolean(visible); drawGrid(); },
    reset: () => map.fitBounds(bounds, { animate: false }),
    destroy: () => map.remove(),
  };
}

export async function createResultsMap({
  element,
  retrievals = [],
  spatialConsensus = null,
  selectedKey,
  view,
  searchArea,
  galleryId,
  personalMap = false,
  onSelect,
  onViewChange,
  onStatus,
}) {
  if (!element) return null;

  let assets = { status: 'missing', catalog: null, assetManifest: null };
  try {
    const assetManifest = await loadAssetsManifest(searchArea);
    searchArea ??= { region_id: assetManifest.region_id, bbox: assetManifest.region_bbox_wgs84,
      subregions: assetManifest.subregions };
    if (searchArea.region_id === EXPANDED_REGION) galleryId = EXPANDED_GALLERY;
    assets.assetManifest = assetManifest;
    try {
      const loaded = await loadCatalog(assetManifest, galleryId);
      assets = { status: 'ready', ...loaded };
    } catch (error) {
      assets.error = error;
    }
  } catch (error) {
    assets.error = error;
  }
  if (!searchArea?.bbox) throw assets.error || new Error('La región del mapa no está disponible.');
  if (!element.isConnected) return null;

  let basemap = { available: false, layers: [], heightProperty: null, baseHeightProperty: null, buildings3dAvailable: false, attribution: '' };
  let basemapError = null;
  try {
    basemap = await inspectLocalBasemap(searchArea, assets.assetManifest, personalMap);
  } catch (error) {
    basemapError = error;
  }
  if (!supportsWebGL2()) {
    const status = {
      renderer: 'leaflet-2d', basemap: basemap.available ? 'ready' : 'missing', cells: assets.status,
      buildings3dAvailable: false, missingCellCount: assets.status === 'ready' ? 0 : (retrievals[0]?.results.length || 0),
      message: basemap.available ? 'Cartografía local 2D.' : 'Cartografía base no disponible.',
      detail: assets.error?.message || null,
    };
    onStatus?.(status);
    const catalogs = assets.catalog ? { [galleryId]: assets.catalog } : {};
    const fallback = await createLeafletFallback({ element, searchArea, galleryId, assetManifest: assets.assetManifest, basemap, catalogs, onSelect, onViewChange, onStatus, status });
    fallback.update({ retrievals, selectedKey, catalogs });
    return fallback;
  }

  const [orthophotos, vegetation, overview] = basemap.available
    ? await Promise.all([loadOrthophotoLayers(searchArea), loadVegetation(),
      import('./leaflet-basemap.js').then(({ localOverview }) => localOverview(basemap, MercatorCoordinate))
        .catch(error => { console.warn('Vista general de la cartografía local', error); return null; })])
    : [[], null, null];
  const orthophotoTiled = orthophotos.length > 0 && orthophotos.every(([, source]) => source.type === 'raster');
  if (!element.isConnected) return null;
  const catalogs = assets.catalog ? { [galleryId]: assets.catalog } : {};
  const status = {
    renderer: 'maplibre',
    orthophotoAvailable: orthophotos.length > 0,
    orthophotoTiled,
    vegetationAvailable: Boolean(vegetation),
    basemap: basemap.available ? 'ready' : 'missing',
    cells: assets.status,
    buildings3dAvailable: basemap.buildings3dAvailable,
    missingCellCount: 0,
    message: basemap.available ? '' : basemapError?.message || 'No se pudo cargar el mapa base local.',
    detail: assets.error?.message || basemapError?.message || null,
  };
  onStatus?.(status);
  element.dataset.renderer = 'maplibre';
  element.dataset.mapInstanceId = String(++mapInstanceCounter);
  element.dataset.mapMode = '2d';
  if(basemap.navigationBounds)element.dataset.mapNavigationBounds=JSON.stringify(basemap.navigationBounds);
  element.classList.toggle('map-without-tiles', !basemap.available);

  let map;
  try {
    map = new MapLibreMap({
      container: element,
      style: baseStyle(basemap, overview),
      center: [(searchArea.bbox.west + searchArea.bbox.east) / 2, (searchArea.bbox.south + searchArea.bbox.north) / 2],
      zoom: 15,
      pitch: view?.pitch ?? 0,
      bearing: view?.bearing ?? 0,
      transformCameraUpdate: basemap.available ? constrainToArchive(basemap.navigationBounds) : undefined,
      maxBounds: basemap.available ? undefined : boundsFrom(searchArea),
      renderWorldCopies: false,
      minZoom: basemap.minZoom ?? 14,
      maxZoom: 19,
      maxPitch: MAX_PITCH,
      attributionControl: { compact: true },
      canvasContextAttributes: { antialias: true, failIfMajorPerformanceCaveat: false },
      fadeDuration: reducedMotion() ? 0 : 250,
    });
  } catch (error) {
    const fallbackStatus = {
      ...status,
      renderer: 'leaflet-2d',
      buildings3dAvailable: false,
      orthophotoAvailable: false,
      vegetationAvailable: false,
      message: `No se pudo iniciar WebGL2 (${error.message}). Se muestra el fallback 2D.`,
    };
    onStatus?.(fallbackStatus);
    const fallback = await createLeafletFallback({ element, searchArea, galleryId, assetManifest: assets.assetManifest, basemap, catalogs, onSelect, onViewChange, onStatus, status: fallbackStatus });
    fallback.update({ retrievals, selectedKey, catalogs });
    return fallback;
  }
  map.addControl(new NavigationControl({ visualizePitch: true, showZoom: true, showCompass: true }), 'bottom-right');
  map.addControl(new FullscreenControl({ container: element.parentElement }), 'bottom-right');
  if (basemap.available) map.on('resize', () => map.jumpTo({ center: map.getCenter(), zoom: map.getZoom() }));
  map.dragRotate.disable();
  map.touchPitch.disable();
  map.touchZoomRotate.disableRotation();
  map.keyboard.disableRotation();
  const resizeObserver = new ResizeObserver(() => {
    if (element.clientWidth && element.clientHeight) map.resize();
  });
  resizeObserver.observe(element);
  map.addControl(new ScaleControl({ unit: 'metric', maxWidth: 110 }), 'bottom-left');

  const boundaries = regionBoundaryGeoJSON(searchArea);
  const expanded = searchArea.region_id === EXPANDED_REGION;
  const regions = boundaries.features.map(feature => {
    const id = feature.properties.region_id;
    const coordinates = feature.geometry.coordinates.flat();
    return { id, coordinates: basemap.extendedRetiro && id === 'retiro' ? RETIRO_PARK : coordinates };
  });
  let framedRegion = null;
  let frameNeedsSelection = false;
  let frameCoordinates = null;
  let destroyed = false;
  let styleReady = false;
  const rankedMarkers = new Map();
  let appliedCatalog = null;
  let catalogInitialized = false;
  let current = { retrievals, spatialConsensus, spatialConsensusVisible: true, selectedKey, catalogs, galleryId, gridVisible: false, buildingsVisible: true, estimatedVisible: true, vegetationVisible: true, mode: '2d', basemapStyle: 'vector' };

  async function ensureGalleryCatalog(nextGalleryId) {
    if (current.catalogs?.[nextGalleryId] || destroyed) return;
    status.cells = 'loading';
    status.message = `Cargando las celdas canónicas de ${nextGalleryId}…`;
    onStatus?.(status);
    try {
    const loaded = await loadCatalog(assets.assetManifest, nextGalleryId);
      if (destroyed || current.galleryId !== nextGalleryId) return;
      current.catalogs = { ...current.catalogs, [nextGalleryId]: loaded.catalog };
      status.cells = 'ready';
      status.message = 'Geometrías canónicas cargadas desde los recursos locales.';
    } catch (error) {
      if (destroyed || current.galleryId !== nextGalleryId) return;
      status.cells = 'missing';
      status.message = `No se cargó la geometría canónica: ${error.message}`;
      status.detail = error.message;
    }
    onStatus?.(status);
    applyCurrentData();
  }
  function framePadding() {
    const viewport = element.getBoundingClientRect();
    const tools = element.parentElement.querySelector('.dialogue-map-tools')?.getBoundingClientRect();
    const controls = [...element.querySelectorAll('.maplibregl-ctrl-bottom-right .maplibregl-ctrl-group')];
    const controlWidth = Math.max(0, ...controls.map(control => control.getBoundingClientRect().width));
    const top = tools && tools.height ? tools.bottom - viewport.top + 10 : 22;
    return {
      top: Math.min(Math.max(22, top), element.clientHeight * .3),
      bottom: 30,
      left: 22,
      right: Math.max(22, controlWidth + 16),
    };
  }

  function recordFrame() {
    if (!frameCoordinates) return;
    const margins = frameMargins(map, frameCoordinates, element);
    element.dataset.mapFrameMargins = JSON.stringify(margins);
    element.dataset.mapFrameComplete = String(Object.values(margins).every(value => Number.isFinite(value) && value >= 0));
  }

  function showFrame(region, { duration, bearing = current.mode === '3d' ? 18 : 0 }) {
    framedRegion = region;
    frameNeedsSelection = false;
    frameCoordinates = region?.coordinates ?? regions.flatMap(item => item.coordinates);
    element.dataset.mapFrameRegion = region?.id ?? searchArea.region_id;
    const pitch = current.mode === '3d' ? 48 : 0;
    const padding = framePadding();
    const options = { pitch, bearing, padding, duration };
    const fitted = fitProjectedRegion(map, frameCoordinates, element, {
      ...options, centerFootprint: basemap.extendedRetiro && region?.id === 'retiro',
    });
    if (!fitted) {
      const [west, south, east, north] = coordinateExtent(frameCoordinates);
      map.fitBounds([[west, south], [east, north]], options);
    }
    recordFrame();
  }

  const ready = new Promise(resolve => {
    map.once('load', () => {
      if (destroyed) { resolve(false); return; }
      if (basemap.available) addBasemapLayers(map, basemap, vegetation);
      for (const [name, source] of orthophotos) {
        map.addSource(name, source);
        map.addLayer({ id: name, type: 'raster', source: name, layout: { visibility: 'none' },
          paint: { 'raster-fade-duration': 0 } }, map.getLayer(BUILDING_FOOTPRINTS) ? BUILDING_FOOTPRINTS : undefined);
      }
      if (vegetation) addVegetationLayers(map, vegetation);
      createBoundaryLayers(map, boundaries);
      createCandidateLayers(map);
      createSpatialConsensusLayers(map);
      styleReady = true;
      applyCurrentData();
      if (view?.center && Array.isArray(view.center) && view.center.length === 2) {
        map.jumpTo({
          center: view.center,
          zoom: Math.max(map.getMinZoom() || 0, view.zoom || 15),
          pitch: view.pitch || 0,
          bearing: view.bearing || 0,
        });
      } else if (expanded) {
        showFrame(null, { duration: 0 });
      } else {
        map.fitBounds(boundsFrom(searchArea), { padding: 34, duration: 0 });
      }
      if (!element.isConnected) { resolve(false); return; }
      map.resize();
      resolve(true);
    });
  });

  function applyCurrentData() {
    if (!styleReady || destroyed) return;
    const source = map.getSource('ranked-candidates');
    const overlay = buildRankedCandidatesGeoJSON(current.retrievals, current.selectedKey, current.catalogs);
    source?.setData(overlay.data);
    const groups = spatialConsensusGeoJSON(current.spatialConsensus, current.retrievals, current.galleryId,
      current.spatialConsensusVisible);
    map.getSource('top10-spatial-consensus')?.setData(groups);
    element.dataset.mapSpatialGroupCount = String(groups.features.length);
    syncRankedMarkers();
    element.dataset.mapCandidateCount = String(current.retrievals.reduce((sum, row) => sum + row.results.length, 0));
    element.dataset.mapCellCount = String(overlay.data.features.length);
    element.dataset.selectedKey = current.selectedKey || '';
    status.missingCellCount = overlay.missingCellKeys.length;
    if (overlay.missingCellKeys.length) {
      status.message = `Faltan ${overlay.missingCellKeys.length} geometrías canónicas del Top-10; se muestran solo sus centros.`;
      onStatus?.(status);
    }
    const grid = map.getSource('catalog-cells');
    const catalog = current.catalogs?.[current.galleryId];
    if (!catalogInitialized || catalog !== appliedCatalog) {
      grid?.setData(catalog
        ? { type: 'FeatureCollection', features: [...catalog.values()] }
        : emptyFeatureCollection());
      appliedCatalog = catalog;
      catalogInitialized = true;
    }
    if (map.getLayer('catalog-cell-grid')) {
      map.setLayoutProperty('catalog-cell-grid', 'visibility', current.gridVisible ? 'visible' : 'none');
    }
    const aerial = current.basemapStyle === 'aerial';
    const tilted = current.mode === '3d';
    map.setPaintProperty('madrid-region-outline-halo', 'line-width', tilted ? 9 : 7);
    map.setPaintProperty('madrid-region-outline', 'line-width', tilted ? REGION_STROKE_3D : REGION_STROKE_2D);
    if (map.getLayer(BUILDING_FOOTPRINTS)) {
      map.setLayoutProperty(BUILDING_FOOTPRINTS, 'visibility', current.buildingsVisible && !aerial ? 'visible' : 'none');
    }
    for (const [name] of orthophotos) {
      if (map.getLayer(name)) map.setLayoutProperty(name, 'visibility', aerial ? 'visible' : 'none');
    }
    for (const [layer, opacity] of [['madrid-roads', 1], ['madrid-road-outlines', .5]]) {
      if (map.getLayer(layer)) map.setPaintProperty(layer, 'line-opacity', aerial ? .22 : opacity);
    }

    if (vegetation) {
      map.setLayoutProperty(TREE_POINTS, 'visibility', current.mode === '2d' ? 'visible' : 'none');
      for (const [id] of TREE_VOLUMES) {
        map.setLayoutProperty(id, 'visibility', current.mode === '3d' && current.vegetationVisible ? 'visible' : 'none');
      }
    }
    const showVolumes = current.mode === '3d' && current.buildingsVisible;
    for (const [id, visible] of [[EXPLICIT_BUILDINGS, basemap.buildings3dAvailable],
      [ESTIMATED_BUILDINGS, current.estimatedVisible]]) {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', showVolumes && visible ? 'visible' : 'none');
    }

  }

  function syncRankedMarkers() {
    const candidates = current.retrievals.flatMap(row => row.results);
    const wanted = new Set(candidates.map(candidate => candidate.key));
    for (const [key, entry] of rankedMarkers) {
      if (!wanted.has(key)) {
        entry.marker.remove();
        rankedMarkers.delete(key);
      }
    }
    for (const candidate of candidates) {
      let entry = rankedMarkers.get(candidate.key);
      if (!entry) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'map-result-marker';
        button.dataset.candidateKey = candidate.key;
        button.addEventListener('click', event => {
          event.preventDefault();
          event.stopPropagation();
          onSelect?.(candidate.key);
        });
        const marker = new MapLibreMarker({ element: button, anchor: 'center' })
          .setLngLat([candidate.lon, candidate.lat])
          .addTo(map);
        entry = { button, marker };
        rankedMarkers.set(candidate.key, entry);
      }
      const { button, marker } = entry;
      button.textContent = String(candidate.rank).padStart(2, '0');
      button.dataset.candidateKey = candidate.key;
      button.classList.toggle('is-top-result', candidate.rank === 1);
      button.classList.toggle('is-selected', candidate.key === current.selectedKey);
      button.setAttribute('aria-label', `Seleccionar candidato ${candidate.rank}: ${candidate.id}`);
      button.setAttribute('aria-pressed', String(candidate.key === current.selectedKey));
      button.title = `Top-${candidate.rank} · ${candidate.id}`;
      marker.setLngLat([candidate.lon, candidate.lat]);
    }
  }

  function recordCoverage() {
    if (!basemap.navigationBounds) return;
    const [[west, south], [east, north]] = basemap.navigationBounds;
    const corners = [[0, 0], [element.clientWidth, 0], [0, element.clientHeight], [element.clientWidth, element.clientHeight]]
      .map(point => map.unproject(point));
    element.dataset.mapCoverageComplete = String(corners.every(({ lng, lat }) =>
      lng >= west && lng <= east && lat >= south && lat <= north));
  }
  map.on('move', event => {
    recordCoverage();
    if (event.originalEvent) frameNeedsSelection = true;
  });
  let overviewVisible = Boolean(overview);
  element.dataset.mapOverview = overviewVisible ? 'visible' : 'unavailable';
  function showOverview(visible) {
    if (!overview || overviewVisible === visible || !map.getLayer('madrid-overview')) return;
    overviewVisible = visible;
    element.dataset.mapOverview = visible ? 'visible' : 'standby';
    map.setPaintProperty('madrid-overview', 'raster-opacity', visible ? 1 : 0);
  }
  map.on('sourcedataloading', event => {
    if (event.sourceId === 'madrid-local') showOverview(true);
  });
  map.on('movestart', event => {
    if (event.regionCameraProbe) return;
    showOverview(true);
    if (current.basemapStyle === 'aerial') element.dataset.mapAerialVisible = 'false';
  });
  map.on('idle', () => {
    if (!styleReady || !basemap.available) return;
    if (map.isSourceLoaded('madrid-local')) showOverview(false);
    recordCoverage();
    const layers = map.getStyle().layers.filter(layer => layer.source === 'madrid-local').map(layer => layer.id);
    const rendered = map.queryRenderedFeatures({ layers });
    element.dataset.mapTileFeatures = String(rendered.length);
    element.dataset.mapBuilding3dRenderedFeatureCount = String(
      rendered.filter(feature => feature.layer.id === EXPLICIT_BUILDINGS).length,
    );
    element.dataset.mapHistoricBuildingCount = String(rendered.filter(feature =>
      feature.properties.patrimonial === true && [EXPLICIT_BUILDINGS, ESTIMATED_BUILDINGS, BUILDING_FOOTPRINTS].includes(feature.layer.id)).length);
    element.dataset.mapAerialResolution = orthophotoTiled ? 'hd' : 'standard';
    element.dataset.mapAerialVisible = String(orthophotos.length > 0 && orthophotos.every(([name]) =>
      map.getLayoutProperty(name, 'visibility') === 'visible' && map.isSourceLoaded(name)));
    element.dataset.mapEstimatedBuildingCount = String(rendered.filter(feature => feature.layer.id === ESTIMATED_BUILDINGS).length);
    if (vegetation && map.getZoom() >= TREE_DETAIL_ZOOM) {
      const layer = current.mode === '3d' ? 'madrid-tree-crowns' : TREE_POINTS;
      const visibleTrees = map.queryRenderedFeatures({ layers: [layer] });
      element.dataset.mapTreeCount = String(new Set(visibleTrees.map(tree => tree.properties.osm_id)).size);
    } else {
      element.dataset.mapTreeCount = '0';
    }

  });
  map.on('click', event => {
    if (styleReady && !inspectTree(map, event.point, event.lngLat)) {
      inspectBuilding(map, event.point, event.lngLat);
    }
  });
  map.on('atlas-candidate-select', event => onSelect?.(event.candidateKey));
  map.on('moveend', event => {
    if (event.regionCameraProbe) return;
    recordFrame();
    const camera = currentCameraView(map);
    element.dataset.mapCenter = camera.center.join(',');
    element.dataset.mapZoom = String(camera.zoom);
    element.dataset.mapPitch = String(camera.pitch);
    element.dataset.mapBearing = String(camera.bearing);
    onViewChange?.(camera);
  });
  map.on('error', event => {
    if (event?.error && /pmtiles|madrid-local/i.test(`${event.error.message} ${event.sourceId || ''}`)) {
      const updated = { ...status, basemap: 'error', buildings3dAvailable: false, message: 'No se pudo leer el PMTiles local; revisa el archivo y sus metadatos.' };
      onStatus?.(updated);
    }
  });

  return {
    renderer: 'maplibre',
    status,
    ready,
    update(next) {
      const previousGallery = current.galleryId;
      current = { ...current, ...next };
      if (next.retrievals && !Object.hasOwn(next, 'spatialConsensus')) current.spatialConsensus = null;
      if (current.galleryId && current.galleryId !== previousGallery) void ensureGalleryCatalog(current.galleryId);
      applyCurrentData();
    },
    resize() {
      if (!destroyed && element.isConnected && element.clientWidth > 0 && element.clientHeight > 0) map.resize();
    },
    flyTo(candidate) {
      if (!candidate || destroyed) return;
      frameNeedsSelection = true;
      map.flyTo({
        center: [candidate.lon, candidate.lat],
        zoom: Math.max(map.getZoom(), 16.5),
        pitch: current.mode === '3d' ? map.getPitch() : 0,
        bearing: current.mode === '3d' ? map.getBearing() : 0,
        duration: reducedMotion() ? 0 : 650,
        essential: false,
      });
    },
    hasRegion(id) { return expanded && regions.some(region => region.id === id); },
    setMode(mode, camera = {}) {
      if (destroyed) return;
      const { regionId, ...manualCamera } = camera;
      const region = expanded
        ? regions.find(item => item.id === regionId) ?? (frameNeedsSelection
          ? selectVisibleRegion(map, regions, element, framedRegion) : framedRegion)
        : null;
      current.mode = mode === '3d' && basemap.available ? '3d' : '2d';
      if (current.mode === '3d') {
        map.dragRotate.enable();
        map.touchPitch.enable();
        map.touchZoomRotate.enableRotation();
        map.keyboard.enableRotation();
      } else {
        map.dragRotate.disable();
        map.touchPitch.disable();
        map.touchZoomRotate.disableRotation();
        map.keyboard.disableRotation();
      }
      element.dataset.mapMode = current.mode;
      element.dataset.mapBuilding3dRenderedFeatureCount = current.mode === '3d' ? 'pending' : '0';
      const duration = reducedMotion() ? 0 : 620;
      if (expanded) {
        showFrame(region, { duration });
      } else {
        map.easeTo({
          pitch: current.mode === '3d' ? 48 : 0,
          bearing: current.mode === '3d' ? (map.getBearing() || 18) : 0,
          ...manualCamera,
          duration,
          essential: false,
        });
      }
      applyCurrentData();
    },
    setBasemapStyle(style) {
      if (!orthophotos.length || destroyed) return;
      current.basemapStyle = style;
      element.dataset.mapAerialResolution = orthophotoTiled ? 'hd' : 'standard';
      element.dataset.mapAerialVisible = 'false';
      applyCurrentData();
    },
    setPitch(pitch) {
      if (!destroyed && current.mode === '3d') map.setPitch(pitch);
    },
    fitCandidates() {
      if (destroyed) return;
      const rows = current.retrievals.flatMap(item => item.results);
      if (!rows.length) return;
      frameNeedsSelection = true;
      const xs = rows.map(row => row.lon), ys = rows.map(row => row.lat);
      map.fitBounds([[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]],
        { padding: 65, maxZoom: 17, pitch: map.getPitch(), bearing: map.getBearing(),
          duration: reducedMotion() ? 0 : 500 });
    },
    setGallery(nextGalleryId) {
      if (!nextGalleryId || destroyed) return;
      current.galleryId = nextGalleryId;
      void ensureGalleryCatalog(nextGalleryId);
      applyCurrentData();
    },
    setBuildings(visible) {
      current.buildingsVisible = Boolean(visible);
      applyCurrentData();
    },
    setEstimatedBuildings(visible) {
      current.estimatedVisible = visible;
      applyCurrentData();
    },
    setVegetation(visible) {
      current.vegetationVisible = visible;
      applyCurrentData();
    },
    setGrid(visible) {
      current.gridVisible = Boolean(visible);
      applyCurrentData();
    },
    reset() {
      if (destroyed) return;
      const duration = reducedMotion() ? 0 : 620;
      if (expanded) showFrame(null, { duration, bearing: 0 });
      else map.fitBounds(boundsFrom(searchArea), { padding: window.innerWidth < 720 ? 24 : 54,
        pitch: current.mode === '3d' ? 48 : 0, bearing: 0, duration });
    },
    north() {
      if (destroyed) return;
      map.easeTo({ bearing: 0, pitch: current.mode === '3d' ? 48 : 0, duration: reducedMotion() ? 0 : 420, essential: false });
    },
    destroy() {
      if (destroyed) return;
      destroyed = true;
      resizeObserver.disconnect();
      for (const { marker } of rankedMarkers.values()) marker.remove();
      rankedMarkers.clear();
      map.remove();
    },
  };
}
