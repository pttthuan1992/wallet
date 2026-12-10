// Run: node frontend/src/utils/assistant.check.js
import assert from 'node:assert/strict';
import { buildChatHistory, validateAssistantResult, validateTransferDraft } from './assistant.js';

const history = buildChatHistory([
  { role: 'user', content: 'My monthly activity' },
  { role: 'assistant', content: 'Private amount 987654321', walletData: true },
  { role: 'assistant', content: 'Private recipient Secret Person', assistantResults: [{ kind: 'draft' }] }
]);
assert.equal(history[0].content, 'My monthly activity');
assert.ok(!JSON.stringify(history).includes('987654321'));
assert.ok(!JSON.stringify(history).includes('Secret Person'));

const draft = {
  source_wallet_id: 1, to_wallet_id: 2, recipient_user_id: '100000000002',
  recipient_name: 'Alex', amount: '100000.00', note: 'For lunch'
};
const wallets = [{ id: 2, user_id: '100000000002' }];
assert.equal(validateTransferDraft(draft, 1, wallets), draft);
assert.throws(() => validateTransferDraft(draft, 3, wallets), /different wallet/);
assert.throws(() => validateTransferDraft({ ...draft, to_wallet_id: 99 }, 1, wallets), /recipient/);
assert.throws(() => validateTransferDraft({ ...draft, amount: '1,000' }, 1, wallets), /invalid/);
assert.throws(() => validateTransferDraft({ ...draft, amount: '1' }, 1, wallets), /invalid/);

const record = {
  transfer_id: 't1', from_wallet_id: 1, to_wallet_id: 2, amount: '1000.00',
  status: 'completed', created_at: '2026-12-01T00:00:00', note: '', category: 'Bills'
};
const search = { kind: 'search', source: 'local_database', wallet_id: 1, text: 'Found one', transfers: [record] };
assert.equal(validateAssistantResult(search, 1), search);
assert.throws(() => validateAssistantResult(search, 2), /selected wallet/);
assert.throws(() => validateAssistantResult({
  ...search, transfers: [{ ...record, from_wallet_id: 9, to_wallet_id: 10 }]
}, 1), /invalid/);
assert.throws(() => validateAssistantResult({
  kind: 'help', source: 'application_docs', wallet_id: 1, text: 'Help',
  sources: [{ id: 'fake', title: 'Fake', excerpt: 'Fake', path: 'https://example.test' }]
}, 1), /invalid/);
assert.throws(() => validateAssistantResult({
  kind: 'category', source: 'user_submitted_text', wallet_id: 1,
  category: 'Unsupported', confidence: 'high', explanation: 'Invalid label'
}, 1), /invalid/);
console.log('assistant privacy and draft checks ok');
