import React, { useEffect, useState, useRef, useCallback } from 'react';
import { Card, Select, Spin, Drawer, Descriptions, Tag, Empty, Row, Col, Statistic, Input, Button, Space, Slider, List, Divider } from 'antd';
import { TeamOutlined, ShopOutlined, AppstoreOutlined, ReloadOutlined, FullscreenOutlined, ZoomInOutlined, ZoomOutOutlined, LinkOutlined, NodeExpandOutlined } from '@ant-design/icons';
import CytoscapeComponent from 'react-cytoscapejs';
import cytoscape from 'cytoscape';
import { getGraphData, GraphData } from '../services/api';

const { Option } = Select;
const { Search } = Input;

// Cytoscape 样式
const cytoscapeStylesheet: cytoscape.Stylesheet[] = [
    {
        selector: 'node',
        style: {
            'background-color': '#1890ff',
            'label': 'data(label)',
            'font-size': '9px',
            'text-valign': 'bottom',
            'text-margin-y': 4,
            'width': 24,
            'height': 24,
            'text-max-width': '80px',
            'text-wrap': 'ellipsis',
        },
    },
    {
        selector: 'node[type = "Company"]',
        style: { 'background-color': '#52c41a', 'shape': 'round-rectangle', 'width': 32, 'height': 20 },
    },
    {
        selector: 'node[type = "Person"]',
        style: { 'background-color': '#1890ff', 'shape': 'ellipse' },
    },
    {
        selector: 'node[type = "Contact"]',
        style: { 'background-color': '#faad14', 'shape': 'diamond', 'width': 20, 'height': 20 },
    },
    {
        selector: 'node[type = "Product"]',
        style: { 'background-color': '#722ed1', 'shape': 'hexagon' },
    },
    {
        selector: 'node[type = "Industry"]',
        style: { 'background-color': '#13c2c2', 'shape': 'star', 'width': 28, 'height': 28 },
    },
    {
        selector: 'edge',
        style: {
            'width': 1,
            'line-color': '#d9d9d9',
            'target-arrow-color': '#d9d9d9',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'opacity': 0.6,
        },
    },
    {
        selector: 'node:selected',
        style: { 'background-color': '#f5222d', 'border-width': 2, 'border-color': '#f5222d' },
    },
    {
        selector: '.highlighted',
        style: { 'background-color': '#ff4d4f', 'border-width': 3, 'border-color': '#ff4d4f', 'z-index': 999 },
    },
    {
        selector: '.neighbor',
        style: { 'background-color': '#faad14', 'border-width': 2, 'border-color': '#fa8c16' },
    },
    {
        selector: '.neighbor-edge',
        style: { 'line-color': '#fa8c16', 'target-arrow-color': '#fa8c16', 'width': 2, 'opacity': 1 },
    },
];

interface ConnectedNode {
    id: string;
    type: string;
    relation: string;
    direction: 'in' | 'out';
}

const GraphExplorer: React.FC = () => {
    const [graphData, setGraphData] = useState<GraphData | null>(null);
    const [loading, setLoading] = useState(true);
    const [nodeLimit, setNodeLimit] = useState(100);
    const [selectedNode, setSelectedNode] = useState<Record<string, unknown> | null>(null);
    const [connectedNodes, setConnectedNodes] = useState<ConnectedNode[]>([]);
    const [drawerVisible, setDrawerVisible] = useState(false);
    const [filterType, setFilterType] = useState<string | null>(null);
    const [nodeSpacing, setNodeSpacing] = useState(50); // 节点间距
    const cyRef = useRef<cytoscape.Core | null>(null);

    const fetchData = useCallback(async () => {
        setLoading(true);
        try {
            const data = await getGraphData(nodeLimit);
            setGraphData(data);
        } catch (error) {
            console.error('Failed to fetch graph data:', error);
        } finally {
            setLoading(false);
        }
    }, [nodeLimit]);

    useEffect(() => {
        fetchData();
    }, [fetchData]);

    // 动态布局配置
    const getLayoutOptions = useCallback(() => ({
        name: 'cose',
        animate: false,
        nodeRepulsion: nodeSpacing * 200,
        idealEdgeLength: nodeSpacing,
        edgeElasticity: 100,
        nestingFactor: 5,
        gravity: 80,
        numIter: 500,
        fit: true,
        padding: 30,
    }), [nodeSpacing]);

    // 重新布局
    const handleRelayout = () => {
        if (cyRef.current) {
            cyRef.current.layout(getLayoutOptions()).run();
        }
    };

    // 点击节点 - 获取关联信息
    const handleNodeClick = (node: cytoscape.NodeSingular) => {
        const data = node.data();
        setSelectedNode(data);

        // 清除之前的高亮
        cyRef.current?.elements().removeClass('neighbor neighbor-edge');

        // 获取关联节点
        const connected: ConnectedNode[] = [];

        // 出边（该节点指向的）
        node.outgoers('edge').forEach((edge) => {
            const target = edge.target();
            edge.addClass('neighbor-edge');
            target.addClass('neighbor');
            connected.push({
                id: target.data('id'),
                type: target.data('type') || 'Unknown',
                relation: edge.data('label') || '关联',
                direction: 'out',
            });
        });

        // 入边（指向该节点的）
        node.incomers('edge').forEach((edge) => {
            const source = edge.source();
            edge.addClass('neighbor-edge');
            source.addClass('neighbor');
            connected.push({
                id: source.data('id'),
                type: source.data('type') || 'Unknown',
                relation: edge.data('label') || '关联',
                direction: 'in',
            });
        });

        setConnectedNodes(connected);
        setDrawerVisible(true);
    };

    // 搜索节点
    const handleSearch = (value: string) => {
        if (!cyRef.current || !value) {
            cyRef.current?.elements().removeClass('highlighted');
            return;
        }

        cyRef.current.elements().removeClass('highlighted');
        const matches = cyRef.current.nodes().filter((node) => {
            const id = node.data('id') || '';
            const label = node.data('label') || '';
            return id.toLowerCase().includes(value.toLowerCase()) ||
                label.toLowerCase().includes(value.toLowerCase());
        });

        matches.addClass('highlighted');
        if (matches.length > 0) {
            cyRef.current.animate({
                fit: { eles: matches, padding: 50 },
                duration: 500,
            });
        }
    };

    // 跳转到关联节点
    const focusNode = (nodeId: string) => {
        if (!cyRef.current) return;
        const node = cyRef.current.getElementById(nodeId);
        if (node.length > 0) {
            cyRef.current.animate({
                center: { eles: node },
                zoom: 2,
                duration: 500,
            });
            handleNodeClick(node as cytoscape.NodeSingular);
        }
    };

    // 过滤节点
    const filteredElements = React.useMemo(() => {
        if (!graphData) return [];

        let nodes = graphData.nodes;
        if (filterType) {
            nodes = nodes.filter((n) => n.data.type === filterType);
        }

        const nodeIds = new Set(nodes.map((n) => n.data.id));
        const edges = graphData.edges.filter(
            (e) => nodeIds.has(e.data.source) && nodeIds.has(e.data.target)
        );

        return [...nodes, ...edges];
    }, [graphData, filterType]);

    // 统计节点类型
    const nodeStats = React.useMemo(() => {
        if (!graphData) return {};
        const stats: Record<string, number> = {};
        graphData.nodes.forEach((n) => {
            const type = n.data.type || 'Unknown';
            stats[type] = (stats[type] || 0) + 1;
        });
        return stats;
    }, [graphData]);

    const typeColors: Record<string, string> = {
        Company: '#52c41a', Person: '#1890ff', Contact: '#faad14', Product: '#722ed1', Industry: '#13c2c2',
    };
    const typeLabels: Record<string, string> = {
        Company: '公司', Person: '销售', Contact: '联系人', Product: '产品', Industry: '行业',
    };

    if (loading) {
        return (
            <div style={{ textAlign: 'center', padding: 100 }}>
                <Spin size="large" />
                <p style={{ marginTop: 16, color: '#999' }}>加载图谱数据...</p>
            </div>
        );
    }

    if (!graphData || graphData.nodes.length === 0) {
        return <Empty description="暂无图谱数据" />;
    }

    return (
        <div style={{ padding: 16, height: 'calc(100vh - 64px)', display: 'flex', flexDirection: 'column' }}>
            {/* 顶部控制栏 */}
            <Card bodyStyle={{ padding: '8px 16px' }} style={{ marginBottom: 12, flexShrink: 0 }}>
                <Row gutter={16} align="middle">
                    <Col>
                        <Space size="small">
                            <span style={{ fontSize: 12, color: '#666' }}>节点:</span>
                            <Select value={nodeLimit} onChange={setNodeLimit} size="small" style={{ width: 70 }}>
                                <Option value={50}>50</Option>
                                <Option value={100}>100</Option>
                                <Option value={200}>200</Option>
                                <Option value={300}>300</Option>
                            </Select>
                        </Space>
                    </Col>
                    <Col>
                        <Space size="small">
                            <span style={{ fontSize: 12, color: '#666' }}>类型:</span>
                            <Select value={filterType} onChange={setFilterType} size="small" style={{ width: 80 }} allowClear placeholder="全部">
                                {Object.entries(typeLabels).map(([key, label]) => (
                                    <Option key={key} value={key}>{label}</Option>
                                ))}
                            </Select>
                        </Space>
                    </Col>
                    <Col>
                        <Search placeholder="搜索..." size="small" style={{ width: 120 }} onSearch={handleSearch} allowClear />
                    </Col>
                    <Col>
                        <Space size="small" align="center">
                            <NodeExpandOutlined style={{ color: '#666', fontSize: 12 }} />
                            <Slider
                                min={20}
                                max={100}
                                value={nodeSpacing}
                                onChange={setNodeSpacing}
                                onChangeComplete={handleRelayout}
                                style={{ width: 80, margin: 0 }}
                                tooltip={{ formatter: (v) => `间距: ${v}` }}
                            />
                        </Space>
                    </Col>
                    <Col>
                        <Space size="small">
                            <Button size="small" icon={<ZoomInOutlined />} onClick={() => cyRef.current?.zoom(cyRef.current.zoom() * 1.2)} />
                            <Button size="small" icon={<ZoomOutOutlined />} onClick={() => cyRef.current?.zoom(cyRef.current.zoom() / 1.2)} />
                            <Button size="small" icon={<FullscreenOutlined />} onClick={() => cyRef.current?.fit(undefined, 30)} />
                            <Button size="small" icon={<ReloadOutlined />} onClick={fetchData} />
                        </Space>
                    </Col>
                    <Col flex="auto" />
                    {Object.entries(nodeStats).map(([type, count]) => (
                        <Col key={type}>
                            <Tag color={typeColors[type] || '#999'} style={{ fontSize: 11 }}>
                                {typeLabels[type] || type}: {count}
                            </Tag>
                        </Col>
                    ))}
                </Row>
            </Card>

            {/* 图谱画布 */}
            <Card
                title={<span style={{ fontSize: 14 }}>🔗 知识图谱网络 <span style={{ color: '#999', fontSize: 12, marginLeft: 8 }}>(节点: {filteredElements.filter(e => 'type' in e.data).length})</span></span>}
                style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
                styles={{ body: { flex: 1, padding: 0, minHeight: 0 } }}
            >
                <CytoscapeComponent
                    elements={filteredElements}
                    stylesheet={cytoscapeStylesheet}
                    layout={getLayoutOptions()}
                    style={{ width: '100%', height: '100%' }}
                    cy={(cy) => {
                        cyRef.current = cy;
                        cy.on('tap', 'node', (evt) => handleNodeClick(evt.target));
                    }}
                />
            </Card>

            {/* 节点详情抽屉 */}
            <Drawer
                title={
                    <>
                        {selectedNode?.type === 'Company' && <ShopOutlined style={{ marginRight: 8, color: '#52c41a' }} />}
                        {selectedNode?.type === 'Person' && <TeamOutlined style={{ marginRight: 8, color: '#1890ff' }} />}
                        {selectedNode?.type === 'Product' && <AppstoreOutlined style={{ marginRight: 8, color: '#722ed1' }} />}
                        节点详情
                    </>
                }
                placement="right"
                width={350}
                open={drawerVisible}
                onClose={() => { setDrawerVisible(false); cyRef.current?.elements().removeClass('neighbor neighbor-edge'); }}
            >
                {selectedNode && (
                    <>
                        <Statistic title="节点名称" value={String(selectedNode.id)} valueStyle={{ fontSize: 16, fontWeight: 600 }} />
                        <Descriptions column={1} style={{ marginTop: 16 }} size="small">
                            <Descriptions.Item label="类型">
                                <Tag color={typeColors[String(selectedNode.type)] || '#999'}>
                                    {typeLabels[String(selectedNode.type)] || String(selectedNode.type)}
                                </Tag>
                            </Descriptions.Item>
                        </Descriptions>

                        <Divider style={{ margin: '16px 0' }}>
                            <LinkOutlined /> 关联节点 ({connectedNodes.length})
                        </Divider>

                        {connectedNodes.length > 0 ? (
                            <List
                                size="small"
                                dataSource={connectedNodes}
                                renderItem={(item) => (
                                    <List.Item
                                        style={{ padding: '8px 0', cursor: 'pointer' }}
                                        onClick={() => focusNode(item.id)}
                                    >
                                        <List.Item.Meta
                                            avatar={
                                                <Tag color={item.direction === 'out' ? 'blue' : 'green'} style={{ fontSize: 10 }}>
                                                    {item.direction === 'out' ? '→' : '←'}
                                                </Tag>
                                            }
                                            title={
                                                <span style={{ fontSize: 13 }}>
                                                    {item.id.length > 20 ? item.id.substring(0, 20) + '...' : item.id}
                                                </span>
                                            }
                                            description={
                                                <Space size={4}>
                                                    <Tag color={typeColors[item.type]} style={{ fontSize: 10 }}>
                                                        {typeLabels[item.type] || item.type}
                                                    </Tag>
                                                    <span style={{ fontSize: 11, color: '#999' }}>{item.relation}</span>
                                                </Space>
                                            }
                                        />
                                    </List.Item>
                                )}
                            />
                        ) : (
                            <Empty description="暂无关联节点" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                        )}
                    </>
                )}
            </Drawer>
        </div>
    );
};

export default GraphExplorer;
