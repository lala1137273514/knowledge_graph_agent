"""
FastAPI 后端服务 - Neo4j 版本
提供仪表盘统计、图谱可视化和 Agent 聊天 API

使用 Neo4j 图数据库替代 NetworkX 内存图谱
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import os
from typing import Optional, List, Dict, Any

# 导入 Neo4j 版图工具（替代 NetworkX）
from neo4j_graph_tools import (
    search_company,
    get_company_profile,
    find_common_contacts,
    recommend_similar_companies,
    analyze_sales_performance,
    trace_contact_path,
    get_graph_visualization,
    get_dashboard_stats as get_neo4j_dashboard_stats,
    Neo4jConnection,
    graph_rag_retrieve  # GraphRAG 检索工具
)

app = FastAPI(
    title="商机知识图谱 API (Neo4j)",
    version="2.0.0",
    description="使用 Neo4j 图数据库的知识图谱服务"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据库路径（SQLite 仅用于历史数据查询）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "..", "db", "opportunities.db")


def get_db():
    """获取 SQLite 数据库连接"""
    if os.path.exists(DB_FILE):
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        return conn
    return None


# ==================== API 模型 ====================
class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    answer: str
    data: Optional[Dict[str, Any]] = None
    tool_used: Optional[str] = None
    iterations: Optional[int] = None
    trace: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: Dict[str, str]


# ==================== Trace 存储 ====================
# 内存存储历史 trace（最多保存 100 条）
import datetime
from collections import deque

trace_history = deque(maxlen=100)

def save_trace(trace_data: Dict[str, Any], message: str):
    """保存 trace 到历史记录"""
    if trace_data:
        trace_record = {
            **trace_data,
            "message": message,
            "timestamp": datetime.datetime.now().isoformat()
        }
        trace_history.appendleft(trace_record)


# ==================== 仪表盘 API ====================
@app.get("/api/stats/dashboard")
def get_dashboard_stats():
    """获取仪表盘统计数据 (从 Neo4j 获取)"""
    try:
        neo4j_stats = get_neo4j_dashboard_stats()
        
        # 尝试从 SQLite 获取更详细的阶段和行业数据
        conn = get_db()
        if conn:
            cursor = conn.cursor()
            
            # 阶段分布
            cursor.execute("""
                SELECT stage, COUNT(*) as count 
                FROM opportunities 
                WHERE stage IS NOT NULL AND stage != ''
                GROUP BY stage 
                ORDER BY count DESC
            """)
            stages = [{"name": row[0], "count": row[1]} for row in cursor.fetchall()]
            
            # 行业 Top5
            cursor.execute("""
                SELECT industry, COUNT(*) as count 
                FROM opportunities 
                WHERE industry IS NOT NULL AND industry != ''
                GROUP BY industry 
                ORDER BY count DESC 
                LIMIT 5
            """)
            top_industries = [{"name": row[0], "count": row[1]} for row in cursor.fetchall()]
            
            # 销售 Top10
            cursor.execute("""
                SELECT owner, SUM(amount) as total_amount, COUNT(*) as count
                FROM opportunities 
                WHERE owner IS NOT NULL AND owner != ''
                GROUP BY owner 
                ORDER BY total_amount DESC 
                LIMIT 10
            """)
            sales_ranking = [{"name": row[0], "amount": row[1], "count": row[2]} for row in cursor.fetchall()]
            
            # 产品分布
            cursor.execute("SELECT products FROM opportunities WHERE products IS NOT NULL AND products != ''")
            product_count = {}
            for row in cursor.fetchall():
                products = row[0].split('|')
                for p in products:
                    p = p.strip()
                    if p:
                        product_count[p] = product_count.get(p, 0) + 1
            product_distribution = [{"name": k, "count": v} for k, v in sorted(product_count.items(), key=lambda x: -x[1])[:10]]
            
            # 总金额
            cursor.execute("SELECT SUM(amount) FROM opportunities")
            total_amount = cursor.fetchone()[0] or 0
            
            conn.close()
            
            return {
                "total_opportunities": neo4j_stats.get("total_companies", 0),
                "total_amount": total_amount,
                "total_sales": neo4j_stats.get("total_sales", 0),
                "total_products": neo4j_stats.get("total_products", 0),
                "total_industries": neo4j_stats.get("total_industries", 0),
                "stages": stages,
                "top_industries": top_industries,
                "sales_ranking": sales_ranking,
                "product_distribution": product_distribution
            }
        
        # 仅使用 Neo4j 数据
        return neo4j_stats
        
    except Exception as e:
        return {"error": str(e), "message": "获取统计数据失败"}


# ==================== 图谱 API ====================
@app.get("/api/graph/visualize")
def get_graph_data(limit: int = 200):
    """获取图谱可视化数据（Cytoscape 格式，从 Neo4j 获取）"""
    try:
        return get_graph_visualization(node_limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取图谱数据失败: {str(e)}")


# ==================== Agent API ====================
# 导入 LLM 服务
try:
    import sys
    sys.path.insert(0, os.path.join(BASE_DIR, ".."))
    from llm_service import agent_chat as llm_agent_chat
    LLM_AVAILABLE = True
    print("✓ LLM 服务已加载")
except ImportError:
    LLM_AVAILABLE = False
    print("⚠ LLM 服务未加载，使用规则路由模式")


def tool_executor(tool_name: str, args: Dict[str, Any]) -> Any:
    """增强版工具执行器 - 使用 Neo4j 图查询"""
    
    # 1. 意图识别（由 LLM 自行处理）
    if tool_name == "classify_intent":
        return {
            "intent": args.get("intent"),
            "entities": args.get("entities", []),
            "reasoning": args.get("reasoning", ""),
            "status": "意图已识别，继续执行相应工具"
        }
    
    # 2. 销售业绩分析（使用 Neo4j）
    elif tool_name == "analyze_sales_performance":
        sales_name = args.get("sales_name", "")
        result = analyze_sales_performance(sales_name)
        if isinstance(result, str):
            return {"answer": result}
        return result
    
    # 3. 销售对比分析
    elif tool_name == "compare_sales":
        sales_names = args.get("sales_names", [])
        if len(sales_names) < 2:
            return {"error": "至少需要 2 个销售人员进行对比"}
        
        results = []
        for name in sales_names:
            perf = analyze_sales_performance(name)
            if isinstance(perf, dict) and "error" not in perf:
                results.append({
                    "销售人员": perf.get("name", name),
                    "总金额": perf.get("total_amount", 0),
                    "客户数": perf.get("total_companies", 0)
                })
        
        results.sort(key=lambda x: x.get("总金额", 0), reverse=True)
        for i, r in enumerate(results):
            r["排名"] = i + 1
        
        return {"对比结果": results}
    
    # 2. 销售业绩分析 (Neo4j)
    elif tool_name == "analyze_sales_performance":
        sales_name = args.get("sales_name", "")
        return analyze_sales_performance(sales_name)

    # 4. 公司画像（使用 Neo4j）
    elif tool_name == "get_company_profile":
        company_name = args.get("company_name", "")
        return get_company_profile(company_name)
    
    # 5. 关系链分析
    elif tool_name == "analyze_relationship_chain":
        entity_a = args.get("entity_a", "")
        entity_b = args.get("entity_b", "")
        return find_common_contacts(entity_a, entity_b)
    
    # 6. 智能推荐
    elif tool_name == "smart_recommend":
        company_name = args.get("company_name", "")
        limit = args.get("limit", 5)
        return recommend_similar_companies(company_name, limit)
    
    # 7. 联系人追踪
    elif tool_name == "trace_contact":
        phone = args.get("phone", "")
        return trace_contact_path(phone)
    
    # 8. 实体搜索
    elif tool_name == "search_entity":
        keyword = args.get("keyword", "")
        results = search_company(keyword)
        return {"搜索词": keyword, "结果数": len(results), "结果": results}
    
    # 9. GraphRAG 检索
    elif tool_name == "graph_rag_retrieve":
        query = args.get("query", "")
        entities = args.get("entities", None)
        max_hops = args.get("max_hops", 2)
        print(f"[ToolExecutor] GraphRAG 参数: query='{query}', entities={entities}, max_hops={max_hops}")  # 调试日志
        return graph_rag_retrieve(query, entities, max_hops)
    
    else:
        return {"error": f"未知工具: {tool_name}"}


@app.post("/api/agent/chat", response_model=ChatResponse)
async def agent_chat_endpoint(request: ChatRequest):
    """Agent 聊天接口（支持真实 LLM 和规则路由降级）"""
    message = request.message.strip()
    
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    
    # 优先使用真实 LLM
    if LLM_AVAILABLE:
        try:
            result = await llm_agent_chat(message, tool_executor)
            # 保存 trace 到历史
            if result.get("trace"):
                save_trace(result["trace"], message)
            return ChatResponse(**result)
        except Exception as e:
            print(f"LLM 调用失败，降级到规则路由: {e}")
    
    # 降级：规则路由（使用 Neo4j 工具）
    tool_used = None
    result = None
    
    try:
        if "推荐" in message or "相似" in message:
            # 尝试从消息中提取公司名
            companies = search_company(message)
            if companies:
                result = recommend_similar_companies(companies[0])
                tool_used = "recommend_similar_companies"
            else:
                result = "请指定公司名称，例如：'推荐与XX公司相似的客户'"
                
        elif "关联" in message or "共同" in message:
            result = "请指定两个公司名称，例如：'查找A公司和B公司的关联'"
            tool_used = "find_common_contacts"
                
        elif "画像" in message or "详情" in message:
            companies = search_company(message)
            if companies:
                result = get_company_profile(companies[0])
                tool_used = "get_company_profile"
            else:
                result = "请指定公司名称，例如：'查看XX公司的画像'"
                
        elif "业绩" in message or "销售" in message:
            # 从消息中提取人名（简单实现）
            for word in message.replace("的", " ").replace("业绩", " ").split():
                if len(word) >= 2 and len(word) <= 4:
                    perf = analyze_sales_performance(word)
                    if isinstance(perf, dict) and "error" not in perf:
                        result = perf
                        tool_used = "analyze_sales_performance"
                        break
            
            if not result:
                result = get_neo4j_dashboard_stats()
                tool_used = "get_dashboard_stats"
                
        elif "概览" in message or "统计" in message or "数据" in message:
            result = get_dashboard_stats()
            tool_used = "get_dashboard_stats"
            
        else:
            result = search_company(message)
            tool_used = "search_company"
            if not result:
                result = f"未找到与 '{message}' 相关的公司"
                
    except Exception as e:
        result = f"查询出错: {str(e)}"
    
    # 格式化响应
    if isinstance(result, dict):
        answer = format_dict_result(result)
        data = result
    elif isinstance(result, list):
        answer = f"找到 {len(result)} 条结果: {result[:5]}"
        data = {"items": result}
    else:
        answer = str(result)
        data = None
    
    return ChatResponse(answer=answer, data=data, tool_used=tool_used)


def format_dict_result(result: dict) -> str:
    """格式化字典结果为可读文本"""
    lines = []
    for key, value in result.items():
        if isinstance(value, list):
            if value:
                lines.append(f"**{key}**: {', '.join(str(v) for v in value[:5])}")
        else:
            lines.append(f"**{key}**: {value}")
    return "\n".join(lines)


# ==================== Trace API ====================
@app.get("/api/traces")
def get_trace_list(limit: int = 50):
    """获取历史 trace 列表"""
    traces = list(trace_history)[:limit]
    return {
        "traces": [
            {
                "trace_id": t.get("trace_id"),
                "message": t.get("message", "")[:50] + ("..." if len(t.get("message", "")) > 50 else ""),
                "ttft_ms": t.get("ttft_ms"),
                "total_time_ms": t.get("total_time_ms"),
                "iterations": len(t.get("iterations", [])),
                "timestamp": t.get("timestamp")
            }
            for t in traces
        ],
        "total": len(trace_history)
    }


@app.get("/api/traces/{trace_id}")
def get_trace_detail(trace_id: str):
    """获取单个 trace 详情"""
    for trace in trace_history:
        if trace.get("trace_id") == trace_id:
            return trace
    raise HTTPException(status_code=404, detail=f"Trace {trace_id} not found")


# ==================== 健康检查 ====================
@app.get("/health")
def health_check():
    """健康检查端点"""
    try:
        # 检查 Neo4j 连接
        stats = get_neo4j_dashboard_stats()
        return {
            "status": "healthy",
            "neo4j": "connected",
            "companies": stats.get("total_companies", 0),
            "version": "2.0.0-neo4j"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "neo4j": "disconnected",
            "error": str(e)
        }


# ==================== 启动事件 ====================
@app.on_event("startup")
async def startup_event():
    """启动时验证 Neo4j 连接"""
    print("=" * 50)
    print("🚀 商机知识图谱 API (Neo4j 版本)")
    print("=" * 50)
    
    try:
        stats = get_neo4j_dashboard_stats()
        print(f"✓ Neo4j 连接成功")
        print(f"  - 公司数: {stats.get('total_companies', 0)}")
        print(f"  - 销售数: {stats.get('total_sales', 0)}")
    except Exception as e:
        print(f"⚠ Neo4j 连接失败: {e}")
        print("  请确保 Neo4j 容器正在运行")


@app.on_event("shutdown")
async def shutdown_event():
    """关闭时清理连接"""
    try:
        Neo4jConnection().close()
        print("✓ Neo4j 连接已关闭")
    except:
        pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
