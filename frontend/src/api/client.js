import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json'
  }
});

export async function getUsers() {
  return (await api.get('/users')).data;
}

export async function getWallets() {
  return (await api.get('/wallets')).data;
}

export async function createUser(name) {
  return (await api.post('/user', { name })).data;
}

export async function deleteUsers(userIds) {
  return (await api.delete('/users', { data: userIds })).data;
}

export async function createWallet(userId, balance) {
  return (await api.post('/wallet', { user_id: userId, balance })).data;
}

export async function updateWallet(walletId, balance) {
  return (await api.put('/wallet', { id: walletId, balance })).data;
}

export async function deleteWallets(walletIds) {
  return (await api.delete('/wallets', { data: walletIds })).data;
}

export async function getTransfers(walletId) {
  return (await api.get(`/transfers/${walletId}`)).data;
}

export async function getPendingTransfers() {
  return (await api.get('/transfers/pending')).data;
}

export async function reviewTransfer(transferId, action) {
  return (await api.post(`/transfers/${encodeURIComponent(transferId)}/review`, { action })).data;
}

export async function getUserProfile(userId) {
  const response = await api.get(`/user/${userId}`);
  return response.data;
}

export async function updateUserProfile(userId, payload) {
  const response = await api.put('/user', { id: userId, ...payload });
  return response.data;
}

export function sendTransferRequest(payload, options = {}) {
  return api.post('/transfer', payload, options);
}

export async function createTransfer(payload, { rawResponse = false } = {}) {
  const body = { ...payload, transfer_id: payload.transfer_id ?? crypto.randomUUID() };
  let response;
  try {
    response = await sendTransferRequest(body);
  } catch (error) {
    if (error.response) throw error; // server answered (4xx/5xx): don't retry
    response = await sendTransferRequest(body); // no answer: safe to retry with the same id
  }
  return rawResponse ? response : response.data;
}

export async function getTransferBenchmarkMode() {
  return (await api.get('/transfer/benchmark-mode')).data.enabled;
}

export async function sendChatMessage(message, history, token) {
  return (
    await api.post('/chat', { message, history }, {
      headers: { Authorization: `Bearer ${token}` },
      timeout: 120000
    })
  ).data;
}

export async function suggestTransferCategory(text, token) {
  return (await api.post('/chat/category', { text, consent: true }, {
    headers: { Authorization: `Bearer ${token}` }, timeout: 120000
  })).data;
}

export async function updateTransferCategory(transferId, category, token) {
  return (await api.patch(`/assistant/transfers/${encodeURIComponent(transferId)}/category`, { category }, {
    headers: { Authorization: `Bearer ${token}` }
  })).data;
}

export async function getTransferExplanation(transferId) {
  return (await api.get(`/transfers/${encodeURIComponent(transferId)}/explanation`)).data;
}

export async function createWalletChatSelection(userId, walletId) {
  return (
    await api.post(
      '/demo/wallet-chat/selection',
      { user_id: userId, wallet_id: walletId },
      { timeout: 10000 }
    )
  ).data;
}

export async function revokeWalletChatSelection(token) {
  await api.delete('/demo/wallet-chat/selection', {
    headers: { Authorization: `Bearer ${token}` },
    timeout: 10000
  });
}

export default api;
