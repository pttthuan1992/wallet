import { Button, Card, Modal, Popconfirm, Space, Table, Typography, message } from 'antd';
import { useCallback, useEffect, useState } from 'react';
import { getPendingTransfers, getTransferExplanation, reviewTransfer } from '../api/client';
import { useCurrentUser, vnd } from '../UserContext';
import { GetErrorMessage } from '../utils/messageUtils';
import { validateAssistantResult } from '../utils/assistant';

export default function SuspiciousTransfers() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);
  const [reviewing, setReviewing] = useState(null);
  const [explaining, setExplaining] = useState(null);
  const { refresh } = useCurrentUser();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setRows(await getPendingTransfers());
    } catch (error) {
      message.error(GetErrorMessage(error, 'Could not load pending transfers.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const review = async (id, action) => {
    setReviewing(id);
    try {
      await reviewTransfer(id, action);
      message.success(action === 'approve' ? 'Transfer completed.' : 'Transfer rejected.');
      await load();
      refresh();
    } catch (error) {
      message.error(GetErrorMessage(error, 'Could not review transfer.'));
      await load();
    } finally {
      setReviewing(null);
    }
  };

  const reviewAll = async (action) => {
    setReviewing('bulk');
    let succeeded = 0;
    let firstError;
    try {
      for (const row of [...rows].reverse()) {
        try {
          await reviewTransfer(row.transfer_id, action);
          succeeded++;
        } catch (error) {
          firstError ??= GetErrorMessage(error, 'Could not review transfer.');
        }
      }
      const summary = `${succeeded} ${action === 'approve' ? 'approved' : 'rejected'}, ${rows.length - succeeded} failed or unconfirmed.`;
      if (firstError) message.warning(`${summary} First error: ${firstError}`);
      else message.success(summary);
      await load();
      refresh();
    } finally {
      setReviewing(null);
    }
  };

  const explain = async (id) => {
    setExplaining(id);
    try {
      const result = await getTransferExplanation(id);
      validateAssistantResult(result, result.wallet_id);
      if (result.kind !== 'fraud' || result.transfer?.transfer_id !== id) throw new Error('Review summary did not match the requested transfer.');
      Modal.info({
        title: 'Local fraud-review summary',
        content: <Typography.Paragraph>{result.text}</Typography.Paragraph>,
        width: 650
      });
    } catch (error) {
      message.error(GetErrorMessage(error, error.message || 'Could not explain this transfer.'));
    } finally {
      setExplaining(null);
    }
  };

  return (
    <Card title="Fraud detection handling">
      <Space direction="vertical" style={{ width: '100%' }}>
        <Space>
          <Button onClick={load} loading={loading} disabled={reviewing !== null}>Refresh</Button>
          <Popconfirm title={`Approve ${rows.length} pending transfers and move money?`}
            onConfirm={() => reviewAll('approve')}>
            <Button type="primary" disabled={!rows.length || loading || reviewing !== null}>Approve all</Button>
          </Popconfirm>
          <Popconfirm title={`Reject ${rows.length} pending transfers?`} onConfirm={() => reviewAll('reject')}>
            <Button danger disabled={!rows.length || loading || reviewing !== null}>Reject all</Button>
          </Popconfirm>
        </Space>
        <Table rowKey="transfer_id" dataSource={rows} loading={loading} scroll={{ x: 900 }}
          columns={[
            { title: 'Transfer ID', dataIndex: 'transfer_id' },
            { title: 'From wallet', dataIndex: 'from_wallet_id' },
            { title: 'To wallet', dataIndex: 'to_wallet_id' },
            { title: 'Amount', dataIndex: 'amount', render: (amount) => vnd(amount) },
            { title: 'Reason', dataIndex: 'review_reason' },
            { title: 'Created (UTC)', dataIndex: 'created_at' },
            { title: 'Review', render: (_, row) => (
              <Space>
                <Button loading={explaining === row.transfer_id} disabled={explaining !== null}
                  onClick={() => explain(row.transfer_id)}>Explain locally</Button>
                <Popconfirm title="Approve and execute this transfer?" onConfirm={() => review(row.transfer_id, 'approve')}>
                  <Button type="primary" disabled={reviewing !== null}>Approve</Button>
                </Popconfirm>
                <Popconfirm title="Reject this transfer?" onConfirm={() => review(row.transfer_id, 'reject')}>
                  <Button danger disabled={reviewing !== null}>Reject</Button>
                </Popconfirm>
              </Space>
            ) }
          ]} />
      </Space>
    </Card>
  );
}
