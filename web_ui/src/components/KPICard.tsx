import React from 'react';
import { Card, Statistic, Row, Col } from 'antd';
import {
    FundOutlined,
    TeamOutlined,
    ShoppingOutlined,
    RiseOutlined,
} from '@ant-design/icons';

interface KPICardProps {
    title: string;
    value: number | string;
    prefix?: React.ReactNode;
    suffix?: string;
    color?: string;
}

const iconMap: Record<string, React.ReactNode> = {
    opportunities: <FundOutlined />,
    amount: <RiseOutlined />,
    customers: <TeamOutlined />,
    products: <ShoppingOutlined />,
};

const KPICard: React.FC<KPICardProps> = ({
    title,
    value,
    prefix,
    suffix,
    color = '#1890ff',
}) => {
    return (
        <Card
            style={{
                background: `linear-gradient(135deg, ${color} 0%, ${color}dd 100%)`,
                borderRadius: 12,
                border: 'none',
                boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
            }}
            bodyStyle={{ padding: '20px' }}
        >
            <Statistic
                title={<span style={{ color: 'rgba(255,255,255,0.85)' }}>{title}</span>}
                value={value}
                prefix={prefix}
                suffix={suffix}
                valueStyle={{
                    color: '#fff',
                    fontSize: 28,
                    fontWeight: 600,
                }}
            />
        </Card>
    );
};

interface KPIRowProps {
    totalOpportunities: number;
    totalAmount: number;
    topSalesCount?: number;
    productCount?: number;
}

export const KPIRow: React.FC<KPIRowProps> = ({
    totalOpportunities,
    totalAmount,
    topSalesCount = 0,
    productCount = 0,
}) => {
    const formatAmount = (amount: number) => {
        if (amount >= 10000) {
            return (amount / 10000).toFixed(1) + '万';
        }
        return amount.toLocaleString();
    };

    return (
        <Row gutter={16} style={{ marginBottom: 24 }}>
            <Col span={6}>
                <KPICard
                    title="商机总数"
                    value={totalOpportunities}
                    prefix={iconMap.opportunities}
                    color="#1890ff"
                />
            </Col>
            <Col span={6}>
                <KPICard
                    title="商机总金额"
                    value={formatAmount(totalAmount)}
                    prefix="¥"
                    color="#52c41a"
                />
            </Col>
            <Col span={6}>
                <KPICard
                    title="活跃销售"
                    value={topSalesCount}
                    prefix={iconMap.customers}
                    suffix="人"
                    color="#722ed1"
                />
            </Col>
            <Col span={6}>
                <KPICard
                    title="产品线"
                    value={productCount}
                    prefix={iconMap.products}
                    suffix="个"
                    color="#fa8c16"
                />
            </Col>
        </Row>
    );
};

export default KPICard;
