import { CheckCircleFilled, CloseCircleFilled } from '@ant-design/icons';
import { Alert, Button, Card, Progress, Select, Space, Table, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { createTransfer, getCompletedTransferCount, getWallets } from '../api/client';
import { useCurrentUser, vnd } from '../UserContext';
import { GetErrorMessage } from '../utils/messageUtils';
import { buildTransferPlan } from '../utils/transferPlan';

const COUNTS = [100, 1000, 10000, 100000, 1000000];
const CONCURRENCY = 20;
const POLL_MS = 1000;
// ponytail: if some transfers dead-letter, "done" falls back to ~10s with no balance/count change.
const SETTLE_POLLS = 10;

const toCents = (balance) => Math.round(Number(balance) * 100);
const centsMap = (wallets) => Object.fromEntries(wallets.map((w) => [w.id, toCents(w.balance)]));
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function Testing() {
  const { users, refresh } = useCurrentUser();
  const [count, setCount] = useState(COUNTS[0]);
  const [snapshot, setSnapshot] = useState({ wallets: [], plan: buildTransferPlan([], 0) });
  const [current, setCurrent] = useState({});
  const [passed, setPassed] = useState(null);
  const [phase, setPhase] = useState('idle');
  const [sent, setSent] = useState(0);
  const [failed, setFailed] = useState(0);
  const [completed, setCompleted] = useState(0);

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

  const perform = async () => {
    setSent(0);
    setFailed(0);
    setCompleted(0);
    setPhase('sending');
    try {
      // Re-plan from fresh balances if the shown plan was already executed.
      const { wallets, plan } = passed ? await prepare(count) : snapshot;
      const baseline = await getCompletedTransferCount();
      let next = 0;
      let done = 0;
      let errors = 0;
      let sending = true;

      const worker = async () => {
        while (next < plan.size) {
          const i = next++;
          try {
            await createTransfer({
              from_wallet_id: wallets[plan.from[i]].id,
              to_wallet_id: wallets[plan.to[i]].id,
              amount: plan.amount[i]
            });
          } catch {
            errors++;
          }
          done++;
          if (done % 100 === 0 || done === plan.size) {
            setSent(done);
            setFailed(errors);
          }
        }
      };

      const poll = async () => {
        let last = '';
        let stable = 0;
        let latest = centsMap(wallets);
        for (;;) {
          await sleep(POLL_MS);
          let finished;
          try {
            const [nextWallets, count] = await Promise.all([getWallets(), getCompletedTransferCount()]);
            latest = centsMap(nextWallets);
            finished = count - baseline;
          } catch {
            continue;
          }
          setCurrent(latest);
          setCompleted(finished);
          if (sending) continue;
          if (finished >= done - errors) {
            // Transfer row and balances commit together, so a read after the count is complete is final.
            latest = centsMap(await getWallets());
            setCurrent(latest);
            return latest;
          }
          const key = `${finished}|${JSON.stringify(latest)}`;
          stable = key === last ? stable + 1 : 0;
          last = key;
          if (stable >= SETTLE_POLLS) return latest;
        }
      };

      const polling = poll();
      await Promise.all(Array.from({ length: CONCURRENCY }, worker));
      sending = false;
      setPhase('settling');
      const latest = await polling;

      setPassed(Object.fromEntries(wallets.map((w, i) => [w.id, latest[w.id] === plan.expected[i]])));
      refresh();
    } catch (error) {
      message.error(GetErrorMessage(error, 'Test run failed.'));
    } finally {
      setPhase('idle');
    }
  };

  const { wallets, plan } = snapshot;
  const running = phase !== 'idle';
  const userName = (userId) => users.find((u) => u.id === userId)?.name || userId;
  const rows = wallets.map((w, i) => ({
    key: w.id,
    user: userName(w.user_id),
    current: current[w.id] ?? 0,
    expected: plan.expected[i],
    passed: passed?.[w.id]
  }));

  return (
    <Card title="Transfer load test">
      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        <Space>
          <Typography.Text>Number of requests</Typography.Text>
          <Select
            value={count}
            onChange={setCount}
            disabled={running}
            style={{ width: 140 }}
            options={COUNTS.map((n) => ({ value: n, label: n.toLocaleString() }))}
          />
          <Button type="primary" onClick={perform} loading={running} disabled={!plan.size}>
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
              Sent {sent.toLocaleString()} / {plan.size.toLocaleString()}, rejected {failed.toLocaleString()} · Completed{' '}
              {completed.toLocaleString()} / {(sent - failed).toLocaleString()}
              {phase === 'settling' && ' — waiting for the queue to finish…'}
            </Typography.Text>
          </div>
        )}
        <Table
          dataSource={rows}
          pagination={false}
          size="small"
          columns={[
            { title: 'User', dataIndex: 'user' },
            { title: 'Current balance', dataIndex: 'current', render: (c) => vnd(c / 100) },
            { title: 'Expected balance', dataIndex: 'expected', render: (c) => vnd(c / 100) },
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
