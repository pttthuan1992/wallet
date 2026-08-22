import { Avatar, Button, Card, Empty, Space, Table, Tag, Typography } from 'antd';
import { BankOutlined, CheckCircleFilled, ClockCircleOutlined } from '@ant-design/icons';

import TransferForm from '../components/TransferForm';
import { useState } from 'react';

const recentRecipients = [
  { name: 'Sarah Jenkins', accountNumber: '44920', displayAccount: '•••• 4920', initials: 'SJ', color: '#f6c453' },
  { name: 'Marcus Sterling', accountNumber: '1083', displayAccount: '•••• 1083', initials: 'MS', color: '#9ca3af' },
  { name: 'Aisha Vance', accountNumber: '7752', displayAccount: '•••• 7752', initials: 'AV', color: '#e6a17c' },
  { name: 'Dmitri Volkov', accountNumber: '9214', displayAccount: '•••• 9214', initials: 'DV', color: '#85b6c7' },
  { name: 'Jessica Lin', accountNumber: '3381', displayAccount: '•••• 3381', initials: 'JL', color: '#95b8d1' }
];

function TransferMoney() {
  const [selectedRecipient, setSelectedRecipient] = useState(null);
  const [history, setHistory] = useState([
    { key: 'history-1', date: 'May 24, 2024', recipient: 'Acme Corp', description: 'Salary Payment - Acme Corp', amount: 4850, status: 'Completed' },
    { key: 'history-2', date: 'May 23, 2024', recipient: 'Figma Inc.', description: 'Figma Professional Annual', amount: -144, status: 'Completed' },
    { key: 'history-3', date: 'May 22, 2024', recipient: 'Whole Foods', description: 'Whole Foods Market', amount: -84.2, status: 'Completed' },
    { key: 'history-4', date: 'May 21, 2024', recipient: 'Amazon', description: 'Amazon Web Services', amount: -312.5, status: 'Pending' },
    { key: 'history-5', date: 'May 20, 2024', recipient: 'Sarah Jenkins', description: 'Transfer to Sarah Jenkins', amount: -150, status: 'Completed' },
    { key: 'history-6', date: 'May 19, 2024', recipient: 'PG&E', description: 'Pacific Gas & Electric', amount: -92.15, status: 'Failed' }
  ]);

  const addTransfer = (transfer) => {
    setHistory((current) => [
      { ...transfer, key: `${transfer.accountNumber}-${Date.now()}`, date: 'Just now', status: 'Completed' },
      ...current
    ]);
  };

  const columns = [
    { title: 'Date', dataIndex: 'date', key: 'date', width: 125 },
    { title: 'Recipient', dataIndex: 'recipient', key: 'recipient', width: 145, render: (value) => <strong>{value}</strong> },
    { title: 'Description', dataIndex: 'description', key: 'description', render: (value) => <strong>{value}</strong> },
    { title: 'Amount', dataIndex: 'amount', key: 'amount', width: 120, align: 'right', render: (value) => <strong className={Number(value) >= 0 ? 'amount-positive' : 'amount-negative'}>{Number(value) >= 0 ? '+' : '-'}${Math.abs(Number(value)).toFixed(2)}</strong> },
    { title: 'Status', dataIndex: 'status', key: 'status', width: 115, align: 'right', render: (value) => <Tag color={value === 'Completed' ? 'success' : value === 'Pending' ? 'warning' : 'error'} icon={value === 'Completed' ? <CheckCircleFilled /> : null}>{value}</Tag> }
  ];

  return (
    <div className="transfer-page">
      <div className="page-heading">
        <div>
          <Typography.Title level={2}>Money Transfer</Typography.Title>
          <Typography.Text type="secondary">Move money to a trusted recipient in a few seconds.</Typography.Text>
        </div>
        <div className="balance-pill"><span>Available balance</span><strong>$18,472.00</strong></div>
      </div>

      <div className="transfer-grid">
        <Card className="transfer-panel" bordered={false}>
          <div className="panel-heading"><div className="panel-icon"><BankOutlined /></div><div><Typography.Title level={4}>Fund transfer instantly</Typography.Title><Typography.Text type="secondary">Transfer funds globally with zero delay.</Typography.Text></div></div>
          <TransferForm selectedRecipient={selectedRecipient} onTransferComplete={addTransfer} />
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
