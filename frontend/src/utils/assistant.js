export const transferCategories = ['Uncategorized', 'Bills', 'Family', 'Reimbursement', 'Shopping', 'Salary', 'Other'];
export const categoryOptions = transferCategories.map((value) => ({ value, label: value }));
const money = (value) => typeof value === 'string' && /^-?\d+(\.\d{1,2})?$/.test(value);
const text = (value, max = 4000) => typeof value === 'string' && value.length <= max;
const integer = (value) => Number.isInteger(value) && value >= 0;
const transfer = (value) => value && text(value.transfer_id, 255) && money(value.amount) &&
  integer(value.from_wallet_id) && integer(value.to_wallet_id) &&
  ['completed', 'pending_review', 'rejected'].includes(value.status) &&
  text(value.created_at, 40) && text(value.note, 500) && transferCategories.includes(value.category);
const totals = (value) => value && integer(value.transfer_count) &&
  money(value.incoming) && money(value.outgoing) && money(value.net);

export function validateAssistantResult(result, walletId) {
  let valid = result && result.wallet_id === walletId;
  if (!valid) throw new Error('The assistant result does not match the selected wallet.');
  if (result.kind === 'help') {
    valid = result.source === 'application_docs' && text(result.text) &&
      Array.isArray(result.sources) && result.sources.length <= 3 && result.sources.every((source) =>
        text(source.id, 80) && text(source.title, 150) && text(source.excerpt, 2000) &&
        ['/transfer', '/management', '/technologies'].includes(source.path));
  } else if (result.kind === 'category') {
    valid = result.source === 'user_submitted_text' && transferCategories.includes(result.category) &&
      ['low', 'medium', 'high'].includes(result.confidence) && text(result.explanation, 500);
  } else {
    valid = result.source === 'local_database' && text(result.text);
    if (result.kind === 'search') {
      valid = valid && Array.isArray(result.transfers) && result.transfers.length <= 20 &&
        result.transfers.every((item) => transfer(item) && (item.from_wallet_id === walletId || item.to_wallet_id === walletId));
    } else if (result.kind === 'monthly') {
      valid = valid && /^\d{4}-\d{2}$/.test(result.month) && totals(result.current) && totals(result.previous);
    } else if (result.kind === 'draft') {
      valid = valid && money(result.amount) && Number(result.amount) >= 1000 &&
        Number(result.amount) <= 9999999999999.99 && text(result.note, 500) &&
        Array.isArray(result.recipients) && result.recipients.length <= 10 && result.recipients.every((recipient) =>
          integer(recipient.wallet_id) && recipient.wallet_id > 0 && recipient.wallet_id !== walletId &&
          typeof recipient.user_id === 'string' && /^\d{1,12}$/.test(recipient.user_id) && text(recipient.name, 100));
    } else if (result.kind === 'fraud') {
      valid = valid && integer(result.related_count) && (!result.transfer ||
        (transfer(result.transfer) && (result.transfer.from_wallet_id === walletId || result.transfer.to_wallet_id === walletId)));
    } else {
      valid = false;
    }
  }
  if (!valid) throw new Error('The assistant returned an invalid result.');
  return result;
}

export function buildChatHistory(messages) {
  return messages.slice(-10).map((item) => ({
    role: item.role,
    content: item.role === 'assistant' && (item.walletData || item.assistantResults?.length)
      ? 'Private tool results were displayed locally. Their values are not available to the model.'
      : item.historyContent ?? item.content
  }));
}

export function validateTransferDraft(draft, walletId, wallets) {
  if (!draft || draft.source_wallet_id !== walletId || !money(draft.amount) ||
      Number(draft.amount) < 1000 || Number(draft.amount) > 9999999999999.99 ||
      !text(draft.note, 500) || !text(draft.recipient_name, 100)) {
    throw new Error('The transfer draft is invalid or belongs to a different wallet. Please prepare a new draft.');
  }
  const recipient = wallets.find((wallet) =>
    wallet.id === draft.to_wallet_id && wallet.user_id === draft.recipient_user_id && wallet.id !== walletId);
  if (!recipient) throw new Error('The draft recipient is no longer available. Please prepare a new draft.');
  return draft;
}
