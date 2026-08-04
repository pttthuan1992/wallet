import { Layout, Typography } from 'antd';

const { Header } = Layout;

function HeaderBar() {
  return (
    <Header style={{ padding: '0 24px', background: '#fff', borderBottom: '1px solid #ececec' }}>
      <Typography.Title level={4} style={{ margin: 0, color: '#111' }}>
        Wallet Dashboard
      </Typography.Title>
    </Header>
  );
}

export default HeaderBar;
