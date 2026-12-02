import { readdir, open, readFile, stat } from 'node:fs/promises';
import { join } from 'node:path';
import { PMTiles } from 'pmtiles';

const [directory, expansionPlan] = process.argv.slice(2);
if (!directory || !expansionPlan) throw new Error('Indica el directorio PMTiles y la auditoría de expansión.');
const { regions } = JSON.parse(await readFile(expansionPlan));
const assets = [];

function tileRange(bbox, zoom) {
  const n = 2 ** zoom;
  const x = lon => (lon + 180) / 360 * n;
  const y = lat => (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * n;
  return [Math.floor(x(bbox.west)), Math.ceil(x(bbox.east)) - 1,
    Math.floor(y(bbox.north)), Math.ceil(y(bbox.south)) - 1];
}

for (const name of (await readdir(directory)).filter(name => name.endsWith('.pmtiles')).sort()) {
  const path = join(directory, name);
  const handle = await open(path, 'r');
  try {
    const source = new PMTiles({
      getKey: () => path,
      getBytes: async (offset, length) => {
        const buffer = Buffer.alloc(length);
        const { bytesRead } = await handle.read(buffer, 0, length, offset);
        return { data: buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset + bytesRead) };
      },
    });
    const header = await source.getHeader();
    const metadata = await source.getMetadata();
    const coverage = {};
    for (const [region, { bbox_wgs84: bbox }] of Object.entries(regions)) {
      const lon = (bbox.east + bbox.west) / 2;
      const lat = (bbox.north + bbox.south) / 2;
      const zoom = Math.min(16, header.maxZoom);
      const n = 2 ** zoom;
      const x = Math.floor((lon + 180) / 360 * n);
      const y = Math.floor((1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * n);
      const tileCoverage = [];
      for (let z = header.minZoom; z <= header.maxZoom; z++) {
        const [left, right, top, bottom] = tileRange(bbox, z);
        let present = 0;
        for (let tileX = left; tileX <= right; tileX++) {
          for (let tileY = top; tileY <= bottom; tileY++) {
            if ((await source.getZxy(z, tileX, tileY))?.data.byteLength) present++;
          }
        }
        const required = (right - left + 1) * (bottom - top + 1);
        tileCoverage.push({ zoom: z, required, present });
      }
      coverage[region] = {
        bbox_covers: header.minLon <= bbox.west && header.maxLon >= bbox.east
          && header.minLat <= bbox.south && header.maxLat >= bbox.north,
        central_sample_tile: {
          zoom, x, y, present: header.minZoom <= zoom && !!(await source.getZxy(zoom, x, y)),
        },
        tile_coverage: tileCoverage,
      };
    }
    assets.push({
      name, bytes: (await stat(path)).size, bbox: [header.minLon, header.minLat, header.maxLon, header.maxLat],
      zoom: [header.minZoom, header.maxZoom], source_layers: metadata.vector_layers?.map(layer => layer.id) ?? [],
      regions: coverage,
    });
  } finally {
    await handle.close();
  }
}
console.log(JSON.stringify({ method: 'PMTiles headers and all intersecting z/x/y tiles for each region and asset', assets }, null, 2));
