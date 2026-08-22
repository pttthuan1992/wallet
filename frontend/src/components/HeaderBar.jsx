import { Avatar, Badge, Button, Dropdown, Layout, Popover, Space, Typography } from 'antd';
import { BellOutlined, DownOutlined, LogoutOutlined, SettingOutlined, UserOutlined } from '@ant-design/icons';

const { Header } = Layout;

function HeaderBar() {
  const profileItems = [
    { key: 'profile', icon: <UserOutlined />, label: 'My profile' },
    { key: 'settings', icon: <SettingOutlined />, label: 'Settings' },
    { type: 'divider' },
    { key: 'logout', icon: <LogoutOutlined />, label: 'Sign out' }
  ];

  const notificationContent = (
    <div className="notification-popover">
      <Typography.Text strong>Notifications</Typography.Text>
      <div className="notification-item">
        <span className="notification-dot" />
        <div><strong>Welcome back</strong><span>Your wallet is ready to use.</span></div>
      </div>
      <div className="notification-item">
        <span className="notification-dot" />
        <div><strong>Transfer updates</strong><span>You have 2 recent account activities.</span></div>
      </div>
    </div>
  );

  return (
    <Header className="app-header">
      <Typography.Title level={4} className="header-title">Wallet Dashboard</Typography.Title>
      <Space className="header-actions" size={14}>
        <Popover trigger="click" placement="bottomRight" content={notificationContent}>
          <Badge count={2} size="small" offset={[-2, 3]}>
            <Button className="header-icon-button" type="text" shape="circle" aria-label="View notifications" icon={<BellOutlined />} />
          </Badge>
        </Popover>
        <Dropdown menu={{ items: profileItems }} placement="bottomRight" trigger={['click']}>
          <Button className="profile-button" type="text" aria-label="Open profile menu">
            <Avatar className="profile-avatar" icon={<UserOutlined />} />
            <span className="profile-name">Alex Morgan</span>
            <DownOutlined className="profile-chevron" />
          </Button>
        </Dropdown>
      </Space>
    </Header>
  );
}

export default HeaderBar;
