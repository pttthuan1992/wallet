import { Layout, theme } from 'antd';
import { Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { SendOutlined, TeamOutlined, AreaChartOutlined, DashboardOutlined, ExperimentOutlined } from '@ant-design/icons';
import HeaderBar from './components/HeaderBar';
import Sidebar from './components/Sidebar';
import ChatBox from './components/ChatBox';
import Dashboard from './pages/Dashboard';
import TransferMoney from './pages/TransferMoney';
import Management from './pages/Management';
import Charts from './pages/Charts';
import Technologies from './pages/Technologies';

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
    '/management': 'management',
    '/charts': 'charts',
    '/technologies': 'technologies'
  };

  const selectedKey = routeToKey[location.pathname] || 'dashboard';

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sidebar
        selectedKey={selectedKey}
        menuItems={[
          { key: 'dashboard', icon: <DashboardOutlined />, label: 'Dashboard' },
          { key: 'transfer', icon: <SendOutlined />, label: 'Money Transfer' },
          { key: 'management', icon: <TeamOutlined />, label: 'Management' },
          { key: 'charts', icon: <AreaChartOutlined />, label: 'Charts' },
          { key: 'technologies', icon: <ExperimentOutlined />, label: 'Technologies' }
        ]}
        onSelect={({ key }) => {
          if (key === 'dashboard') navigate('/dashboard');
          if (key === 'transfer') navigate('/transfer');
          if (key === 'management') navigate('/management');
          if (key === 'charts') navigate('/charts');
          if (key === 'technologies') navigate('/technologies');
        }}
      />
      <Layout>
        <HeaderBar />
        <Content style={{ margin: '24px 16px 0', background: '#f5f5f5' }}>
          <div style={{ padding: 24, minHeight: 360, background: '#f5f5f5' }}>
            <Routes>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/transfer" element={<TransferMoney />} />
              <Route path="/management" element={<Management />} />
              <Route path="/charts" element={<Charts />} />
              <Route path="/technologies" element={<Technologies />} />
              <Route path="*" element={<Dashboard />} />
            </Routes>
          </div>
        </Content>
        <Footer style={{ textAlign: 'center' }}>Meteor Wallet ©2026</Footer>
      </Layout>
      <ChatBox />
    </Layout>
  );
}

export default App;
