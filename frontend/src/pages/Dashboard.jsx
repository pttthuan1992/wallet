import { Card, Col, Row, Statistic, Typography } from 'antd';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

const data = [
  { date: 'Jan', balance: 9200 },
  { date: 'Feb', balance: 9800 },
  { date: 'Mar', balance: 10500 },
  { date: 'Apr', balance: 11800 },
  { date: 'May', balance: 12700 },
  { date: 'Jun', balance: 13200 },
  { date: 'Jul', balance: 14450 }
];

function Dashboard() {
  return (
    <div>
      <Row gutter={[24, 24]}>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20, background: '#5c6fff', color: '#fff' }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Current Balance" value="$18,472" valueStyle={{ color: '#fff', fontSize: 28 }} />
            <Typography.Text style={{ color: 'rgba(255,255,255,0.75)' }}>Available wallet funds</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20 }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Total Accounts" value="4" />
            <Typography.Text type="secondary">Connected accounts</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20 }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Equity Ratio" value="+12%" />
            <Typography.Text type="secondary">Wallet performance</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ borderRadius: 20 }} bodyStyle={{ padding: 24 }}>
            <Statistic title="Debt Equity" value="+6%" />
            <Typography.Text type="secondary">Receivable trend</Typography.Text>
          </Card>
        </Col>
      </Row>

      <Card title="Wallet Analytics" style={{ marginTop: 24, borderRadius: 20 }}>
        <Typography.Paragraph style={{ marginBottom: 24 }}>
          Your wallet history for the past 7 months. Use this chart to track balance changes and monthly growth.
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
              <YAxis tickLine={false} axisLine={false} />
              <Tooltip />
              <Area type="monotone" dataKey="balance" stroke="#7c3aed" fill="url(#walletGradient)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

export default Dashboard;
