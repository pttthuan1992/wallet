import { Alert, Button, Select, Space, Table, Typography } from 'antd';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { vnd } from '../UserContext';

function DraftResult({ result, onDraft }) {
  const [recipientId, setRecipientId] = useState(result.recipients.length === 1 ? result.recipients[0].wallet_id : null);
  const recipient = result.recipients.find((item) => item.wallet_id === recipientId);
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      <Typography.Text>{result.text}</Typography.Text>
      <Typography.Text strong>Draft amount: {vnd(result.amount)}</Typography.Text>
      {result.note && <Typography.Text>Note: {result.note}</Typography.Text>}
      {!!result.recipients.length && (
        <>
          <Select aria-label="Draft recipient" value={recipientId} onChange={setRecipientId} placeholder="Choose the correct recipient"
            style={{ width: '100%' }} options={result.recipients.map((item) => ({
              value: item.wallet_id, label: `${item.name} (${item.user_id}, wallet #${item.wallet_id})`
            }))} />
          <Button type="primary" disabled={!recipient} onClick={() => onDraft({
            source_wallet_id: result.wallet_id, to_wallet_id: recipient.wallet_id,
            recipient_user_id: recipient.user_id, recipient_name: recipient.name,
            amount: result.amount, note: result.note
          })}>Review draft in Money Transfer</Button>
        </>
      )}
    </Space>
  );
}

export default function AssistantResult({ result, onDraft }) {
  if (result.kind === 'draft') return <DraftResult result={result} onDraft={onDraft} />;
  if (result.kind === 'category') return <Typography.Text>{result.category} · {result.confidence} model-reported confidence. {result.explanation}</Typography.Text>;
  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      <Typography.Text>{result.text}</Typography.Text>
      {result.kind === 'search' && (
        <Table rowKey="transfer_id" dataSource={result.transfers} pagination={false} size="small" scroll={{ x: 550 }}
          columns={[
            { title: 'Date (UTC)', dataIndex: 'created_at', render: (value) => value.replace('T', ' ') },
            { title: 'Wallets', render: (_, row) => `${row.from_wallet_id} → ${row.to_wallet_id}` },
            { title: 'Amount', dataIndex: 'amount', render: vnd },
            { title: 'Status', dataIndex: 'status' },
            { title: 'Category', dataIndex: 'category' }
          ]}
          expandable={{ expandedRowRender: (row) => <Typography.Text>#{row.transfer_id} · {row.note || 'No note'}</Typography.Text> }} />
      )}
      {result.kind === 'help' && result.sources.map((source) => (
        <div key={source.id}>
          <Link to={source.path}>[{source.id}] {source.title}</Link>
          <Typography.Paragraph>{source.excerpt}</Typography.Paragraph>
        </div>
      ))}
      {result.kind === 'fraud' && (
        <>
          {result.transfer && <Typography.Text>Transfer #{result.transfer.transfer_id}: {vnd(result.transfer.amount)}</Typography.Text>}
          <Link to="/management">Open Management for manual review</Link>
        </>
      )}
      {result.kind === 'monthly' && <Alert type="info" message="Calculated locally from completed transfers; not AI-written financial advice." />}
    </Space>
  );
}
