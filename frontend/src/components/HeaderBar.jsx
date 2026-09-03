import { Avatar, Badge, Button, Dropdown, Layout, Popover, Space, Typography } from 'antd';
import { BellOutlined, DownOutlined, UserOutlined } from '@ant-design/icons';

import { useCurrentUser } from '../UserContext';

const { Header } = Layout;

function HeaderBar() {
  const { users, user, selectUser } = useCurrentUser();
  const profileItems = users.map((item) => ({
    key: String(item.id),
    icon: <UserOutlined />,
    label: item.name
  }));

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
        <Dropdown
          menu={{
            items: profileItems,
            selectable: true,
            selectedKeys: user ? [String(user.id)] : [],
            onClick: ({ key }) => selectUser(Number(key))
          }}
          placement="bottomRight"
          trigger={['click']}
        >
          <Button className="profile-button" type="text" aria-label="Open profile menu">
            <Avatar className="profile-avatar" icon={<UserOutlined />} />
            <span className="profile-name">{user?.name || 'Select user'}</span>
            <DownOutlined className="profile-chevron" />
          </Button>
        </Dropdown>
      </Space>
    </Header>
  );
}

export default HeaderBar;
