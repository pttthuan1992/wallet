import { createContext, useContext, useEffect, useState } from 'react';

import {
  createWalletChatSelection, getTransfers, getUsers, getWallets,
  revokeWalletChatSelection
} from './api/client';

const UserContext = createContext({
  users: [],
  wallets: [],
  user: null,
  wallet: null,
  transfers: [],
  selectionVersion: 0,
  walletChat: { token: null, error: '', loading: false },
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
  const [selectionVersion, setSelectionVersion] = useState(0);
  const [walletChat, setWalletChat] = useState({
    token: null, error: '', loading: false, key: null
  });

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
  const selectionKey = `${user?.id}:${wallet?.id}:${selectionVersion}`;

  useEffect(() => {
    let active = true;
    let issuedToken = null;
    const revoke = (token) => revokeWalletChatSelection(token).catch(() => {
      console.warn('Could not revoke the previous wallet selection; it expires automatically.');
    });
    setWalletChat({ token: null, error: '', loading: Boolean(wallet), key: selectionKey });
    if (wallet) {
      createWalletChatSelection(user.id, wallet.id)
        .then(({ token }) => {
          if (typeof token !== 'string' || token.length < 32) {
            throw new Error('Invalid wallet selection response.');
          }
          issuedToken = token;
          if (!active) {
            revoke(token);
            return;
          }
          setWalletChat({ token, error: '', loading: false, key: selectionKey });
        })
        .catch((error) => {
          if (!active) return;
          const message = error.response?.data?.message;
          setWalletChat({
            token: null,
            error: typeof message === 'string'
              ? message : 'Cannot start local wallet chat. Check the backend connection.',
            loading: false,
            key: selectionKey
          });
        });
    }
    return () => {
      active = false;
      if (issuedToken) revoke(issuedToken);
    };
  }, [selectionKey]);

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
    setSelectionVersion((version) => version + 1);
  };

  return (
    <UserContext.Provider value={{
      users, wallets, user, wallet, transfers, selectUser, refresh, selectionVersion,
      walletChat: walletChat.key === selectionKey
        ? walletChat : { token: null, error: '', loading: true }
    }}>
      {children}
    </UserContext.Provider>
  );
}
