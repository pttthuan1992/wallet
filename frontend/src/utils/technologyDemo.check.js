// Run: node frontend/src/utils/technologyDemo.check.js
import assert from 'node:assert/strict';
import { moneyInputProps } from './moneyInput.js';
import { runTransferRequests } from './transferDemo.js';

for (const [input, display, parsed] of [
  [undefined, '', ''],
  [1000000000, '1,000,000,000', '1000000000'],
  ['1,234,567.89', '1,234,567.89', '1234567.89'],
  ['1000.', '1,000.', '1000.'],
  ['1000.1234', '1,000.1234', '1000.1234'],
  ['0', '0', '0']
]) {
  assert.equal(moneyInputProps.formatter(input), display);
  assert.equal(moneyInputProps.parser(display), parsed);
}

const payload = { transfer_id: 'same-id', from_wallet_id: 1, to_wallet_id: 2, amount: 1000 };
const calls = [];
const updates = [];
const results = await runTransferRequests([payload, { ...payload }], async (body) => {
  calls.push(body);
  return { status: 200, data: { transfer_id: body.transfer_id, status: 'completed' } };
}, (rows) => updates.push(rows));
assert.equal(calls.length, 2);
assert.deepEqual(calls[0], calls[1]);
assert.equal(updates[0][0].state, 'waiting', 'old log snapshots must not be mutated');
assert.equal(results[1].state, 'received');
assert.equal(results[1].httpStatus, 200);

let attempts = 0;
const failedThenReceived = await runTransferRequests([payload, payload], async () => {
  if (++attempts === 1) {
    throw { response: { status: 400, data: { message: 'Insufficient balance' } } };
  }
  return { status: 200, data: { status: 'pending_review' } };
}, () => {});
assert.equal(attempts, 2, 'show both submissions even when the first fails');
assert.equal(failedThenReceived[0].state, 'failed');
assert.equal(failedThenReceived[0].httpStatus, 400);
assert.equal(failedThenReceived[0].error, 'Insufficient balance');
assert.equal(failedThenReceived[1].result.status, 'pending_review');

attempts = 0;
const unknown = await runTransferRequests([payload], async () => {
  attempts++;
  throw new Error('Network unavailable');
}, () => {});
assert.equal(attempts, 1, 'a demo must not send hidden retries');
assert.equal(unknown[0].state, 'unknown');
assert.equal(unknown[0].error, 'Network unavailable');
console.log('technology demos ok');
