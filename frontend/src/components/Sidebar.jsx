import { Layout, Menu, Typography } from 'antd';

const { Sider } = Layout;

function Sidebar({ menuItems, onSelect, selectedKey }) {
  return (
    <Sider breakpoint="lg" collapsedWidth="0" style={{ background: '#f0f6fa' }}>
      <div className="app-logo">
        <Typography.Title level={4} style={{ color: '#111', margin: 0, lineHeight: '64px' }}>
          Meteor Wallet
        </Typography.Title>
      </div>
      <Menu theme="light" mode="inline" selectedKeys={[selectedKey]} items={menuItems} onSelect={onSelect} style={{ background: '#f0f6fa', borderRight: 'none' }} />
    </Sider>
  );
}

export default Sidebar;
