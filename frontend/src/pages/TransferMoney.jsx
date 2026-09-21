import { Avatar, Button, Card, Empty, Space, Table, Tag, Typography } from 'antd';
import { BankOutlined, CheckCircleFilled, ClockCircleOutlined } from '@ant-design/icons';

import TransferForm from '../components/TransferForm';
import { useCurrentUser, vnd } from '../UserContext';
import { useMemo, useState } from 'react';

function TransferMoney() {
  const { users, wallets, user, wallet, transfers } = useCurrentUser();
  const [selectedRecipient, setSelectedRecipient] = useState(null);
  const [pending, setPending] = useState([]);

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

  const recentRecipients = wallets
    .filter((item) => item.id !== wallet?.id)
    .slice(0, 5)
    .map((item) => ({
      name: nameByWallet[item.id],
      accountNumber: String(item.user_id),
      displayAccount: `User ID ${item.user_id}`,
      walletId: item.id,
      initials: (nameByWallet[item.id] || '?').slice(0, 2).toUpperCase(),
      color: '#95b8d1'
    }));

  const history = [
    ...pending,
    ...transfers.map((item) => {
      const outgoing = item.from_wallet_id === wallet?.id;
      const otherId = outgoing ? item.to_wallet_id : item.from_wallet_id;
      const otherName = nameByWallet[otherId] || `Wallet ${otherId}`;
      return {
        key: item.transfer_id,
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
        date: 'Just now',
        recipient: transfer.recipient,
        description: `Transfer to ${transfer.recipient}`,
        amount: -Number(transfer.amount),
        status: 'Pending'
      },
      ...current
    ]);
  };

  const columns = [
    { title: 'Date', dataIndex: 'date', key: 'date', width: 125 },
    { title: 'Recipient', dataIndex: 'recipient', key: 'recipient', width: 145, render: (value) => <strong>{value}</strong> },
    { title: 'Description', dataIndex: 'description', key: 'description', render: (value) => <strong>{value}</strong> },
    { title: 'Amount', dataIndex: 'amount', key: 'amount', width: 160, align: 'right', render: (value) => <strong className={Number(value) >= 0 ? 'amount-positive' : 'amount-negative'}>{Number(value) >= 0 ? '+' : '-'}{vnd(Math.abs(Number(value)))}</strong> },
    { title: 'Status', dataIndex: 'status', key: 'status', width: 115, align: 'right', render: (value) => <Tag color={value === 'Completed' ? 'success' : value === 'Pending' ? 'warning' : 'error'} icon={value === 'Completed' ? <CheckCircleFilled /> : null}>{value}</Tag> }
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
          <div className="section-heading"><Typography.Title level={5}>Recent Recipients</Typography.Title><Button type="link">View All</Button></div>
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
        {history.length ? <Table columns={columns} dataSource={history} pagination={false} scroll={{ x: 700 }} /> : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No transfers yet" />}
      </Card>
    </div>
  );
}

export default TransferMoney;
