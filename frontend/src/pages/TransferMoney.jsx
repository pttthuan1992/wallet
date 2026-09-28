import { Avatar, Button, Card, Empty, Input, Space, Table, Tag, Typography } from 'antd';
import { BankOutlined, CheckCircleFilled, ClockCircleOutlined, SearchOutlined } from '@ant-design/icons';

import TransferForm from '../components/TransferForm';
import { useCurrentUser, vnd } from '../UserContext';
import { useMemo, useState } from 'react';

function TransferMoney() {
  const { users, wallets, user, wallet, transfers } = useCurrentUser();
  const [selectedRecipient, setSelectedRecipient] = useState(null);
  const [pending, setPending] = useState([]);
  const [showAllRecipients, setShowAllRecipients] = useState(false);
  const [search, setSearch] = useState('');

  const monthOf = (ms) => new Date(ms).toLocaleDateString('en-GB', { month: 'short', year: 'numeric' });

  const nameByWallet = useMemo(
    () =>
      Object.fromEntries(
        wallets.map((item) => [item.id, users.find((u) => u.id === item.user_id)?.name || `Wallet ${item.id}`])
      ),
    [users, wallets]
  );

  const walletIdByUser = useMemo(
    () => Object.fromEntries(wallets.map((item) => [String(item.user_id), item.id])),
    [wallets]
  );

  const allRecipients = wallets
    .filter((item) => item.id !== wallet?.id)
    .map((item) => ({
      name: nameByWallet[item.id],
      accountNumber: String(item.user_id),
      displayAccount: `User ID ${item.user_id}`,
      walletId: item.id,
      initials: (nameByWallet[item.id] || '?').slice(0, 2).toUpperCase(),
      color: '#95b8d1'
    }));
  const recentRecipients = showAllRecipients ? allRecipients : allRecipients.slice(0, 5);

  const history = [
    ...pending,
    ...transfers.map((item) => {
      const outgoing = item.from_wallet_id === wallet?.id;
      const otherId = outgoing ? item.to_wallet_id : item.from_wallet_id;
      const otherName = nameByWallet[otherId] || `Wallet ${otherId}`;
      return {
        key: item.transfer_id,
        dateValue: new Date(item.created_at).getTime(),
        month: monthOf(item.created_at),
        date: new Date(item.created_at).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }),
        recipient: otherName,
        description: `${outgoing ? 'Transfer to' : 'Received from'} ${otherName}`,
        amount: outgoing ? -Number(item.amount) : Number(item.amount),
        status: item.status.charAt(0).toUpperCase() + item.status.slice(1)
      };
    })
  ];

  const addTransfer = (transfer) => {
    setPending((current) => [
      {
        key: `pending-${Date.now()}`,
        dateValue: Date.now(),
        month: monthOf(Date.now()),
        date: 'Just now',
        recipient: transfer.recipient,
        description: `Transfer to ${transfer.recipient}`,
        amount: -Number(transfer.amount),
        status: 'Pending'
      },
      ...current
    ]);
  };

  const filterOptions = (field) => [...new Set(history.map((row) => row[field]))].map((value) => ({ text: value, value }));

  const query = search.trim().toLowerCase();
  const visibleHistory = query
    ? history.filter((row) =>
        [row.date, row.recipient, row.description, row.status, vnd(Math.abs(row.amount)), String(Math.abs(row.amount))]
          .some((value) => value.toLowerCase().includes(query))
      )
    : history;

  const columns = [
    {
      title: 'Date',
      dataIndex: 'date',
      key: 'date',
      width: 125,
      sorter: (a, b) => a.dateValue - b.dateValue,
      defaultSortOrder: 'descend',
      filters: filterOptions('month'),
      onFilter: (value, row) => row.month === value
    },
    {
      title: 'Recipient',
      dataIndex: 'recipient',
      key: 'recipient',
      width: 145,
      filters: filterOptions('recipient'),
      filterSearch: true,
      onFilter: (value, row) => row.recipient === value,
      render: (value) => <strong>{value}</strong>
    },
    { title: 'Description', dataIndex: 'description', key: 'description', render: (value) => <strong>{value}</strong> },
    { title: 'Amount', dataIndex: 'amount', key: 'amount', width: 160, align: 'right', render: (value) => <strong className={Number(value) >= 0 ? 'amount-positive' : 'amount-negative'}>{Number(value) >= 0 ? '+' : '-'}{vnd(Math.abs(Number(value)))}</strong> },
    { title: 'Status', dataIndex: 'status', key: 'status', width: 115, align: 'right', filters: filterOptions('status'), onFilter: (value, row) => row.status === value, render: (value) => <Tag color={value === 'Completed' ? 'success' : value === 'Pending' ? 'warning' : 'error'} icon={value === 'Completed' ? <CheckCircleFilled /> : null}>{value}</Tag> }
  ];

  return (
    <div className="transfer-page">
      <div className="page-heading">
        <div>
          <Typography.Title level={2}>Money Transfer</Typography.Title>
          <Typography.Text type="secondary">Signed in as {user?.name || '—'} · wallet #{wallet?.id ?? '—'}</Typography.Text>
        </div>
        <div className="balance-pill"><span>Available balance</span><strong>{vnd(wallet?.balance)}</strong></div>
      </div>

      <div className="transfer-grid">
        <Card className="transfer-panel" bordered={false}>
          <div className="panel-heading"><div className="panel-icon"><BankOutlined /></div><div><Typography.Title level={4}>Fund transfer instantly</Typography.Title><Typography.Text type="secondary">Transfer funds globally with zero delay.</Typography.Text></div></div>
          <TransferForm fromWalletId={wallet?.id} selectedRecipient={selectedRecipient} walletIdByUser={walletIdByUser} onTransferComplete={addTransfer} />
        </Card>

        <Card className="recipients-panel" bordered={false}>
          <div className="section-heading">
            <Typography.Title level={5}>Recent Recipients</Typography.Title>
            {allRecipients.length > 5 && (
              <Button type="link" onClick={() => setShowAllRecipients((value) => !value)}>
                {showAllRecipients ? 'Show Less' : 'View All'}
              </Button>
            )}
          </div>
          <Space direction="vertical" size={8} className="recipient-list">
            {recentRecipients.map((recipient) => (
              <div className="recipient-row" key={recipient.accountNumber}>
                <Avatar style={{ background: recipient.color, color: '#233044' }}>{recipient.initials}</Avatar>
                <div className="recipient-details"><strong>{recipient.name}</strong><span>{recipient.displayAccount}</span></div>
                <Button size="small" type="primary" ghost onClick={() => setSelectedRecipient(recipient)}>Select</Button>
              </div>
            ))}
          </Space>
        </Card>
      </div>

      <Card className="history-panel" bordered={false}>
        <div className="section-heading"><div><Typography.Title level={4}>Transfer history</Typography.Title><Typography.Text type="secondary">Your latest outgoing transfers</Typography.Text></div><ClockCircleOutlined className="history-clock" /></div>
        {history.length ? (
          <>
            <Input
              allowClear
              prefix={<SearchOutlined />}
              placeholder="Search date, recipient, description, amount, status"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              style={{ marginBottom: 12, maxWidth: 360 }}
            />
            <Table columns={columns} dataSource={visibleHistory} pagination={false} scroll={{ x: 700 }} />
          </>
        ) : (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No transfers yet" />
        )}
      </Card>
    </div>
  );
}

export default TransferMoney;
