import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Table, Tag, Spin } from 'antd';
import ReactECharts from 'echarts-for-react';
import { KPIRow } from '../components/KPICard';
import { getDashboardStats, DashboardStats } from '../services/api';

const Dashboard: React.FC = () => {
    const [stats, setStats] = useState<DashboardStats | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const data = await getDashboardStats();
                setStats(data);
            } catch (error) {
                console.error('Failed to fetch dashboard stats:', error);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    if (loading) {
        return (
            <div style={{ textAlign: 'center', padding: 100 }}>
                <Spin size="large" tip="加载中..." />
            </div>
        );
    }

    if (!stats) {
        return <div>数据加载失败</div>;
    }

    // 阶段漏斗图配置
    const stageOption = {
        tooltip: { trigger: 'item' },
        series: [
            {
                type: 'funnel',
                left: '10%',
                top: 20,
                bottom: 20,
                width: '80%',
                min: 0,
                max: stats.stages[0]?.count || 100,
                label: { show: true, position: 'inside' },
                data: stats.stages.map((s) => ({ name: s.name, value: s.count })),
            },
        ],
    };

    // 行业饼图配置
    const industryOption = {
        tooltip: { trigger: 'item' },
        legend: { orient: 'vertical', left: 'left', top: 'center' },
        series: [
            {
                type: 'pie',
                radius: ['40%', '70%'],
                avoidLabelOverlap: false,
                itemStyle: { borderRadius: 10 },
                label: { show: false },
                emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold' } },
                data: stats.top_industries.map((i) => ({ name: i.name, value: i.count })),
            },
        ],
    };

    // 销售柱状图配置
    const salesOption = {
        tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
        xAxis: {
            type: 'value',
            axisLabel: {
                formatter: (value: number) =>
                    value >= 10000 ? (value / 10000).toFixed(0) + '万' : value.toString(),
            },
        },
        yAxis: {
            type: 'category',
            data: stats.sales_ranking.slice(0, 10).map((s) => s.name.replace(/\(.*\)/, '')).reverse(),
            axisLabel: { width: 100, overflow: 'truncate' },
        },
        series: [
            {
                type: 'bar',
                data: stats.sales_ranking.slice(0, 10).map((s) => s.amount).reverse(),
                itemStyle: {
                    borderRadius: [0, 4, 4, 0],
                    color: {
                        type: 'linear',
                        x: 0, y: 0, x2: 1, y2: 0,
                        colorStops: [
                            { offset: 0, color: '#1890ff' },
                            { offset: 1, color: '#36cfc9' },
                        ],
                    },
                },
            },
        ],
        grid: { left: 120, right: 20, top: 10, bottom: 20 },
    };

    // 产品分布表格
    const productColumns = [
        { title: '产品名称', dataIndex: 'name', key: 'name' },
        {
            title: '商机数',
            dataIndex: 'count',
            key: 'count',
            render: (count: number) => <Tag color="blue">{count}</Tag>,
        },
    ];

    return (
        <div style={{ padding: 24 }}>
            {/* KPI 卡片行 */}
            <KPIRow
                totalOpportunities={stats.total_opportunities}
                totalAmount={stats.total_amount}
                topSalesCount={stats.sales_ranking.length}
                productCount={stats.product_distribution.length}
            />

            <Row gutter={16} style={{ marginBottom: 24 }}>
                {/* 阶段漏斗图 */}
                <Col span={12}>
                    <Card title="📊 商机阶段分布" style={{ height: 350 }}>
                        <ReactECharts option={stageOption} style={{ height: 280 }} />
                    </Card>
                </Col>

                {/* 行业饼图 */}
                <Col span={12}>
                    <Card title="🏭 行业 Top5" style={{ height: 350 }}>
                        <ReactECharts option={industryOption} style={{ height: 280 }} />
                    </Card>
                </Col>
            </Row>

            <Row gutter={16}>
                {/* 销售排名 */}
                <Col span={12}>
                    <Card title="🏆 销售业绩 Top10" style={{ height: 400 }}>
                        <ReactECharts option={salesOption} style={{ height: 340 }} />
                    </Card>
                </Col>

                {/* 产品分布 */}
                <Col span={12}>
                    <Card title="📦 热门产品" style={{ height: 400 }}>
                        <Table
                            dataSource={stats.product_distribution.slice(0, 8)}
                            columns={productColumns}
                            rowKey="name"
                            pagination={false}
                            size="small"
                        />
                    </Card>
                </Col>
            </Row>
        </div>
    );
};

export default Dashboard;
