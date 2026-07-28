import { Layout, Typography } from 'antd';

const { Header } = Layout;

function HeaderBar() {
  return (
    <Header style={{ padding: '0 24px', background: '#001529' }}>
      <Typography.Title level={4} style={{ margin: 0, color: '#fff' }}>
        Wallet Dashboard
      </Typography.Title>
    </Header>
  );
}

export default HeaderBar;
