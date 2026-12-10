import { Form, Input, InputNumber, Select, Tabs } from 'antd';
import { createUser, createWallet, deleteUsers, deleteWallets, updateUserProfile, updateWallet } from '../api/client';
import { useCurrentUser, vnd } from '../UserContext';
import Table from '../components/Table';
import SuspiciousTransfers from '../components/SuspiciousTransfers';
import { moneyInputProps } from '../utils/moneyInput';

function UsersTab() {
  const { users, refresh } = useCurrentUser();

  const onAdd = async (values) => {
    await createUser(values.name);
    refresh();
  };

  const onEdit = async (editing, values) => {
    await updateUserProfile(editing.id, { name: values.name });
    refresh();
  };

  const onDelete = async (ids) => {
    await deleteUsers(ids);
    refresh();
  };

  return (
    <Table
      title="Users"
      items={users}
      columns={[
        { title: 'ID', dataIndex: 'id' },
        { title: 'Name', dataIndex: 'name' }
      ]}
      onAdd={onAdd}
      onEdit={onEdit}
      onDelete={onDelete}
      renderFields={() => (
        <Form.Item name="name" label="Name" rules={[{ required: true, message: 'Please enter a name' }]}>
          <Input placeholder="Full name" />
        </Form.Item>
      )}
    />
  );
}

function WalletsTab() {
  const { wallets, users, refresh } = useCurrentUser();
  const userName = (userId) => users.find((u) => u.id === userId)?.name || userId;

  const onAdd = async (values) => {
    await createWallet(values.user_id, values.balance);
    refresh();
  };

  const onEdit = async (editing, values) => {
    await updateWallet(editing.id, values.balance);
    refresh();
  };

  const onDelete = async (ids) => {
    await deleteWallets(ids);
    refresh();
  };

  return (
    <Table
      title="Wallets"
      items={wallets}
      columns={[
        { title: 'ID', dataIndex: 'id' },
        { title: 'Owner', render: (_, record) => userName(record.user_id) },
        { title: 'Balance', render: (_, record) => vnd(record.balance) }
      ]}
      onAdd={onAdd}
      onEdit={onEdit}
      onDelete={onDelete}
      renderFields={(editing) => (
        <>
          <Form.Item name="user_id" label="Owner" rules={[{ required: true, message: 'Please select a user' }]}>
            <Select
              disabled={!!editing?.id}
              options={users.map((u) => ({ value: u.id, label: u.name }))}
              placeholder="Select user"
            />
          </Form.Item>
          <Form.Item name="balance" label="Balance" rules={[{ required: true, message: 'Please enter a balance' }]}>
            <InputNumber {...moneyInputProps} min={0} style={{ width: '100%' }} />
          </Form.Item>
        </>
      )}
    />
  );
}

function Management() {
  return (
    <Tabs
      defaultActiveKey="users"
      items={[
        { key: 'users', label: 'Users', children: <UsersTab /> },
        { key: 'wallets', label: 'Wallets', children: <WalletsTab /> },
        { key: 'suspicious', label: 'Fraud detection handling', children: <SuspiciousTransfers /> }
      ]}
    />
  );
}

export default Management;
