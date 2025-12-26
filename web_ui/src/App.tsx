import React from 'react';
import { Layout, Menu, Typography } from 'antd';
import {
    DashboardOutlined,
    ShareAltOutlined,
    RobotOutlined,
    MonitorOutlined,
} from '@ant-design/icons';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import GraphExplorer from './pages/GraphExplorer';
import TraceDashboard from './pages/TraceDashboard';
import AIChatPage from './pages/AIChatPage';
import ChatWindow from './components/ChatWindow';
import './App.css';

const { Header, Sider, Content } = Layout;
const { Title } = Typography;

const AppLayout: React.FC = () => {
    const location = useLocation();

    const menuItems = [
        {
            key: '/',
            icon: <DashboardOutlined />,
            label: <Link to="/">工作台</Link>,
        },
        {
            key: '/chat',
            icon: <RobotOutlined />,
            label: <Link to="/chat">AI 助手</Link>,
        },
        {
            key: '/graph',
            icon: <ShareAltOutlined />,
            label: <Link to="/graph">图谱探索</Link>,
        },
        {
            key: '/traces',
            icon: <MonitorOutlined />,
            label: <Link to="/traces">Trace 看板</Link>,
        },
    ];

    return (
        <Layout style={{ minHeight: '100vh' }}>
            {/* 侧边栏 */}
            <Sider
                theme="dark"
                width={200}
                style={{
                    background: '#001529',
                    boxShadow: '2px 0 8px rgba(0,0,0,0.15)',
                }}
            >
                <div
                    style={{
                        height: 64,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        borderBottom: '1px solid rgba(255,255,255,0.1)',
                    }}
                >
                    <RobotOutlined style={{ fontSize: 24, color: '#52c41a', marginRight: 8 }} />
                    <Title level={4} style={{ color: '#fff', margin: 0 }}>
                        商机洞察
                    </Title>
                </div>
                <Menu
                    theme="dark"
                    mode="inline"
                    selectedKeys={[location.pathname]}
                    items={menuItems}
                    style={{ borderRight: 0 }}
                />
            </Sider>

            <Layout>
                {/* 顶部栏 */}
                <Header
                    style={{
                        background: 'linear-gradient(90deg, #1890ff 0%, #096dd9 100%)',
                        padding: '0 24px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
                    }}
                >
                    <Title level={4} style={{ color: '#fff', margin: 0 }}>
                        商机知识图谱与 Agent 分析系统
                    </Title>
                    <div style={{ color: 'rgba(255,255,255,0.85)' }}>
                        🕐 {new Date().toLocaleDateString('zh-CN')}
                    </div>
                </Header>

                {/* 内容区 */}
                <Content
                    style={{
                        background: '#f0f2f5',
                        overflow: 'auto',
                    }}
                >
                    <Routes>
                        <Route path="/" element={<Dashboard />} />
                        <Route path="/chat" element={<AIChatPage />} />
                        <Route path="/graph" element={<GraphExplorer />} />
                        <Route path="/traces" element={<TraceDashboard />} />
                    </Routes>
                </Content>
            </Layout>

            {/* AI 助手悬浮窗 */}
            <ChatWindow />
        </Layout>
    );
};

const App: React.FC = () => {
    return (
        <Router>
            <AppLayout />
        </Router>
    );
};

export default App;
