import { Layout, Menu, theme } from 'antd';
import { Route, Routes, useNavigate } from 'react-router-dom';
import { UserOutlined, SendOutlined } from '@ant-design/icons';
import HeaderBar from './components/HeaderBar';
import Sidebar from './components/Sidebar';
import UserProfile from './pages/UserProfile';
import TransferMoney from './pages/TransferMoney';

const { Content, Footer } = Layout;

function App() {
  const navigate = useNavigate();
  const {
    token: { colorBgContainer }
  } = theme.useToken();

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sidebar
        menuItems={[
          { key: 'profile', icon: <UserOutlined />, label: 'User Profile' },
          { key: 'transfer', icon: <SendOutlined />, label: 'Transfer Money' }
        ]}
        onSelect={({ key }) => {
          if (key === 'profile') navigate('/profile');
          if (key === 'transfer') navigate('/transfer');
        }}
      />
      <Layout>
        <HeaderBar />
        <Content style={{ margin: '24px 16px 0' }}>
          <div style={{ padding: 24, minHeight: 360, background: colorBgContainer }}>
            <Routes>
              <Route path="/profile" element={<UserProfile />} />
              <Route path="/transfer" element={<TransferMoney />} />
              <Route path="*" element={<UserProfile />} />
            </Routes>
          </div>
        </Content>
        <Footer style={{ textAlign: 'center' }}>Wallet App ©2026</Footer>
      </Layout>
    </Layout>
  );
}

export default App;
