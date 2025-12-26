import React, { useState, useRef, useEffect } from 'react';
import { Button, Input, Card, List, Typography, Avatar, Spin, Tag, Alert, Tooltip } from 'antd';
import { RobotOutlined, SendOutlined, UserOutlined, ToolOutlined, DashboardOutlined } from '@ant-design/icons';
import ReactMarkdown from 'react-markdown';
import { sendChatMessage, ChatResponse, TraceData } from '../services/api';
import TracePanel from './TracePanel';

const { TextArea } = Input;
const { Text } = Typography;

interface Message {
    role: 'user' | 'assistant' | 'tool';
    content: string;
    data?: Record<string, unknown>;
    tool_used?: string;
    trace?: TraceData;
}

const ChatWindow: React.FC = () => {
    const [isOpen, setIsOpen] = useState(false);
    const [tracePanelOpen, setTracePanelOpen] = useState(false);
    const [latestTrace, setLatestTrace] = useState<TraceData | null>(null);
    const [messages, setMessages] = useState<Message[]>([
        {
            role: 'assistant',
            content: '您好！我是商机智能助手，可以帮您查询销售业绩、公司画像、推荐相似客户等。',
        },
    ]);
    const [inputValue, setInputValue] = useState('');
    const [loading, setLoading] = useState(false);
    const [currentTool, setCurrentTool] = useState<string | null>(null);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, currentTool]);

    const handleSend = async () => {
        if (!inputValue.trim() || loading) return;

        const userMessage = inputValue.trim();
        setInputValue('');
        setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
        setLoading(true);
        setCurrentTool('thinking'); // 显示思考中

        try {
            const response: ChatResponse = await sendChatMessage(userMessage);

            // 如果有工具调用，先显示工具信息
            if (response.tool_used) {
                setCurrentTool(response.tool_used);
                await new Promise(r => setTimeout(r, 300)); // 短暂延迟让用户看到工具
            }

            // 保存 trace 数据
            if (response.trace) {
                setLatestTrace(response.trace);
            }

            setMessages((prev) => [
                ...prev,
                {
                    role: 'assistant',
                    content: response.answer,
                    data: response.data,
                    tool_used: response.tool_used,
                    trace: response.trace,
                },
            ]);
        } catch (error) {
            console.error('Chat error:', error);
            const errorMsg = error instanceof Error ? error.message : '未知错误';
            setMessages((prev) => [
                ...prev,
                {
                    role: 'assistant',
                    content: `查询出错: ${errorMsg}`,
                },
            ]);
        } finally {
            setLoading(false);
            setCurrentTool(null);
        }
    };

    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const toolNameMap: Record<string, string> = {
        'analyze_sales_performance': '📊 分析销售业绩',
        'get_company_profile': '🏢 获取公司画像',
        'recommend_similar_companies': '🔍 推荐相似客户',
        'find_common_contacts': '🔗 查找共同联系人',
        'search_company': '🔎 搜索公司',
        'get_dashboard_stats': '📈 获取统计数据',
        'database_query': '💾 数据库查询',
        'thinking': '🤔 思考中...',
    };

    return (
        <>
            {/* 悬浮按钮 */}
            <Button
                type="primary"
                shape="circle"
                size="large"
                icon={<RobotOutlined />}
                onClick={() => setIsOpen(!isOpen)}
                style={{
                    position: 'fixed',
                    right: 24,
                    bottom: 24,
                    width: 56,
                    height: 56,
                    boxShadow: '0 4px 12px rgba(0,0,0,0.25)',
                    background: '#52c41a',
                    borderColor: '#52c41a',
                    zIndex: 1000,
                }}
            />

            {/* 聊天窗口 */}
            {isOpen && (
                <Card
                    title={
                        <span>
                            <RobotOutlined style={{ marginRight: 8 }} />
                            AI 助手
                        </span>
                    }
                    extra={
                        <div style={{ display: 'flex', gap: 4 }}>
                            <Tooltip title="查看 Trace">
                                <Button
                                    type="text"
                                    icon={<DashboardOutlined />}
                                    onClick={() => setTracePanelOpen(true)}
                                    style={{ color: latestTrace ? '#1890ff' : '#999' }}
                                />
                            </Tooltip>
                            <Button type="text" onClick={() => setIsOpen(false)}>×</Button>
                        </div>
                    }
                    style={{
                        position: 'fixed',
                        right: 24,
                        bottom: 96,
                        width: 400,
                        height: 520,
                        boxShadow: '0 8px 24px rgba(0,0,0,0.2)',
                        borderRadius: 12,
                        zIndex: 999,
                        display: 'flex',
                        flexDirection: 'column',
                    }}
                    styles={{
                        body: {
                            flex: 1,
                            display: 'flex',
                            flexDirection: 'column',
                            padding: 0,
                            overflow: 'hidden',
                        }
                    }}
                >
                    {/* 消息列表 */}
                    <div style={{ flex: 1, overflow: 'auto', padding: 12 }}>
                        <List
                            dataSource={messages}
                            renderItem={(msg) => (
                                <List.Item style={{ border: 'none', padding: '6px 0' }}>
                                    <List.Item.Meta
                                        avatar={
                                            <Avatar
                                                icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                                                size="small"
                                                style={{
                                                    backgroundColor: msg.role === 'user' ? '#1890ff' : '#52c41a',
                                                }}
                                            />
                                        }
                                        title={
                                            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                                <Text type="secondary" style={{ fontSize: 11 }}>
                                                    {msg.role === 'user' ? '您' : 'AI 助手'}
                                                </Text>
                                                {msg.tool_used && (
                                                    <Tag
                                                        icon={<ToolOutlined />}
                                                        color="processing"
                                                        style={{ fontSize: 10, padding: '0 4px' }}
                                                    >
                                                        {toolNameMap[msg.tool_used] || msg.tool_used}
                                                    </Tag>
                                                )}
                                            </div>
                                        }
                                        description={
                                            <div
                                                style={{
                                                    background: msg.role === 'user' ? '#e6f7ff' : '#f6ffed',
                                                    padding: '8px 12px',
                                                    borderRadius: 8,
                                                    fontSize: 13,
                                                    lineHeight: 1.6,
                                                }}
                                            >
                                                <ReactMarkdown
                                                    components={{
                                                        p: ({ children }) => <p style={{ margin: '4px 0' }}>{children}</p>,
                                                        strong: ({ children }) => <strong style={{ color: '#1890ff' }}>{children}</strong>,
                                                        ul: ({ children }) => <ul style={{ margin: '4px 0', paddingLeft: 16 }}>{children}</ul>,
                                                        li: ({ children }) => <li style={{ margin: '2px 0' }}>{children}</li>,
                                                    }}
                                                >
                                                    {msg.content}
                                                </ReactMarkdown>
                                            </div>
                                        }
                                    />
                                </List.Item>
                            )}
                        />

                        {/* 工具调用显示 */}
                        {loading && currentTool && (
                            <Alert
                                type="info"
                                showIcon
                                icon={<Spin size="small" />}
                                message={
                                    <span style={{ fontSize: 12 }}>
                                        {toolNameMap[currentTool] || `调用工具: ${currentTool}`}
                                    </span>
                                }
                                style={{ margin: '8px 0', padding: '6px 12px' }}
                            />
                        )}
                        <div ref={messagesEndRef} />
                    </div>

                    {/* 输入框 */}
                    <div style={{ padding: 12, borderTop: '1px solid #f0f0f0' }}>
                        <TextArea
                            value={inputValue}
                            onChange={(e) => setInputValue(e.target.value)}
                            onKeyDown={handleKeyPress}
                            placeholder="输入您的问题..."
                            autoSize={{ minRows: 1, maxRows: 3 }}
                            style={{ marginBottom: 8 }}
                            disabled={loading}
                        />
                        <Button
                            type="primary"
                            icon={<SendOutlined />}
                            onClick={handleSend}
                            loading={loading}
                            block
                        >
                            发送
                        </Button>
                    </div>
                </Card>
            )}

            {/* Trace 面板 */}
            <TracePanel
                open={tracePanelOpen}
                onClose={() => setTracePanelOpen(false)}
                trace={latestTrace}
            />
        </>
    );
};

export default ChatWindow;
