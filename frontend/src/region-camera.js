export function coordinateExtent(coordinates) {
  return coordinates.reduce(([left, top, right, bottom], [x, y]) => [
    Math.min(left, x), Math.min(top, y), Math.max(right, x), Math.max(bottom, y),
  ], [Infinity, Infinity, -Infinity, -Infinity]);
}

export function frameMargins(map, coordinates, element) {
  const extent = coordinateExtent(coordinates.map(coordinate => {
    const { x, y } = map.project(coordinate);
    return [x, y];
  }));
  const [left, top, right, bottom] = extent;
  return { left, top, right: element.clientWidth - right, bottom: element.clientHeight - bottom };
}

function fits(margins, padding) {
  return Object.entries(padding).every(([side, value]) => Number.isFinite(margins[side]) && margins[side] >= value);
}

export function selectVisibleRegion(map, regions, element, focused) {
  const { lng, lat } = map.getCenter();
  const containsCenter = region => {
    const [west, south, east, north] = coordinateExtent(region.coordinates);
    return west <= lng && lng <= east && south <= lat && lat <= north;
  };
  if (focused && containsCenter(focused)) return focused;
  const whole = regions.flatMap(region => region.coordinates);
  if (fits(frameMargins(map, whole, element), { top: 0, bottom: 0, left: 0, right: 0 })) return null;
  return regions.find(containsCenter) ?? null;
}

export function fitProjectedRegion(map, coordinates, element, { pitch, bearing, padding, duration, centerFootprint = false }) {
  const [west, south, east, north] = coordinateExtent(coordinates);
  const bounds = [[west, south], [east, north]];
  const original = {
    center: map.getCenter(), zoom: map.getZoom(), bearing: map.getBearing(),
    pitch: map.getPitch(), padding: map.getPadding(),
  };
  const probe = { regionCameraProbe: true };
  const angles = pitch ? [[pitch, bearing], [pitch, 0], [36, 0], [30, 0]] : [[0, 0]];
  const tested = new Set();
  let target;
  for (const [inclination, rotation] of angles) {
    const key = [inclination, rotation].join(',');
    if (tested.has(key)) continue;
    tested.add(key);
    const seed = map.cameraForBounds(bounds, { bearing: rotation, padding, absolutePadding: true });
    if (!seed) continue;
    // cameraForBounds gives a flat fit. Check the actual perspective after setting pitch.
    for (let step = 0; step <= 16; step++) {
      const zoom = Math.max(map.getMinZoom(), seed.zoom + (centerFootprint ? .75 : 0) - step * .25);
      const camera = { ...seed, zoom, pitch: inclination, bearing: rotation, padding };
      map.jumpTo(camera, probe);
      if (centerFootprint) {
        // En perspectiva, el centro del parque proyectado puede quedar por
        // encima del centro de la pantalla aunque el centro geográfico coincida.
        for (let pass = 0; pass < 2; pass++) {
          const m = frameMargins(map, coordinates, element);
          const dx = (m.left - m.right - padding.left + padding.right) / 2;
          const dy = (m.top - m.bottom - padding.top + padding.bottom) / 2;
          if (Math.max(Math.abs(dx), Math.abs(dy)) < 2) break;
          const c = map.project(map.getCenter());
          map.jumpTo({ center: map.unproject([c.x + dx, c.y + dy]) }, probe);
        }
      }
      const margins = frameMargins(map, coordinates, element);
      const horizontalOffset = (margins.left - padding.left) - (margins.right - padding.right);
      if (fits(margins, padding) && Math.abs(horizontalOffset) <= element.clientWidth * .22) {
        target = { ...camera, center: map.getCenter(), zoom: map.getZoom() };
        break;
      }
      if (zoom === map.getMinZoom()) break;
    }
    if (target) break;
  }
  map.jumpTo(original, probe);
  if (target) map.easeTo({ ...target, duration, essential: false });
  return Boolean(target);
}
