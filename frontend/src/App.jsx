import { Layout, theme } from 'antd';
import { Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { UserOutlined, SendOutlined, WalletOutlined, AreaChartOutlined, DashboardOutlined } from '@ant-design/icons';
import HeaderBar from './components/HeaderBar';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import TransferMoney from './pages/TransferMoney';
import Wallet from './pages/Wallet';
import Charts from './pages/Charts';

const { Content, Footer } = Layout;

function App() {
  const navigate = useNavigate();
  const location = useLocation();
  const {
    token: { colorBgContainer }
  } = theme.useToken();

  const routeToKey = {
    '/dashboard': 'dashboard',
    '/transfer': 'transfer',
    '/wallet': 'wallet',
    '/charts': 'charts'
  };

  const selectedKey = routeToKey[location.pathname] || 'dashboard';

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sidebar
        selectedKey={selectedKey}
        menuItems={[
          { key: 'dashboard', icon: <DashboardOutlined />, label: 'Dashboard' },
          { key: 'transfer', icon: <SendOutlined />, label: 'Money Transfer' },
          { key: 'wallet', icon: <WalletOutlined />, label: 'Wallet' },
          { key: 'charts', icon: <AreaChartOutlined />, label: 'Charts' }
        ]}
        onSelect={({ key }) => {
          if (key === 'dashboard') navigate('/dashboard');
          if (key === 'transfer') navigate('/transfer');
          if (key === 'wallet') navigate('/wallet');
          if (key === 'charts') navigate('/charts');
        }}
      />
      <Layout>
        <HeaderBar />
        <Content style={{ margin: '24px 16px 0', background: '#f5f5f5' }}>
          <div style={{ padding: 24, minHeight: 360, background: '#f5f5f5' }}>
            <Routes>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/transfer" element={<TransferMoney />} />
              <Route path="/wallet" element={<Wallet />} />
              <Route path="/charts" element={<Charts />} />
              <Route path="*" element={<Dashboard />} />
            </Routes>
          </div>
        </Content>
        <Footer style={{ textAlign: 'center' }}>Wallet App ©2026</Footer>
      </Layout>
    </Layout>
  );
}

export default App;
