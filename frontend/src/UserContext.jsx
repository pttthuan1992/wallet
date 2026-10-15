import { createContext, useContext, useEffect, useState } from 'react';

import { getTransfers, getUsers, getWallets } from './api/client';

const UserContext = createContext({
  users: [],
  wallets: [],
  user: null,
  wallet: null,
  transfers: [],
  selectUser: () => {},
  refresh: () => {}
});

export const useCurrentUser = () => useContext(UserContext);

export const vnd = (value) =>
  new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0
  }).format(Number(value) || 0);

export function UserProvider({ children }) {
  const [users, setUsers] = useState([]);
  const [wallets, setWallets] = useState([]);
  const [transfers, setTransfers] = useState([]);
  const [transfersVersion, setTransfersVersion] = useState(0);
  const [userId, setUserId] = useState(() => localStorage.getItem('userId') || null);

  const refresh = () =>
    Promise.all([getUsers(), getWallets()])
      .then(([nextUsers, nextWallets]) => {
        setUsers(nextUsers);
        setWallets(nextWallets);
        setTransfersVersion((v) => v + 1);
      })
      .catch(() => {});

  useEffect(() => {
    refresh();
  }, []);

  const user = users.find((item) => item.id === userId) || users[0] || null;
  const wallet = wallets.find((item) => item.user_id === user?.id) || null;

  useEffect(() => {
    setTransfers([]);
    if (!wallet) return;
    let current = true; // drop responses for a wallet the user already switched away from
    getTransfers(wallet.id)
      .then((rows) => current && setTransfers(rows))
      .catch(() => current && setTransfers([]));
    return () => {
      current = false;
    };
  }, [wallet?.id, transfersVersion]);

  const selectUser = (id) => {
    localStorage.setItem('userId', id);
    setUserId(id);
  };

  return (
    <UserContext.Provider value={{ users, wallets, user, wallet, transfers, selectUser, refresh }}>
      {children}
    </UserContext.Provider>
  );
}
