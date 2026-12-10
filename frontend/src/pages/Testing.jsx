import { ArrowDownOutlined, ArrowUpOutlined, CheckCircleFilled, CloseCircleFilled } from '@ant-design/icons';
import { Alert, Button, Card, Modal, Progress, Select, Space, Table, Typography, message } from 'antd';
import { useEffect, useMemo, useRef, useState } from 'react';
import { createTransfer, getWallets } from '../api/client';
import { useCurrentUser, vnd } from '../UserContext';
import { GetErrorMessage } from '../utils/messageUtils';
import { buildTransferPlan } from '../utils/transferPlan';

const COUNTS = [100, 1000, 10000, 100000, 1000000];

const toCents = (balance) => Math.round(Number(balance) * 100);
const centsMap = (wallets) => Object.fromEntries(wallets.map((w) => [w.id, toCents(w.balance)]));

function Testing() {
  const { users, refresh } = useCurrentUser();
  const [count, setCount] = useState(COUNTS[0]);
  const [snapshot, setSnapshot] = useState({ wallets: [], plan: buildTransferPlan([], 0) });
  const [current, setCurrent] = useState({});
  const [passed, setPassed] = useState(null);
  const [phase, setPhase] = useState('idle');
  const [sent, setSent] = useState(0);
  const [failed, setFailed] = useState(0);
  const [pending, setPending] = useState(0);
  const [concurrency, setConcurrency] = useState(20);
  const [peak, setPeak] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const startTime = useRef(0);

  const prepare = async (n) => {
    const wallets = await getWallets();
    const next = { wallets, plan: buildTransferPlan(wallets.map((w) => w.balance), n) };
    setSnapshot(next);
    setCurrent(centsMap(wallets));
    setPassed(null);
    return next;
  };

  useEffect(() => {
    prepare(count).catch((error) => message.error(GetErrorMessage(error, 'Failed to load wallets.')));
  }, [count]);

  useEffect(() => {
    if (phase !== 'running') return undefined;
    const timer = setInterval(() => setElapsed((performance.now() - startTime.current) / 1000), 250);
    return () => clearInterval(timer);
  }, [phase]);

  const perform = async () => {
    setSent(0);
    setFailed(0);
    setPending(0);
    setPeak(0);
    setElapsed(0);
    startTime.current = performance.now();
    setPhase('running');
    try {
      const { wallets, plan } = await prepare(count);
      let next = 0;
      let done = 0;
      let errors = 0;
      let held = 0;
      let inFlight = 0;
      let maxInFlight = 0;

      const worker = async () => {
        while (next < plan.size) {
          const i = next++;
          inFlight++;
          maxInFlight = Math.max(maxInFlight, inFlight);
          try {
            const result = await createTransfer({
              from_wallet_id: wallets[plan.from[i]].id,
              to_wallet_id: wallets[plan.to[i]].id,
              amount: plan.amount[i]
            });
            if (result.status !== 'completed') held++;
          } catch {
            errors++;
          }
          inFlight--;
          done++;
          if (done % 100 === 0 || done === plan.size) {
            setSent(done);
            setFailed(errors);
            setPending(held);
            setPeak(maxInFlight);
          }
        }
      };

      await Promise.all(Array.from({ length: Math.min(concurrency, plan.size) }, worker));
      const latest = centsMap(await getWallets());
      setCurrent(latest);
      if (!errors && !held) {
        setPassed(Object.fromEntries(wallets.map((w, i) => [w.id, latest[w.id] === plan.expected[i]])));
      }
      refresh();
    } catch (error) {
      message.error(GetErrorMessage(error, 'Test run failed.'));
    } finally {
      setElapsed((performance.now() - startTime.current) / 1000);
      setPhase('idle');
    }
  };

  const confirm = () => Modal.confirm({
    title: 'Run real transfers?',
    content: `This can send ${count.toLocaleString()} real transfers with up to ${concurrency} client-side requests in flight. It changes balances and can overload the service. Many transfers may be held for review.`,
    okText: 'Run real load test',
    onOk: perform
  });

  const { wallets, plan } = snapshot;
  const running = phase !== 'idle';
  const userName = (userId) => users.find((u) => u.id === userId)?.name || userId;
  const changes = useMemo(() => {
    const values = wallets.map(() => ({ cents: 0, requests: 0 }));
    for (let i = 0; i < plan.size; i++) {
      const amount = plan.amount[i] * 100;
      values[plan.from[i]].cents -= amount;
      values[plan.from[i]].requests++;
      values[plan.to[i]].cents += amount;
      values[plan.to[i]].requests++;
    }
    return values;
  }, [wallets, plan]);
  const rows = wallets.map((w, i) => ({
    key: w.id,
    user: userName(w.user_id),
    current: current[w.id] ?? 0,
    expected: plan.expected[i],
    change: changes[i].cents,
    requests: changes[i].requests,
    passed: passed?.[w.id]
  }));

  return (
    <Card title="Load Test & Backpressure">
      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        <Typography.Paragraph>
          See how the app behaves when many transfers arrive together. Choose how many to send and how many the browser may keep in flight, then watch the progress, time and results.
        </Typography.Paragraph>
        <Alert type="warning" showIcon message="Real transfers; high concurrency can overload the application."
          description="The browser waits for a slot before starting another request. This is client-side throttling, not server-side backpressure: the backend has no configured requests-per-minute rejection limit. Other clients can still send traffic, and browser/network limits may reduce actual simultaneous connections." />
        <Space>
          <Typography.Text>Number of requests</Typography.Text>
          <Select
            value={count}
            onChange={setCount}
            disabled={running}
            style={{ width: 140 }}
            options={COUNTS.map((n) => ({ value: n, label: n.toLocaleString() }))}
          />
          <Typography.Text>Client concurrency</Typography.Text>
          <Select value={concurrency} onChange={setConcurrency} disabled={running} style={{ width: 110 }}
            options={[20, 100, 500, 1000].map((n) => ({ value: n, label: n.toLocaleString() }))} />
          <Button type="primary" onClick={confirm} loading={running} disabled={!plan.size}>
            Perform
          </Button>
        </Space>
        {plan.size < count && wallets.length > 0 && (
          <Alert type="warning" showIcon message={`Only ${plan.size.toLocaleString()} transfers could be planned with the current balances.`} />
        )}
        {(running || sent > 0) && (
          <div>
            <Progress percent={Math.floor((sent / (plan.size || 1)) * 100)} />
            <Typography.Text type="secondary">
              Completed {(sent - failed - pending).toLocaleString()}, pending {pending.toLocaleString()}, failed or unknown {failed.toLocaleString()} / {plan.size.toLocaleString()}.
              {' '}Elapsed {elapsed.toFixed(1)}s; peak client in-flight {peak}.
            </Typography.Text>
          </div>
        )}
        {sent > 0 && (failed > 0 || pending > 0) && (
          <Alert type="warning" showIcon message="Expected balance comparison is unavailable because requests failed or were held for review."
            description="A failed or timed-out request may still have been processed; inspect transfer history before retrying." />
        )}
        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <Typography.Text type="secondary">{rows.length.toLocaleString()} records</Typography.Text>
        </div>
        <Table
          dataSource={rows}
          pagination={false}
          size="small"
          columns={[
            { title: 'User', dataIndex: 'user' },
            { title: 'Current balance', dataIndex: 'current', render: (c) => vnd(c / 100) },
            {
              title: 'Expected if all complete',
              dataIndex: 'expected',
              render: (c, row) => (
                <div>
                  <div>{vnd(c / 100)}</div>
                  <Typography.Text
                    type={row.change === 0 ? 'secondary' : undefined}
                    style={row.change > 0 ? { color: '#389e0d' } : row.change < 0 ? { color: '#cf1322' } : undefined}
                  >
                    {row.change > 0 ? <ArrowUpOutlined /> : row.change < 0 ? <ArrowDownOutlined /> : null}{' '}
                    {vnd(Math.abs(row.change) / 100)} · {row.requests} reqs
                  </Typography.Text>
                </div>
              )
            },
            {
              title: 'Passed',
              dataIndex: 'passed',
              render: (ok) =>
                ok === undefined ? '-' : ok ? (
                  <CheckCircleFilled style={{ color: '#52c41a' }} />
                ) : (
                  <CloseCircleFilled style={{ color: '#ff4d4f' }} />
                )
            }
          ]}
        />
      </Space>
    </Card>
  );
}

export default Testing;
