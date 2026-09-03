import { useMemo } from 'react';
import { Card, Col, Row, Statistic, Typography } from 'antd';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

import { useCurrentUser, vnd } from '../UserContext';

function Dashboard() {
  const { user, wallet, transfers } = useCurrentUser();
  const completed = transfers.filter((item) => item.status === 'completed');
  const moneyIn = completed
    .filter((item) => item.to_wallet_id === wallet?.id)
    .reduce((sum, item) => sum + Number(item.amount), 0);
  const moneyOut = completed
    .filter((item) => item.from_wallet_id === wallet?.id)
    .reduce((sum, item) => sum + Number(item.amount), 0);

  // Running balance per month, back-calculated so the last point equals today's balance.
  const data = useMemo(() => {
    const byMonth = new Map();
    [...completed]
      .sort((a, b) => new Date(a.created_at) - new Date(b.created_at))
      .forEach((item) => {
        const key = new Date(item.created_at).toLocaleDateString('en-US', { month: 'short', year: '2-digit' });
        const delta = item.to_wallet_id === wallet?.id ? Number(item.amount) : -Number(item.amount);
        byMonth.set(key, (byMonth.get(key) || 0) + delta);
      });
    const months = [...byMonth.entries()];
    let running = Number(wallet?.balance || 0) - months.reduce((sum, [, value]) => sum + value, 0);
    return months.map(([date, delta]) => ({ date, balance: (running += delta) }));
  }, [transfers, wallet]);

  return (
    <div>
      <Row gutter={[24, 24]}>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20, background: '#5c6fff', color: '#fff' }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Current Balance" value={vnd(wallet?.balance)} valueStyle={{ color: '#fff', fontSize: 28 }} />
            <Typography.Text style={{ color: 'rgba(255,255,255,0.75)' }}>Signed in as {user?.name || '—'}</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20 }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Transfers" value={transfers.length} />
            <Typography.Text type="secondary">Total wallet activity</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20 }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Money In" value={vnd(moneyIn)} />
            <Typography.Text type="secondary">Completed incoming</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20 }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Money Out" value={vnd(moneyOut)} />
            <Typography.Text type="secondary">Completed outgoing</Typography.Text>
          </Card>
        </Col>
      </Row>

      <Card title="Wallet Analytics" style={{ marginTop: 24, borderRadius: 20 }}>
        <Typography.Paragraph style={{ marginBottom: 24 }}>
          Your wallet history, month by month. Balances are reconstructed from completed transfers.
        </Typography.Paragraph>
        <div style={{ width: '100%', height: 340 }}>
          <ResponsiveContainer>
            <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="walletGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#7c3aed" stopOpacity={0.8} />
                  <stop offset="95%" stopColor="#7c3aed" stopOpacity={0.1} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="date" tickLine={false} axisLine={false} />
              <YAxis tickLine={false} axisLine={false} tickFormatter={(value) => `${Math.round(value / 1e6)}M`} />
              <Tooltip formatter={(value) => vnd(value)} />
              <Area type="monotone" dataKey="balance" stroke="#7c3aed" fill="url(#walletGradient)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

export default Dashboard;
