// Run: node frontend/src/utils/transferPlan.check.js
import assert from 'node:assert';
import { buildTransferPlan } from './transferPlan.js';

const balances = ['100.50', '0', '42000000.00', '7'];
const p = buildTransferPlan(balances, 100000);
const out = balances.map(() => 0);
for (let i = 0; i < p.size; i++) {
  assert.notStrictEqual(p.from[i], p.to[i], 'self transfer');
  assert.ok(p.amount[i] >= 1, 'non-positive amount');
  out[p.from[i]] += p.amount[i];
}
balances.forEach((b, i) => assert.ok(out[i] <= Math.floor(Number(b)), `wallet ${i} overspent`));
const sum = (xs) => xs.reduce((s, x) => s + x, 0);
assert.strictEqual(sum(p.expected), sum(balances.map((b) => Math.round(Number(b) * 100))), 'money not conserved');
assert.strictEqual(p.size, 100000);
assert.strictEqual(buildTransferPlan(['5'], 10).size, 0);
console.log('transferPlan ok');
