import assert from 'node:assert/strict';
import test from 'node:test';

import { fitProjectedRegion, frameMargins, selectVisibleRegion } from '../src/region-camera.js';

const viewport = { clientWidth: 400, clientHeight: 400 };
const padding = { left: 20, right: 20, top: 20, bottom: 20 };
const square = [[-1, -1], [1, -1], [1, 1], [-1, 1]];

test('a flat fit is reduced until the geometry fits at the actual pitch', () => {
  let state = { center: { lng: 0, lat: 0 }, zoom: 1, bearing: 0, pitch: 0, padding };
  const map = {
    getCenter: () => state.center, getZoom: () => state.zoom, getBearing: () => state.bearing,
    getPitch: () => state.pitch, getPadding: () => state.padding, getMinZoom: () => 0,
    cameraForBounds: () => ({ center: state.center, zoom: 2 }),
    jumpTo: next => { state = { ...state, ...next }; },
    easeTo: next => { state = { ...state, ...next }; },
    project: ([x, y]) => {
      const scale = 50 * 2 ** state.zoom;
      return { x: 200 + x * scale, y: 200 - y * scale * (state.pitch ? 1.25 : 1) };
    },
  };
  assert.ok(fitProjectedRegion(map, square, viewport, { pitch: 48, bearing: 18, padding, duration: 0 }));
  assert.equal(state.pitch, 48);
  assert.ok(state.zoom < 2);
  assert.ok(Object.values(frameMargins(map, square, viewport)).every(value => value >= 20));
});

test('the joint view stays joint and a close view follows the current region', () => {
  const regions = [
    { id: 'centro', coordinates: square },
    { id: 'retiro', coordinates: square.map(([x, y]) => [x + 4, y]) },
  ];
  const map = {
    getCenter: () => ({ lng: 4, lat: 0 }),
    project: ([x, y]) => ({ x: 200 + x * 30, y: 200 + y * 30 }),
  };
  assert.equal(selectVisibleRegion(map, regions, viewport, null), null);
  map.project = ([x, y]) => ({ x: 200 + (x - 4) * 140, y: 200 + y * 140 });
  assert.equal(selectVisibleRegion(map, regions, viewport, regions[0]).id, 'retiro');
});
