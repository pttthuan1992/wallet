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
  const response = await api.post('/transfer', payload);
  return response.data;
}

export default api;
