import assert from 'node:assert/strict';
import { test } from 'node:test';
import { spatialConsensusGeoJSON } from '../src/map-data.js';

test('only the current gallery and the same ordered top ten can supply consensus layers', () => {
  const results = Array.from({ length: 11 }, (_, index) => ({ id: `c${index + 1}` }));
  const group = {
    type: 'Feature',
    properties: { candidate_ids: ['c1', 'c2'], ranks: [1, 2] },
    geometry: { type: 'MultiPoint', coordinates: [[-3.7, 40.41], [-3.7, 40.42]] },
  };
  const outside = { ...group, properties: { candidate_ids: ['c1', 'c11'], ranks: [1, 11] } };
  const summary = { type: 'FeatureCollection', features: [group, outside] };
  const retrieval = { galleryId: 'fixture', results };
  assert.deepEqual(spatialConsensusGeoJSON(summary, [retrieval], 'fixture').features, [group]);
  assert.deepEqual(spatialConsensusGeoJSON(summary, [retrieval], 'fixture', false).features, []);
  assert.deepEqual(spatialConsensusGeoJSON(summary, [retrieval], 'fixture', true).features, [group]);
  assert.deepEqual(spatialConsensusGeoJSON(summary, [retrieval], 'other').features, []);
  assert.deepEqual(spatialConsensusGeoJSON(summary, [{ ...retrieval, results: [...results].reverse() }],
    'fixture').features, []);
  assert.deepEqual(results.map(row => row.id), Array.from({ length: 11 }, (_, index) => `c${index + 1}`));
});
