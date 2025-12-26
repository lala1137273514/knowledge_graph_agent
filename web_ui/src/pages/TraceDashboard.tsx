import React, { useState, useEffect } from 'react';
import { Card, Table, Tag, Button, Drawer, Typography, Statistic, Row, Col, Timeline, Divider, Empty, Spin } from 'antd';
import {
    DashboardOutlined,
    ClockCircleOutlined,
    ThunderboltOutlined,
    ReloadOutlined,
    ToolOutlined,
    DownloadOutlined
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import api from '../services/api';

const { Text } = Typography;

interface TraceItem {
    trace_id: string;
    message: string;
    ttft_ms: number;
    total_time_ms: number;
    iterations: number;
    timestamp: string;
}

interface TraceDetail {
    trace_id: string;
    message: string;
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
        }>;
    }>;
    timestamp: string;
    langfuse_url?: string;
}

const TraceDashboard: React.FC = () => {
    const [traces, setTraces] = useState<TraceItem[]>([]);
    const [loading, setLoading] = useState(false);
    const [selectedTrace, setSelectedTrace] = useState<TraceDetail | null>(null);
    const [drawerOpen, setDrawerOpen] = useState(false);
    const [expandedTools, setExpandedTools] = useState<Set<string>>(new Set());

    const fetchTraces = async () => {
        setLoading(true);
        try {
            const response = await api.get('/traces');
            setTraces(response.data.traces);
        } catch (error) {
            console.error('Failed to fetch traces:', error);
        } finally {
            setLoading(false);
        }
    };

    const fetchTraceDetail = async (traceId: string) => {
        try {
            const response = await api.get(`/traces/${traceId}`);
            setSelectedTrace(response.data);
            setDrawerOpen(true);
        } catch (error) {
            console.error('Failed to fetch trace detail:', error);
        }
    };

    useEffect(() => {
        fetchTraces();
    }, []);

    const formatTime = (ms: number) => {
        if (ms < 1000) return `${ms.toFixed(0)}ms`;
        return `${(ms / 1000).toFixed(2)}s`;
    };

    const formatTimestamp = (ts: string) => {
        const date = new Date(ts);
        return date.toLocaleString('zh-CN');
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

    const handleExport = () => {
        if (!selectedTrace) return;
        const json = JSON.stringify(selectedTrace, null, 2);
        const blob = new Blob([json], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `trace_${selectedTrace.trace_id}.json`;
        a.click();
        URL.revokeObjectURL(url);
    };

    const toolNameMap: Record<string, { name: string; color: string }> = {
        'classify_intent': { name: '意图识别', color: 'blue' },
        'analyze_sales_performance': { name: '销售分析', color: 'green' },
        'get_company_profile': { name: '公司画像', color: 'purple' },
        'graph_rag_retrieve': { name: 'GraphRAG', color: 'magenta' },
        'search_entity': { name: '实体搜索', color: 'orange' },
        'compare_sales': { name: '销售对比', color: 'cyan' },
        'smart_recommend': { name: '智能推荐', color: 'gold' },
        'aggregate_query': { name: '数据聚合', color: 'lime' },
    };

    const columns: ColumnsType<TraceItem> = [
        {
            title: 'Trace ID',
            dataIndex: 'trace_id',
            key: 'trace_id',
            width: 120,
            render: (id: string) => <Tag color="blue">{id}</Tag>,
        },
        {
            title: '用户消息',
            dataIndex: 'message',
            key: 'message',
            ellipsis: true,
        },
        {
            title: '首字时间',
            dataIndex: 'ttft_ms',
            key: 'ttft_ms',
            width: 100,
            render: (ms: number) => (
                <span style={{ color: (ms || 0) < 3000 ? '#52c41a' : '#faad14' }}>
                    {ms ? formatTime(ms) : '-'}
                </span>
            ),
        },
        {
            title: '总耗时',
            dataIndex: 'total_time_ms',
            key: 'total_time_ms',
            width: 100,
            render: (ms: number) => ms ? formatTime(ms) : '-',
        },
        {
            title: '轮次',
            dataIndex: 'iterations',
            key: 'iterations',
            width: 80,
            render: (count: number) => <Tag>{count} 轮</Tag>,
        },
        {
            title: '时间',
            dataIndex: 'timestamp',
            key: 'timestamp',
            width: 160,
            render: (ts: string) => formatTimestamp(ts),
        },
        {
            title: '操作',
            key: 'action',
            width: 100,
            render: (_, record) => (
                <Button
                    type="link"
                    size="small"
                    onClick={() => fetchTraceDetail(record.trace_id)}
                >
                    查看详情
                </Button>
            ),
        },
    ];

    return (
        <div style={{ padding: 24 }}>
            <Card
                title={
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <DashboardOutlined />
                        <span>Agent Trace 看板</span>
                    </div>
                }
                extra={
                    <Button
                        icon={<ReloadOutlined />}
                        onClick={fetchTraces}
                        loading={loading}
                    >
                        刷新
                    </Button>
                }
            >
                <Spin spinning={loading}>
                    {traces.length === 0 ? (
                        <Empty
                            description="暂无 Trace 记录，发送 AI 对话后将自动记录"
                            style={{ padding: 40 }}
                        />
                    ) : (
                        <Table
                            columns={columns}
                            dataSource={traces}
                            rowKey="trace_id"
                            pagination={{ pageSize: 10 }}
                            size="middle"
                        />
                    )}
                </Spin>
            </Card>

            {/* Trace 详情 Drawer */}
            <Drawer
                title={
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <DashboardOutlined />
                        <span>Trace 详情</span>
                        {selectedTrace && (
                            <Tag color="blue">ID: {selectedTrace.trace_id}</Tag>
                        )}
                    </div>
                }
                placement="right"
                width={480}
                open={drawerOpen}
                onClose={() => setDrawerOpen(false)}
                extra={
                    <Button
                        icon={<DownloadOutlined />}
                        onClick={handleExport}
                        size="small"
                    >
                        导出
                    </Button>
                }
            >
                {selectedTrace && (
                    <>
                        {/* 用户消息 */}
                        <Card size="small" style={{ marginBottom: 16 }}>
                            <Text type="secondary">用户消息:</Text>
                            <div style={{ marginTop: 8 }}>
                                <Text strong>{selectedTrace.message}</Text>
                            </div>
                        </Card>

                        {/* 性能指标 */}
                        <Card size="small" style={{ marginBottom: 16 }}>
                            <Row gutter={16}>
                                <Col span={8}>
                                    <Statistic
                                        title={<Text type="secondary" style={{ fontSize: 12 }}>首字时间</Text>}
                                        value={selectedTrace.ttft_ms}
                                        suffix="ms"
                                        valueStyle={{
                                            fontSize: 18,
                                            color: selectedTrace.ttft_ms < 3000 ? '#52c41a' : '#faad14'
                                        }}
                                        prefix={<ThunderboltOutlined />}
                                    />
                                </Col>
                                <Col span={8}>
                                    <Statistic
                                        title={<Text type="secondary" style={{ fontSize: 12 }}>总耗时</Text>}
                                        value={(selectedTrace.total_time_ms / 1000).toFixed(2)}
                                        suffix="s"
                                        valueStyle={{ fontSize: 18 }}
                                        prefix={<ClockCircleOutlined />}
                                    />
                                </Col>
                                <Col span={8}>
                                    <Statistic
                                        title={<Text type="secondary" style={{ fontSize: 12 }}>轮次</Text>}
                                        value={Array.isArray(selectedTrace.iterations) ? selectedTrace.iterations.length : 0}
                                        suffix="轮"
                                        valueStyle={{ fontSize: 18 }}
                                    />
                                </Col>
                            </Row>
                        </Card>

                        {/* 时间线 */}
                        <Divider orientation="left" style={{ fontSize: 13 }}>执行时间线</Divider>
                        <Timeline
                            items={(Array.isArray(selectedTrace.iterations) ? selectedTrace.iterations : []).flatMap((iter, iterIdx) => {
                                const items = [];

                                items.push({
                                    color: 'blue',
                                    dot: <ClockCircleOutlined />,
                                    children: (
                                        <div>
                                            <Text strong>轮次 {iter.round} - LLM 调用</Text>
                                            {iter.llm_time_ms && (
                                                <Tag color="blue" style={{ marginLeft: 8 }}>
                                                    {formatTime(iter.llm_time_ms)}
                                                </Tag>
                                            )}
                                        </div>
                                    ),
                                });

                                iter.tools.forEach((tool, toolIdx) => {
                                    const key = `${iterIdx}-${toolIdx}`;
                                    const toolInfo = toolNameMap[tool.name] || { name: tool.name, color: 'default' };
                                    const isExpanded = expandedTools.has(key);

                                    items.push({
                                        color: 'green',
                                        dot: <ToolOutlined />,
                                        children: (
                                            <div>
                                                <div
                                                    style={{ cursor: 'pointer' }}
                                                    onClick={() => toggleTool(key)}
                                                >
                                                    <Tag color={toolInfo.color}>{toolInfo.name}</Tag>
                                                    <Tag color="default">{formatTime(tool.tool_time_ms)}</Tag>
                                                    <Text type="secondary" style={{ fontSize: 11 }}>
                                                        {isExpanded ? '▼' : '▶'}
                                                    </Text>
                                                </div>

                                                {isExpanded && (
                                                    <Card
                                                        size="small"
                                                        style={{
                                                            marginTop: 8,
                                                            background: '#fafafa',
                                                            fontSize: 12
                                                        }}
                                                    >
                                                        <div>
                                                            <Text type="secondary">参数:</Text>
                                                            <pre style={{
                                                                background: '#f0f0f0',
                                                                padding: 8,
                                                                borderRadius: 4,
                                                                fontSize: 11,
                                                                overflow: 'auto',
                                                                maxHeight: 100
                                                            }}>
                                                                {JSON.stringify(tool.args, null, 2)}
                                                            </pre>
                                                        </div>
                                                        <div style={{ marginTop: 8 }}>
                                                            <Text type="secondary">结果预览:</Text>
                                                            <pre style={{
                                                                background: '#f0f0f0',
                                                                padding: 8,
                                                                borderRadius: 4,
                                                                fontSize: 11,
                                                                overflow: 'auto',
                                                                maxHeight: 150,
                                                                whiteSpace: 'pre-wrap',
                                                                wordBreak: 'break-word'
                                                            }}>
                                                                {tool.result_preview}
                                                            </pre>
                                                        </div>
                                                    </Card>
                                                )}
                                            </div>
                                        ),
                                    });
                                });

                                return items;
                            })}
                        />

                        {selectedTrace.langfuse_url && (
                            <div style={{ marginTop: 16, textAlign: 'center' }}>
                                <Button
                                    type="link"
                                    href={selectedTrace.langfuse_url}
                                    target="_blank"
                                >
                                    在 Langfuse 中查看 →
                                </Button>
                            </div>
                        )}
                    </>
                )}
            </Drawer>
        </div>
    );
};

export default TraceDashboard;
