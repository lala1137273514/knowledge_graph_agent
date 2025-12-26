import React, { useState, useRef, useEffect } from 'react';
import { Layout, Card, Input, Button, List, Avatar, Typography, Spin, Tag, Statistic, Row, Col, Timeline, Divider, Empty } from 'antd';
import {
    SendOutlined,
    RobotOutlined,
    UserOutlined,
    DashboardOutlined,
    ClockCircleOutlined,
    ThunderboltOutlined,
    ToolOutlined,
    DownloadOutlined,
    MenuFoldOutlined,
    MenuUnfoldOutlined
} from '@ant-design/icons';
import MarkdownRenderer from '../components/MarkdownRenderer';
import { sendChatMessage, ChatResponse } from '../services/api';

const { Content, Sider } = Layout;
const { Text } = Typography;
const { TextArea } = Input;

interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
    trace?: TraceData;
    loading?: boolean;
}

interface TraceData {
    trace_id: string;
    ttft_ms: number;
    total_time_ms: number;
    iterations: Array<{
        round: number;
        llm_time_ms?: number;
        tools: Array<{
            name: string;
            args: Record<string, unknown>;
            result_preview: string;
            tool_time_ms: number;
            graphrag_detail?: {
                context: string;
                entities_found: Array<{ keyword: string; matched: string; type: string }>;
                subgraph_nodes: number;
                subgraph_edges: number;
            };
        }>;
    }>;
    langfuse_url?: string;
}

const AIChatPage: React.FC = () => {
    const [messages, setMessages] = useState<Message[]>([]);
    const [inputValue, setInputValue] = useState('');
    const [loading, setLoading] = useState(false);
    const [traceOpen, setTraceOpen] = useState(false);
    const [currentTrace, setCurrentTrace] = useState<TraceData | null>(null);
    const [expandedTools, setExpandedTools] = useState<Set<string>>(new Set());
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSend = async () => {
        if (!inputValue.trim() || loading) return;

        const userMessage: Message = {
            id: `user-${Date.now()}`,
            role: 'user',
            content: inputValue.trim(),
            timestamp: new Date()
        };

        const assistantPlaceholder: Message = {
            id: `assistant-${Date.now()}`,
            role: 'assistant',
            content: '',
            timestamp: new Date(),
            loading: true
        };

        setMessages(prev => [...prev, userMessage, assistantPlaceholder]);
        setInputValue('');
        setLoading(true);

        try {
            const response: ChatResponse = await sendChatMessage(inputValue.trim());

            setMessages(prev => prev.map(msg =>
                msg.id === assistantPlaceholder.id
                    ? {
                        ...msg,
                        content: response.answer,
                        trace: response.trace as TraceData | undefined,
                        loading: false
                    }
                    : msg
            ));

            if (response.trace) {
                setCurrentTrace(response.trace as TraceData);
            }
        } catch (error) {
            setMessages(prev => prev.map(msg =>
                msg.id === assistantPlaceholder.id
                    ? {
                        ...msg,
                        content: '抱歉，处理请求时出现错误，请稍后重试。',
                        loading: false
                    }
                    : msg
            ));
        } finally {
            setLoading(false);
        }
    };

    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const formatTime = (ms: number) => {
        if (!ms) return '-';
        if (ms < 1000) return `${ms.toFixed(0)}ms`;
        return `${(ms / 1000).toFixed(2)}s`;
    };

    const toggleTool = (key: string) => {
        const newSet = new Set(expandedTools);
        if (newSet.has(key)) {
            newSet.delete(key);
        } else {
            newSet.add(key);
        }
        setExpandedTools(newSet);
    };

    const toolNameMap: Record<string, { name: string; color: string }> = {
        'graph_rag_retrieve': { name: 'GraphRAG', color: 'magenta' },
        'analyze_sales_performance': { name: '销售分析', color: 'green' },
        'get_company_profile': { name: '公司画像', color: 'purple' },
    };

    const handleExport = () => {
        if (!currentTrace) return;
        const json = JSON.stringify(currentTrace, null, 2);
        const blob = new Blob([json], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `trace_${currentTrace.trace_id}.json`;
        a.click();
        URL.revokeObjectURL(url);
    };

    return (
        <Layout style={{ height: 'calc(100vh - 64px)', background: '#f5f5f5' }}>
            {/* 主聊天区域 */}
            <Content style={{ display: 'flex', flexDirection: 'column', padding: 16 }}>
                <Card
                    title={
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <RobotOutlined style={{ fontSize: 20, color: '#1890ff' }} />
                            <span>AI 智能助手</span>
                            <Tag color="blue">GraphRAG</Tag>
                        </div>
                    }
                    extra={
                        <Button
                            type={traceOpen ? 'primary' : 'default'}
                            icon={traceOpen ? <MenuFoldOutlined /> : <MenuUnfoldOutlined />}
                            onClick={() => setTraceOpen(!traceOpen)}
                        >
                            {traceOpen ? '隐藏 Trace' : '查看 Trace'}
                        </Button>
                    }
                    style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
                    bodyStyle={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', padding: 0 }}
                >
                    {/* 消息列表 */}
                    <div style={{
                        flex: 1,
                        overflow: 'auto',
                        padding: 16,
                        background: '#fafafa'
                    }}>
                        {messages.length === 0 ? (
                            <Empty
                                image={<RobotOutlined style={{ fontSize: 64, color: '#d9d9d9' }} />}
                                description={
                                    <div>
                                        <div style={{ fontSize: 16, marginBottom: 8 }}>欢迎使用 AI 智能助手</div>
                                        <Text type="secondary">
                                            我可以帮您分析商机数据、查询公司信息、探索关系网络
                                        </Text>
                                    </div>
                                }
                                style={{ marginTop: 100 }}
                            >
                                <div style={{ marginTop: 16 }}>
                                    <Text type="secondary">试试问我：</Text>
                                    <div style={{ display: 'flex', gap: 8, marginTop: 8, flexWrap: 'wrap', justifyContent: 'center' }}>
                                        {['分析王大伟的业绩', '查看创迹无限的关系网络', '推荐高价值客户'].map(q => (
                                            <Tag
                                                key={q}
                                                color="blue"
                                                style={{ cursor: 'pointer', padding: '4px 12px' }}
                                                onClick={() => setInputValue(q)}
                                            >
                                                {q}
                                            </Tag>
                                        ))}
                                    </div>
                                </div>
                            </Empty>
                        ) : (
                            <List
                                dataSource={messages}
                                renderItem={(msg) => (
                                    <List.Item
                                        style={{
                                            border: 'none',
                                            padding: '8px 0',
                                            justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start'
                                        }}
                                    >
                                        <div style={{
                                            display: 'flex',
                                            flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                                            gap: 12,
                                            maxWidth: '80%'
                                        }}>
                                            <Avatar
                                                icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                                                style={{
                                                    background: msg.role === 'user' ? '#1890ff' : '#52c41a',
                                                    flexShrink: 0
                                                }}
                                            />
                                            <div style={{
                                                background: msg.role === 'user' ? '#1890ff' : '#fff',
                                                color: msg.role === 'user' ? '#fff' : '#333',
                                                padding: '12px 16px',
                                                borderRadius: 12,
                                                boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
                                                minWidth: 60
                                            }}>
                                                {msg.loading ? (
                                                    <Spin size="small" />
                                                ) : msg.role === 'user' ? (
                                                    <div>{msg.content}</div>
                                                ) : (
                                                    <MarkdownRenderer content={msg.content} />
                                                )}

                                                {msg.trace && (
                                                    <div style={{ marginTop: 8, borderTop: '1px solid #f0f0f0', paddingTop: 8 }}>
                                                        <Tag
                                                            color="blue"
                                                            style={{ cursor: 'pointer' }}
                                                            onClick={() => {
                                                                setCurrentTrace(msg.trace!);
                                                                setTraceOpen(true);
                                                            }}
                                                        >
                                                            <DashboardOutlined /> Trace: {msg.trace.trace_id}
                                                        </Tag>
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    </List.Item>
                                )}
                            />
                        )}
                        <div ref={messagesEndRef} />
                    </div>

                    {/* 输入区域 */}
                    <div style={{ padding: 16, borderTop: '1px solid #f0f0f0', background: '#fff' }}>
                        <div style={{ display: 'flex', gap: 12 }}>
                            <TextArea
                                value={inputValue}
                                onChange={(e) => setInputValue(e.target.value)}
                                onKeyPress={handleKeyPress}
                                placeholder="输入您的问题... (Enter 发送, Shift+Enter 换行)"
                                autoSize={{ minRows: 1, maxRows: 4 }}
                                disabled={loading}
                                style={{ flex: 1 }}
                            />
                            <Button
                                type="primary"
                                icon={<SendOutlined />}
                                onClick={handleSend}
                                loading={loading}
                                style={{ height: 'auto' }}
                            >
                                发送
                            </Button>
                        </div>
                    </div>
                </Card>
            </Content>

            {/* Trace 侧边栏 */}
            <Sider
                width={420}
                collapsible
                collapsed={!traceOpen}
                collapsedWidth={0}
                trigger={null}
                style={{
                    background: '#fff',
                    borderLeft: '1px solid #f0f0f0',
                    overflow: 'auto'
                }}
            >
                <div style={{ padding: 16 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <DashboardOutlined />
                            <Text strong>Trace 详情</Text>
                        </div>
                        {currentTrace && (
                            <Button size="small" icon={<DownloadOutlined />} onClick={handleExport}>
                                导出
                            </Button>
                        )}
                    </div>

                    {!currentTrace ? (
                        <Empty description="发送消息后查看 Trace" />
                    ) : (
                        <>
                            <Tag color="blue" style={{ marginBottom: 16 }}>ID: {currentTrace.trace_id}</Tag>

                            {/* 性能指标 */}
                            <Card size="small" style={{ marginBottom: 16 }}>
                                <Row gutter={16}>
                                    <Col span={8}>
                                        <Statistic
                                            title={<Text type="secondary" style={{ fontSize: 11 }}>首字时间</Text>}
                                            value={currentTrace.ttft_ms?.toFixed(0) || 0}
                                            suffix="ms"
                                            valueStyle={{ fontSize: 16, color: (currentTrace.ttft_ms || 0) < 3000 ? '#52c41a' : '#faad14' }}
                                            prefix={<ThunderboltOutlined />}
                                        />
                                    </Col>
                                    <Col span={8}>
                                        <Statistic
                                            title={<Text type="secondary" style={{ fontSize: 11 }}>总耗时</Text>}
                                            value={((currentTrace.total_time_ms || 0) / 1000).toFixed(2)}
                                            suffix="s"
                                            valueStyle={{ fontSize: 16 }}
                                            prefix={<ClockCircleOutlined />}
                                        />
                                    </Col>
                                    <Col span={8}>
                                        <Statistic
                                            title={<Text type="secondary" style={{ fontSize: 11 }}>轮次</Text>}
                                            value={Array.isArray(currentTrace.iterations) ? currentTrace.iterations.length : 0}
                                            suffix="轮"
                                            valueStyle={{ fontSize: 16 }}
                                        />
                                    </Col>
                                </Row>
                            </Card>

                            {/* 时间线 */}
                            <Divider orientation="left" style={{ fontSize: 12 }}>执行时间线</Divider>
                            <Timeline
                                items={(Array.isArray(currentTrace.iterations) ? currentTrace.iterations : []).flatMap((iter, iterIdx) => {
                                    const items: any[] = [];

                                    items.push({
                                        color: 'blue',
                                        dot: <ClockCircleOutlined />,
                                        children: (
                                            <div>
                                                <Text strong>轮次 {iter.round} - LLM</Text>
                                                {iter.llm_time_ms && <Tag color="blue" style={{ marginLeft: 8 }}>{formatTime(iter.llm_time_ms)}</Tag>}
                                            </div>
                                        ),
                                    });

                                    (iter.tools || []).forEach((tool, toolIdx) => {
                                        const key = `${iterIdx}-${toolIdx}`;
                                        const toolInfo = toolNameMap[tool.name] || { name: tool.name, color: 'default' };
                                        const isExpanded = expandedTools.has(key);

                                        items.push({
                                            color: 'green',
                                            dot: <ToolOutlined />,
                                            children: (
                                                <div>
                                                    <div style={{ cursor: 'pointer' }} onClick={() => toggleTool(key)}>
                                                        <Tag color={toolInfo.color}>{toolInfo.name}</Tag>
                                                        <Tag>{formatTime(tool.tool_time_ms)}</Tag>
                                                        <Text type="secondary" style={{ fontSize: 10 }}>
                                                            {isExpanded ? '▼' : '▶'}
                                                        </Text>
                                                    </div>

                                                    {isExpanded && (
                                                        <Card size="small" style={{ marginTop: 8, background: '#fafafa', fontSize: 11 }}>
                                                            <div>
                                                                <Text type="secondary">参数:</Text>
                                                                <pre style={{ background: '#f0f0f0', padding: 6, borderRadius: 4, fontSize: 10, maxHeight: 80, overflow: 'auto' }}>
                                                                    {JSON.stringify(tool.args, null, 2)}
                                                                </pre>
                                                            </div>

                                                            {tool.graphrag_detail ? (
                                                                <>
                                                                    <div style={{ marginTop: 8 }}>
                                                                        <Text type="secondary">📊 检索统计:</Text>
                                                                        <div style={{ marginLeft: 8, marginTop: 4 }}>
                                                                            <Tag color="blue">节点: {tool.graphrag_detail.subgraph_nodes}</Tag>
                                                                            <Tag color="green">关系: {tool.graphrag_detail.subgraph_edges}</Tag>
                                                                        </div>
                                                                    </div>
                                                                    {tool.graphrag_detail.entities_found && tool.graphrag_detail.entities_found.length > 0 && (
                                                                        <div style={{ marginTop: 8 }}>
                                                                            <Text type="secondary">🎯 匹配实体:</Text>
                                                                            <div style={{ marginTop: 4 }}>
                                                                                {tool.graphrag_detail.entities_found.map((e, i) => (
                                                                                    <Tag key={i} color="purple" style={{ marginBottom: 4 }}>
                                                                                        {e.keyword} → {e.matched}
                                                                                    </Tag>
                                                                                ))}
                                                                            </div>
                                                                        </div>
                                                                    )}
                                                                    <div style={{ marginTop: 8 }}>
                                                                        <Text type="secondary">📄 图谱上下文:</Text>
                                                                        <pre style={{
                                                                            background: '#f6ffed',
                                                                            border: '1px solid #b7eb8f',
                                                                            padding: 6,
                                                                            borderRadius: 4,
                                                                            fontSize: 10,
                                                                            maxHeight: 200,
                                                                            overflow: 'auto',
                                                                            whiteSpace: 'pre-wrap'
                                                                        }}>
                                                                            {tool.graphrag_detail.context}
                                                                        </pre>
                                                                    </div>
                                                                </>
                                                            ) : (
                                                                <div style={{ marginTop: 8 }}>
                                                                    <Text type="secondary">结果预览:</Text>
                                                                    <pre style={{ background: '#f0f0f0', padding: 6, borderRadius: 4, fontSize: 10, maxHeight: 100, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
                                                                        {tool.result_preview}
                                                                    </pre>
                                                                </div>
                                                            )}
                                                        </Card>
                                                    )}
                                                </div>
                                            ),
                                        });
                                    });

                                    return items;
                                })}
                            />

                            {currentTrace.langfuse_url && (
                                <div style={{ marginTop: 16, textAlign: 'center' }}>
                                    <Button type="link" href={currentTrace.langfuse_url} target="_blank">
                                        在 Langfuse 中查看 →
                                    </Button>
                                </div>
                            )}
                        </>
                    )}
                </div>
            </Sider>
        </Layout>
    );
};

export default AIChatPage;
