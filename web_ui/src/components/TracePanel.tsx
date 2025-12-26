import React, { useState } from 'react';
import { Drawer, Timeline, Card, Button, Typography, Tag, Statistic, Row, Col, Divider } from 'antd';
import {
    ClockCircleOutlined,
    ToolOutlined,
    ThunderboltOutlined,
    DownloadOutlined,
    DashboardOutlined,
    NodeIndexOutlined
} from '@ant-design/icons';

import { TraceData, TraceIteration } from '../services/api';

const { Text } = Typography;

interface TracePanelProps {
    open: boolean;
    onClose: () => void;
    trace: TraceData | null;
}

const TracePanel: React.FC<TracePanelProps> = ({ open, onClose, trace }) => {
    const [expandedTools, setExpandedTools] = useState<Set<string>>(new Set());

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
        if (!trace) return;
        const json = JSON.stringify(trace, null, 2);
        const blob = new Blob([json], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `trace_${trace.trace_id}.json`;
        a.click();
        URL.revokeObjectURL(url);
    };

    const formatTime = (ms: number) => {
        if (ms < 1000) return `${ms.toFixed(0)}ms`;
        return `${(ms / 1000).toFixed(2)}s`;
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

    return (
        <Drawer
            title={
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <DashboardOutlined />
                    <span>Trace 详情</span>
                    {trace && (
                        <Tag color="blue" style={{ marginLeft: 8 }}>
                            ID: {trace.trace_id}
                        </Tag>
                    )}
                </div>
            }
            placement="right"
            width={420}
            open={open}
            onClose={onClose}
            extra={
                <Button
                    icon={<DownloadOutlined />}
                    onClick={handleExport}
                    disabled={!trace}
                    size="small"
                >
                    导出 JSON
                </Button>
            }
        >
            {!trace ? (
                <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
                    <NodeIndexOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                    <p>暂无 Trace 数据</p>
                    <p style={{ fontSize: 12 }}>发送一条消息后即可查看 Trace</p>
                </div>
            ) : (
                <>
                    {/* 性能指标卡片 */}
                    <Card size="small" style={{ marginBottom: 16 }}>
                        <Row gutter={16}>
                            <Col span={8}>
                                <Statistic
                                    title={<Text type="secondary" style={{ fontSize: 12 }}>首字时间</Text>}
                                    value={trace.ttft_ms}
                                    suffix="ms"
                                    valueStyle={{ fontSize: 18, color: trace.ttft_ms < 3000 ? '#52c41a' : '#faad14' }}
                                    prefix={<ThunderboltOutlined />}
                                />
                            </Col>
                            <Col span={8}>
                                <Statistic
                                    title={<Text type="secondary" style={{ fontSize: 12 }}>总耗时</Text>}
                                    value={(trace.total_time_ms / 1000).toFixed(2)}
                                    suffix="s"
                                    valueStyle={{ fontSize: 18 }}
                                    prefix={<ClockCircleOutlined />}
                                />
                            </Col>
                            <Col span={8}>
                                <Statistic
                                    title={<Text type="secondary" style={{ fontSize: 12 }}>调用轮次</Text>}
                                    value={trace.iterations.length}
                                    suffix="轮"
                                    valueStyle={{ fontSize: 18 }}
                                />
                            </Col>
                        </Row>
                    </Card>

                    {/* Query Rewrite 信息 */}
                    {trace.query_rewrite && (
                        <Card size="small" style={{ marginBottom: 16 }} title={<><span>🔄 Query Rewrite</span><Tag color="purple" style={{ marginLeft: 8 }}>{trace.query_rewrite.intent}</Tag></>}>
                            <div style={{ marginBottom: 8 }}>
                                <Text type="secondary">原始问题: </Text>
                                <Text>{trace.query_rewrite.original_query}</Text>
                            </div>
                            <div style={{ marginBottom: 8 }}>
                                <Text type="secondary">改写查询: </Text>
                                <Text strong>{trace.query_rewrite.rewritten_query}</Text>
                            </div>
                            <div>
                                <Text type="secondary">关键词: </Text>
                                {trace.query_rewrite.keywords.slice(0, 6).map((kw, idx) => (
                                    <Tag key={idx} color="blue" style={{ marginBottom: 4 }}>{kw}</Tag>
                                ))}
                                {trace.query_rewrite.keywords.length > 6 && <Tag>+{trace.query_rewrite.keywords.length - 6}</Tag>}
                            </div>
                        </Card>
                    )}

                    {/* RAV Pipeline 状态 */}
                    {trace.rav_pipeline && (
                        <Card size="small" style={{ marginBottom: 16 }} title="🚀 RAV Pipeline">
                            <Row gutter={8}>
                                <Col span={8}>
                                    <Tag color={trace.rav_pipeline.triggered ? "green" : "default"}>
                                        {trace.rav_pipeline.triggered ? "✓ 已触发" : "未触发"}
                                    </Tag>
                                </Col>
                                <Col span={8}>
                                    <Tag color={trace.rav_pipeline.analysis_generated ? "green" : "default"}>
                                        {trace.rav_pipeline.analysis_generated ? "📊 分析" : "无分析"}
                                    </Tag>
                                </Col>
                                <Col span={8}>
                                    <Tag color={trace.rav_pipeline.visualization_generated ? "green" : "default"}>
                                        {trace.rav_pipeline.visualization_generated ? "📈 图表" : "无图表"}
                                    </Tag>
                                </Col>
                            </Row>
                        </Card>
                    )}

                    {/* 错误信息 */}
                    {trace.error && (
                        <Card size="small" style={{ marginBottom: 16, borderColor: '#ff4d4f' }}>
                            <Text type="danger">⚠️ 错误: {trace.error}</Text>
                        </Card>
                    )}

                    {/* 时间线 */}
                    <Divider orientation="left" style={{ fontSize: 13 }}>执行时间线</Divider>
                    <Timeline
                        items={trace.iterations.flatMap((iter, iterIdx) => {
                            const items = [];

                            // LLM 调用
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

                            // 工具调用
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

                                                    {/* GraphRAG 详情显示 */}
                                                    {tool.graphrag_detail ? (
                                                        <>
                                                            <div style={{ marginTop: 8 }}>
                                                                <Text type="secondary">📊 检索统计:</Text>
                                                                <div style={{ marginLeft: 12, marginTop: 4 }}>
                                                                    <Tag color="blue">节点: {tool.graphrag_detail.subgraph_nodes}</Tag>
                                                                    <Tag color="green">关系: {tool.graphrag_detail.subgraph_edges}</Tag>
                                                                </div>
                                                            </div>
                                                            {tool.graphrag_detail.entities_found && tool.graphrag_detail.entities_found.length > 0 && (
                                                                <div style={{ marginTop: 8 }}>
                                                                    <Text type="secondary">🎯 匹配实体:</Text>
                                                                    <div style={{ marginLeft: 12, marginTop: 4 }}>
                                                                        {tool.graphrag_detail.entities_found.map((e, i) => (
                                                                            <Tag key={i} color="purple">
                                                                                {e.keyword} → {e.matched} ({e.type})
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
                                                                    padding: 8,
                                                                    borderRadius: 4,
                                                                    fontSize: 11,
                                                                    overflow: 'auto',
                                                                    maxHeight: 300,
                                                                    whiteSpace: 'pre-wrap',
                                                                    wordBreak: 'break-word'
                                                                }}>
                                                                    {tool.graphrag_detail.context}
                                                                </pre>
                                                            </div>
                                                        </>
                                                    ) : (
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

                    {/* Langfuse 链接 */}
                    {trace.langfuse_url && (
                        <div style={{ marginTop: 16, textAlign: 'center' }}>
                            <Button
                                type="link"
                                href={trace.langfuse_url}
                                target="_blank"
                            >
                                在 Langfuse 中查看完整 Trace →
                            </Button>
                        </div>
                    )}
                </>
            )}
        </Drawer>
    );
};

export default TracePanel;
