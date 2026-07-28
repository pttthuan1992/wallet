import { Layout, Menu } from 'antd';

const { Sider } = Layout;

function Sidebar({ menuItems, onSelect }) {
  return (
    <Sider breakpoint="lg" collapsedWidth="0">
      <div style={{ height: 64, margin: 16, background: 'rgba(255,255,255,0.2)', borderRadius: 8 }} />
      <Menu theme="dark" mode="inline" defaultSelectedKeys={["profile"]} items={menuItems} onSelect={onSelect} />
    </Sider>
  );
}

export default Sidebar;
