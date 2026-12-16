import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader } from 'pbf';
import { PMTiles } from 'pmtiles';

const palette = [
  ['landuse', '#e1e4d6'], ['landcover', '#c4d6b8'], ['water', '#a8cfdb'],
  ['building', '#c2c7ca'], ['transportation', '#fffdf8'],
];

async function paintTile(archive, tile, z, x, y) {
  const ctx = tile.getContext('2d');
  ctx.fillStyle = '#eeeee6';
  ctx.fillRect(0, 0, tile.width, tile.height);
  const data = await archive.getZxy(z, x, y);
  if (!data) throw new Error('Falta una tesela del mapa local.');
  const { layers } = new VectorTile(new PbfReader(data.data));
  for (const [name, color] of palette) {
    const layer = layers[name];
    if (!layer) continue;
    const scale = tile.width / layer.extent;
    ctx.fillStyle = ctx.strokeStyle = color;
    ctx.lineWidth = name === 'transportation' ? 1.8 : 1;
    for (let i = 0; i < layer.length; i++) {
      const feature = layer.feature(i);
      if (feature.type !== 2 && feature.type !== 3) continue;
      ctx.beginPath();
      for (const [first, ...rest] of feature.loadGeometry()) {
        ctx.moveTo(first.x * scale, first.y * scale);
        for (const point of rest) ctx.lineTo(point.x * scale, point.y * scale);
        if (feature.type === 3) ctx.closePath();
      }
      if (feature.type === 3) ctx.fill('evenodd');
      else ctx.stroke();
    }
  }
}

// El mapa 2D usa el mismo archivo local cuando Chromium carece de WebGL.
export function localVectorLayer(L, basemap, bounds) {
  const archive = new PMTiles(basemap.url);
  const grid = L.gridLayer({
    bounds, noWrap: true, minNativeZoom: basemap.minZoom, maxNativeZoom: basemap.maxZoom,
    attribution: basemap.attribution, maxZoom: 19,
  });
  grid.createTile = ({ x, y, z }, done) => {
    const tile = document.createElement('canvas');
    tile.width = tile.height = grid.getTileSize().x;
    paintTile(archive, tile, z, x, y).then(() => done(null, tile), error => done(error, tile));
    return tile;
  };
  return grid;
}

// Este mosaico permanece en memoria. Al mover la cámara cubre la zona
// visible mientras MapLibre lee del PMTiles las teselas de mayor detalle.
export async function localOverview(basemap, Mercator) {
  const tiles = new PMTiles(basemap.url);
  const zoom = Math.max(basemap.minZoom, Math.min(13, basemap.maxZoom));
  const n = 2 ** zoom;
  const [sw, ne] = basemap.navigationBounds.map(corner => Mercator.fromLngLat(corner));
  const x0 = Math.floor(sw.x * n), x1 = Math.ceil(ne.x * n);
  const y0 = Math.floor(ne.y * n), y1 = Math.ceil(sw.y * n);
  const size = 512;
  const mosaic = document.createElement('canvas');
  mosaic.width = (x1 - x0) * size;
  mosaic.height = (y1 - y0) * size;
  const ctx = mosaic.getContext('2d');
  const pending = [];
  for (let x = x0; x < x1; x++) {
    for (let y = y0; y < y1; y++) {
      const tile = document.createElement('canvas');
      tile.width = tile.height = size;
      pending.push(paintTile(tiles, tile, zoom, x, y).then(() => ctx.drawImage(tile, (x - x0) * size, (y - y0) * size)));
    }
  }
  await Promise.all(pending);
  const coordinates = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
    .map(([x, y]) => new Mercator(x / n, y / n).toLngLat().toArray());
  return { type: 'image', url: mosaic.toDataURL(), coordinates };
}
