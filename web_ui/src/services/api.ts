import axios from 'axios';

const api = axios.create({
    baseURL: '/api',
    timeout: 60000, // 60 秒超时，支持 LLM 调用
});

// 仪表盘统计数据
export interface DashboardStats {
    total_opportunities: number;
    total_amount: number;
    stages: { name: string; count: number }[];
    top_industries: { name: string; count: number }[];
    sales_ranking: { name: string; amount: number; count: number }[];
    product_distribution: { name: string; count: number }[];
}

export const getDashboardStats = async (): Promise<DashboardStats> => {
    const response = await api.get('/stats/dashboard');
    return response.data;
};

// 图谱数据
export interface GraphData {
    nodes: { data: { id: string; label: string; type: string } }[];
    edges: { data: { source: string; target: string; label: string } }[];
}

export const getGraphData = async (limit: number = 200): Promise<GraphData> => {
    const response = await api.get('/graph/visualize', { params: { limit } });
    return response.data;
};

// Agent 聊天
// GraphRAG 详情结构
export interface GraphRAGDetail {
    context: string;
    entities_found: Array<{ keyword: string; matched: string; type: string }>;
    subgraph_nodes: number;
    subgraph_edges: number;
}

export interface TraceIteration {
    round: number;
    llm_time_ms?: number;
    tools: Array<{
        name: string;
        args: Record<string, unknown>;
        result_preview: string;
        tool_time_ms: number;
        graphrag_detail?: GraphRAGDetail;
    }>;
}

export interface TraceData {
    trace_id: string;
    ttft_ms: number;
    total_time_ms: number;
    iterations: TraceIteration[];
    langfuse_url?: string | null;
    error?: string;
    // 新增：Query Rewrite 信息
    query_rewrite?: {
        intent: string;
        keywords: string[];
        rewritten_query: string;
        original_query: string;
    };
    // 新增：RAV Pipeline 状态
    rav_pipeline?: {
        triggered: boolean;
        analysis_generated: boolean;
        visualization_generated: boolean;
    };
}

export interface ChatResponse {
    answer: string;
    data?: Record<string, unknown>;
    tool_used?: string;
    iterations?: number;
    trace?: TraceData;
}

export const sendChatMessage = async (message: string): Promise<ChatResponse> => {
    const response = await api.post('/agent/chat', { message });
    return response.data;
};

export default api;
