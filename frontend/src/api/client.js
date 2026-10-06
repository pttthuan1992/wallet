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

export async function getUserProfile(userId) {
  const response = await api.get(`/user/${userId}`);
  return response.data;
}

export async function updateUserProfile(userId, payload) {
  const response = await api.put('/user', { id: userId, ...payload });
  return response.data;
}

export async function createTransfer(payload) {
  const body = { transfer_id: crypto.randomUUID(), ...payload };
  try {
    return (await api.post('/transfer', body)).data;
  } catch (error) {
    if (error.response) throw error; // server answered (4xx/5xx): don't retry
    return (await api.post('/transfer', body)).data; // no answer: safe to retry with the same id
  }
}

export default api;
