import test from 'node:test';
import assert from 'node:assert/strict';
import { absolutePosition, descendants, flattenNodes, parentFirst, restoreNodes } from '../src/utils/diagramModel.ts';

const data = { nodeType: 'process', width: 168, height: 56 };
const nested = [
  { id: 'child', parentNode: 'inner', position: { x: 10, y: 12 }, data },
  { id: 'outer', position: { x: 100, y: 200 }, data: { ...data, nodeType: 'group' } },
  { id: 'inner', parentNode: 'outer', position: { x: 24, y: 42 }, data: { ...data, nodeType: 'group' } },
];

test('nested containers save absolute coordinates and restore relative coordinates without drift', () => {
  const saved = flattenNodes(nested);
  assert.deepEqual(saved.find((n) => n.id === 'child').position, { x: 134, y: 254 });
  assert.equal(saved.find((n) => n.id === 'child').parentId, 'inner');
  assert.equal(saved.find((n) => n.id === 'child').parentNode, undefined);
  let roundTrip = restoreNodes(saved);
  for (let i = 0; i < 4; i++) roundTrip = restoreNodes(flattenNodes(roundTrip));
  assert.deepEqual(roundTrip.find((n) => n.id === 'child').position, { x: 10, y: 12 });
  assert.deepEqual(absolutePosition(roundTrip, 'child'), { x: 134, y: 254 });
  assert.deepEqual(nested[0].position, { x: 10, y: 12 }, 'serialization must not move the live child');
});

test('moving a group moves descendants once while preserving local offsets', () => {
  const graph = structuredClone(nested);
  graph.find((n) => n.id === 'outer').position.x += 80;
  assert.deepEqual(absolutePosition(graph, 'child'), { x: 214, y: 254 });
  assert.deepEqual(graph.find((n) => n.id === 'child').position, { x: 10, y: 12 });
});

test('group selection includes nested descendants and parents precede children for Vue Flow', () => {
  assert.deepEqual([...descendants(nested, new Set(['outer']))].sort(), ['child', 'inner', 'outer']);
  assert.deepEqual(parentFirst(nested).map((n) => n.id), ['outer', 'inner', 'child']);
});

test('legacy relative graphs do not receive a second coordinate subtraction', () => {
  const legacy = restoreNodes(nested, false);
  assert.deepEqual(absolutePosition(legacy, 'child'), { x: 134, y: 254 });
});
