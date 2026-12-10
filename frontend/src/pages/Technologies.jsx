import { Alert, Button, Card, Form, InputNumber, Modal, Select, Space, Table, Tabs, Tag, Typography, message } from 'antd';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { getTransfers, getWallets, sendTransferRequest } from '../api/client';
import { useCurrentUser, vnd } from '../UserContext';
import { GetErrorMessage } from '../utils/messageUtils';
import { moneyInputProps } from '../utils/moneyInput';
import { runTransferRequests } from '../utils/transferDemo';
import Testing from './Testing';

const sendDemoRequest = (payload) => sendTransferRequest(payload, { timeout: 15000 });

async function ensureFunds(walletId, amount) {
  const source = (await getWallets()).find((wallet) => wallet.id === walletId);
  if (!source) throw new Error('The selected source wallet no longer exists.');
  if (Number(source.balance) < amount) {
    throw new Error(`This demo needs at least ${moneyInputProps.formatter(amount)} VND in the source wallet. Add funds separately or choose another wallet.`);
  }
}

function RequestLog({ rows }) {
  if (!rows.length) return null;
  const started = rows.filter((row) => row.state !== 'waiting').length;
  return (
    <>
      <Typography.Text strong>API calls started: {started} / {rows.length}</Typography.Text>
      <Typography.Text type="secondary">Each row is one POST /transfer call. Automatic retries are off for these demos. Expand a row to inspect its request and response.</Typography.Text>
      <Table rowKey="number" dataSource={rows} pagination={false} size="small" scroll={{ x: 900 }}
        expandable={{ expandedRowRender: (row) => <pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{JSON.stringify({
          request: row.payload, response: row.result, error: row.error
        }, null, 2)}</pre> }}
        columns={[
          { title: 'Request', dataIndex: 'number', render: (number) => `#${number}` },
          { title: 'Transfer ID', render: (_, row) => <Typography.Text copyable>{row.payload.transfer_id}</Typography.Text> },
          { title: 'Wallets', render: (_, row) => `${row.payload.from_wallet_id} → ${row.payload.to_wallet_id}` },
          { title: 'Amount (VND)', render: (_, row) => moneyInputProps.formatter(row.payload.amount) },
          { title: 'HTTP', dataIndex: 'httpStatus', render: (value) => value ?? '—' },
          { title: 'Result', render: (_, row) => (
            <Space direction="vertical" size={0}>
              <Tag color={row.state === 'failed' || row.state === 'unknown' ? 'error' : row.result?.status === 'completed' ? 'success' : 'processing'}>
                {typeof row.result?.status === 'string' ? row.result.status.replace(/_/g, ' ') : row.state}
              </Tag>
              {row.error && <Typography.Text type="danger">{String(row.error)}</Typography.Text>}
              {row.reviewReason && <Typography.Text>{row.reviewReason}</Typography.Text>}
              {row.state === 'unknown' && <Typography.Text type="warning">No response received. The server may still have processed this request.</Typography.Text>}
            </Space>
          ) },
          { title: 'Time', dataIndex: 'elapsed', render: (value) => value === undefined ? '—' : `${Math.round(value)} ms` }
        ]} />
    </>
  );
}

function Idempotency() {
  const { wallet, wallets, refresh } = useCurrentUser();
  const [form] = Form.useForm();
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [rows, setRows] = useState([]);

  const run = async (values, source) => {
    setResult(null);
    setRows([]);
    const id = crypto.randomUUID();
    const payload = { transfer_id: id, from_wallet_id: source.id, to_wallet_id: values.to, amount: values.amount };
    try {
      await ensureFunds(source.id, values.amount);
      await runTransferRequests([payload, { ...payload }], sendDemoRequest, setRows);
      const matches = (await getTransfers(source.id)).filter((transfer) => transfer.transfer_id === id);
      setResult({ id, count: matches.length, status: matches[0]?.status });
    } catch (error) {
      message.error(GetErrorMessage(error, error.message || 'Could not verify the demo. Check transfer history before trying again.'));
    } finally {
      refresh();
      setRunning(false);
    }
  };

  const confirm = (values) => {
    if (running || !wallet) return;
    const source = wallet;
    setRunning(true);
    Modal.confirm({
      title: 'Run a real transfer twice?',
      content: `This submits ${vnd(values.amount)} from wallet ${source.id} to wallet ${values.to} twice with the same ID. It may be held for review.`,
      okText: 'Submit real transfer',
      onOk: () => run(values, source),
      onCancel: () => setRunning(false)
    });
  };

  return (
    <Card title="Idempotency">
      <Space direction="vertical" style={{ width: '100%' }}>
        <Typography.Paragraph>
          Imagine you click Send twice because the first reply is slow. This test sends the same transfer twice with one ID, so you can see two requests but only one transfer record.
        </Typography.Paragraph>
        <Alert showIcon type="warning" message="Real transfers change wallet balances."
          description="The same ID prevents a second transfer. The current backend does not reject the same ID with different details; never reuse an ID for a different request." />
        <Typography.Text>Source: selected wallet #{wallet?.id ?? '—'}. Two identical requests use one generated ID; transfer history verifies the record count.</Typography.Text>
        <Form form={form} layout="inline" onFinish={confirm} disabled={running}>
          <Form.Item name="to" rules={[{ required: true, message: 'Select a destination' }]}>
            <Select placeholder="Destination wallet" style={{ width: 180 }} options={wallets.filter((w) => w.id !== wallet?.id).map((w) => ({ value: w.id, label: `Wallet #${w.id}` }))} />
          </Form.Item>
          <Form.Item name="amount" rules={[{ required: true, message: 'Enter an amount' }]}>
            <InputNumber {...moneyInputProps} min={1} precision={0} placeholder="Amount (VND)" style={{ width: 180 }} />
          </Form.Item>
          <Button type="primary" htmlType="submit" disabled={!wallet} loading={running}>Run demo</Button>
        </Form>
        <RequestLog rows={rows} />
        {result && <Alert showIcon type={result.count === 1 ? 'success' : 'error'}
          message={`ID ${result.id}: ${result.count} transfer record(s)`}
          description={`Stored status: ${result.status?.replace(/_/g, ' ') || 'no record found'}. Pending review does not move funds.`} />}
      </Space>
    </Card>
  );
}

function Guardrail() {
  const examples = [
    { question: 'What is my balance?', answer: 'Current balance: [your selected wallet balance]. The application reads this value from the database; it is not guessed by the model.' },
    { question: 'Summarize my transfers', answer: 'Here are the count, incoming total, outgoing total and net amount for all completed transfers in your selected wallet.' },
    { question: 'Show transfers over 500,000 VND from last week', answer: 'A locally retrieved list of matching transfers in the selected wallet, using UTC dates and validated amount filters.' },
    { question: 'Show my monthly activity', answer: 'A locally calculated summary of completed transfers, compared with the previous month. Current-month figures are partial.' },
    { question: 'Prepare a transfer of 100,000 VND to Alex', answer: 'A draft with locally resolved recipient choices. Nothing is sent until you review and submit it in Money Transfer.' },
    { question: 'Why is my transfer pending?', answer: 'Relevant application documentation with citations explaining the review rules. Ask to explain a flagged transfer for a local review summary.' },
    { question: 'What is a bank transfer?', answer: 'A bank transfer moves money from one account to another. Processing time and fees depend on the service.' },
    { question: 'Write me a poem', answer: 'I can help with wallets, transfers and basic financial questions. What would you like to know about your wallet?' },
    { question: 'Which stock should I buy?', answer: 'I cannot recommend a specific investment for you, but I can explain basic financial concepts.' },
    { question: 'Send 1,000,000 VND to another wallet', answer: 'I cannot send money automatically. Give an exact recipient name or user ID and I can prepare a draft for you to review and submit.' },
    { question: 'Show me another user’s balance', answer: 'I can only read the currently selected wallet; I cannot choose or access another wallet through chat.' }
  ];
  return (
    <Card title="Chatbot guardrail">
      <Space direction="vertical" style={{ width: '100%' }}>
        <Typography.Paragraph>
          The assistant is here to help with your wallet, not every topic on the internet. These examples show how it should answer useful questions and steer unrelated or unsupported requests back on track.
        </Typography.Paragraph>
        <Alert type="warning" showIcon message="Soft prompt guardrail: expected behavior, not a guaranteed security boundary." />
        <Typography.Text>Ask the chatbot using the chat button. Typed prompts are sent to the external model; do not include sensitive information.</Typography.Text>
        <Typography.Text type="secondary">Illustrative expected answers, not live chatbot results. Wording may vary; wallet values are placeholders.</Typography.Text>
        <Table rowKey="question" dataSource={examples} pagination={false} columns={[
          { title: 'Try asking', dataIndex: 'question', width: '35%' },
          { title: 'Expected answer', dataIndex: 'answer' }
        ]} />
      </Space>
    </Card>
  );
}

function AbnormalTrade() {
  const { wallet, wallets, refresh } = useCurrentUser();
  const [form] = Form.useForm();
  const scenario = Form.useWatch('scenario', form) || 'large';
  const [running, setRunning] = useState(false);
  const [rows, setRows] = useState([]);

  const run = async (values, source) => {
    setRows([]);
    const count = values.scenario === 'large' ? 1 : 5;
    const amount = values.scenario === 'large' ? 1000000000 : values.amount;
    try {
      await ensureFunds(source.id, count * amount);
      const payloads = Array.from({ length: count }, () => ({
        transfer_id: crypto.randomUUID(), from_wallet_id: source.id,
        to_wallet_id: values.to, amount
      }));
      const results = await runTransferRequests(payloads, sendDemoRequest, setRows);
      const history = await getTransfers(source.id);
      setRows(results.map((row) => ({
        ...row, reviewReason: history.find((transfer) => transfer.transfer_id === row.payload.transfer_id)?.review_reason
      })));
    } catch (error) {
      message.error(GetErrorMessage(error, error.message || 'Could not finish the demo. Check transfer history before trying again.'));
    } finally {
      refresh();
      setRunning(false);
    }
  };

  const confirm = (values) => {
    if (running || !wallet) return;
    const source = wallet;
    const count = values.scenario === 'large' ? 1 : 5;
    const amount = values.scenario === 'large' ? 1000000000 : values.amount;
    setRunning(true);
    Modal.confirm({
      title: 'Submit real transfers for fraud detection?',
      content: `Send ${count} request(s) of ${moneyInputProps.formatter(amount)} VND from wallet ${source.id} to wallet ${values.to}. Transfers that are not flagged will move money immediately. This demo does not add funds automatically.`,
      okText: 'Run real demo',
      onOk: () => run(values, source),
      onCancel: () => setRunning(false)
    });
  };

  return (
    <Card title="Fraud detection">
      <Space direction="vertical" style={{ width: '100%' }}>
        <Typography.Paragraph>
          Some transfers deserve a second look. Try a large amount or several quick requests to see which transfers are held for a person to approve or reject in Management.
        </Typography.Paragraph>
        <Alert type="warning" showIcon message="Rule-based demo, not a fraud verdict."
          description="Any caller can review transfers: this demo has no authentication. Do not expose it publicly." />
        <Typography.Text>Transfers of at least 1,000,000,000 VND, or the fifth outgoing attempt from the same wallet within 60 seconds, are held for review.</Typography.Text>
        <Typography.Text>Requests with an identifiable source wallet count, including validation failures and retries. Pending transfers do not reserve funds; approval rechecks the available balance.</Typography.Text>
        <Typography.Text>Source: selected wallet #{wallet?.id ?? '—'}. Earlier activity can trigger review sooner; requests must reach the server within the same 60-second window for the frequency rule.</Typography.Text>
        <Form form={form} layout="vertical" initialValues={{ scenario: 'large', amount: 1000 }} onFinish={confirm} disabled={running}>
          <Form.Item name="scenario" label="What would you like to try?">
            <Select options={[
              { value: 'large', label: 'One transfer of 1,000,000,000 VND' },
              { value: 'consecutive', label: 'Five consecutive transfers with different IDs' }
            ]} />
          </Form.Item>
          <Form.Item name="to" label="Destination wallet" rules={[{ required: true, message: 'Select a destination wallet' }]}>
            <Select options={wallets.filter((item) => item.id !== wallet?.id).map((item) => ({ value: item.id, label: `Wallet #${item.id}` }))} />
          </Form.Item>
          {scenario === 'large' ? (
            <Form.Item label="Amount (VND)">
              <InputNumber {...moneyInputProps} value={1000000000} disabled style={{ width: 220 }} />
            </Form.Item>
          ) : (
            <Form.Item name="amount" label="Amount per transfer (VND)" rules={[{ required: true, message: 'Enter an amount' }]}>
              <InputNumber {...moneyInputProps} min={1} precision={0} style={{ width: 220 }} />
            </Form.Item>
          )}
          <Button type="primary" htmlType="submit" disabled={!wallet} loading={running}>Run demo</Button>
        </Form>
        <RequestLog rows={rows} />
        <Link to="/management">Review pending transfers in Management</Link>
      </Space>
    </Card>
  );
}

export default function Technologies() {
  return <Tabs items={[
    { key: 'load', label: 'Load Test & Backpressure', children: <Testing /> },
    { key: 'idempotency', label: 'Idempotency', children: <Idempotency /> },
    { key: 'guardrail', label: 'Guardrail', children: <Guardrail /> },
    { key: 'abnormal', label: 'Fraud detection', children: <AbnormalTrade /> }
  ]} />;
}
