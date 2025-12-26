"""
FastAPI 后端服务
提供仪表盘统计、图谱可视化和 Agent 聊天 API
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import os
from typing import Optional, List, Dict, Any

# 导入图工具
from graph_tools import (
    get_graph,
    search_company,
    get_company_profile,
    find_common_contacts,
    recommend_similar_companies,
    analyze_sales_performance
)

app = FastAPI(title="商机知识图谱 API", version="1.0.0")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据库路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "db", "opportunities.db")


def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# ==================== API 模型 ====================
class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    answer: str
    data: Optional[Dict[str, Any]] = None
    tool_used: Optional[str] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: Dict[str, str]


# ==================== 仪表盘 API ====================
@app.get("/api/stats/dashboard")
def get_dashboard_stats():
    """获取仪表盘统计数据"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 总商机数
    cursor.execute("SELECT COUNT(*) FROM opportunities")
    total_opportunities = cursor.fetchone()[0]
    
    # 总金额
    cursor.execute("SELECT SUM(amount) FROM opportunities")
    total_amount = cursor.fetchone()[0] or 0
    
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
    
    conn.close()
    
    return {
        "total_opportunities": total_opportunities,
        "total_amount": total_amount,
        "stages": stages,
        "top_industries": top_industries,
        "sales_ranking": sales_ranking,
        "product_distribution": product_distribution
    }


# ==================== 图谱 API ====================
@app.get("/api/graph/visualize")
def get_graph_data(limit: int = 200):
    """获取图谱可视化数据（Cytoscape 格式）"""
    G = get_graph()
    
    nodes = []
    edges = []
    node_set = set()
    
    # 限制节点数量
    count = 0
    for node, data in G.nodes(data=True):
        if count >= limit:
            break
        nodes.append({
            "data": {
                "id": node,
                "label": node[:20] + "..." if len(node) > 20 else node,
                "type": data.get("type", "Unknown")
            }
        })
        node_set.add(node)
        count += 1
    
    # 添加边（只包含已添加节点的边）
    for u, v, data in G.edges(data=True):
        if u in node_set and v in node_set:
            edges.append({
                "data": {
                    "source": u,
                    "target": v,
                    "label": data.get("relation", "")
                }
            })
    
    return {"nodes": nodes, "edges": edges}


# ==================== Agent API ====================
# 导入 LLM 服务
try:
    from llm_service import agent_chat as llm_agent_chat
    LLM_AVAILABLE = True
    print("✓ LLM 服务已加载")
except ImportError:
    LLM_AVAILABLE = False
    print("⚠ LLM 服务未加载，使用规则路由模式")


def tool_executor(tool_name: str, args: Dict[str, Any]) -> Any:
    """增强版工具执行器 - 支持 8 个复杂工具"""
    
    # 1. 意图识别（由 LLM 自行处理，这里返回确认）
    if tool_name == "classify_intent":
        return {
            "intent": args.get("intent"),
            "entities": args.get("entities", []),
            "reasoning": args.get("reasoning", ""),
            "status": "意图已识别，继续执行相应工具"
        }
    
    # 2. 销售业绩分析（增强版）
    elif tool_name == "analyze_sales_performance":
        sales_name = args.get("sales_name", "")
        include_ranking = args.get("include_ranking", True)
        
        conn = get_db()
        cursor = conn.cursor()
        
        # 基础业绩
        cursor.execute("""
            SELECT owner, SUM(amount) as total, COUNT(*) as cnt
            FROM opportunities WHERE owner LIKE ?
            GROUP BY owner
        """, (f"%{sales_name}%",))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return {"error": f"未找到销售: {sales_name}"}
        
        result = {
            "销售人员": row[0],
            "客户数量": row[2],
            "总销售额": f"¥{row[1]:,.2f}",
            "销售额数值": row[1]
        }
        
        # 阶段分布
        cursor.execute("""
            SELECT stage, COUNT(*) as cnt, SUM(amount) as amt
            FROM opportunities WHERE owner LIKE ?
            GROUP BY stage ORDER BY amt DESC
        """, (f"%{sales_name}%",))
        result["阶段分布"] = [{"阶段": r[0], "数量": r[1], "金额": f"¥{r[2]:,.2f}"} for r in cursor.fetchall() if r[0]]
        
        # 行业分布
        cursor.execute("""
            SELECT industry, COUNT(*) FROM opportunities 
            WHERE owner LIKE ? AND industry IS NOT NULL
            GROUP BY industry ORDER BY COUNT(*) DESC LIMIT 5
        """, (f"%{sales_name}%",))
        result["行业分布Top5"] = [{"行业": r[0], "数量": r[1]} for r in cursor.fetchall()]
        
        # 排名信息
        if include_ranking:
            cursor.execute("""
                SELECT owner, SUM(amount) as total FROM opportunities 
                GROUP BY owner ORDER BY total DESC
            """)
            all_sales = cursor.fetchall()
            for i, (name, _) in enumerate(all_sales):
                if sales_name in name:
                    result["排名"] = f"第 {i+1} 名 / 共 {len(all_sales)} 人"
                    break
        
        conn.close()
        return result
    
    # 3. 销售对比分析
    elif tool_name == "compare_sales":
        sales_names = args.get("sales_names", [])
        if len(sales_names) < 2:
            return {"error": "至少需要 2 个销售人员进行对比"}
        
        conn = get_db()
        cursor = conn.cursor()
        
        results = []
        for name in sales_names:
            cursor.execute("""
                SELECT owner, SUM(amount), COUNT(*) FROM opportunities 
                WHERE owner LIKE ? GROUP BY owner
            """, (f"%{name}%",))
            row = cursor.fetchone()
            if row:
                results.append({
                    "销售人员": row[0],
                    "总金额": row[1],
                    "客户数": row[2],
                    "客单价": round(row[1] / row[2], 2) if row[2] > 0 else 0
                })
        
        conn.close()
        
        # 排序
        results.sort(key=lambda x: x["总金额"], reverse=True)
        for i, r in enumerate(results):
            r["排名"] = i + 1
            r["总金额"] = f"¥{r['总金额']:,.2f}"
            r["客单价"] = f"¥{r['客单价']:,.2f}"
        
        return {"对比结果": results, "对比维度": ["总金额", "客户数", "客单价"]}
    
    # 4. 公司画像（增强版）
    elif tool_name == "get_company_profile":
        company_name = args.get("company_name", "")
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT company_name, industry, amount, stage, owner, products, created_time
            FROM opportunities WHERE company_name LIKE ? LIMIT 1
        """, (f"%{company_name}%",))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return {"error": f"未找到公司: {company_name}"}
        
        result = {
            "公司名称": row[0],
            "行业": row[1] or "未知",
            "商机金额": f"¥{row[2]:,.2f}" if row[2] else "未知",
            "当前阶段": row[3] or "未知",
            "负责销售": row[4] or "未知",
            "关联产品": row[5].split("|") if row[5] else [],
            "创建时间": row[6] or "未知"
        }
        
        # 同行业公司
        cursor.execute("""
            SELECT DISTINCT company_name FROM opportunities 
            WHERE industry = ? AND company_name != ? LIMIT 5
        """, (row[1], row[0]))
        result["同行业公司"] = [r[0] for r in cursor.fetchall()]
        
        conn.close()
        return result
    
    # 5. 关系链分析
    elif tool_name == "analyze_relationship_chain":
        entity_a = args.get("entity_a", "")
        entity_b = args.get("entity_b", "")
        
        G = get_graph()
        
        # 检查节点是否存在
        if entity_a not in G or entity_b not in G:
            return {"error": f"实体不存在: {entity_a if entity_a not in G else entity_b}"}
        
        # 查找路径
        import networkx as nx
        try:
            path = nx.shortest_path(G, entity_a, entity_b)
            return {
                "起点": entity_a,
                "终点": entity_b,
                "路径长度": len(path) - 1,
                "路径": " → ".join(path),
                "节点详情": [{"节点": n, "类型": G.nodes[n].get("type", "未知")} for n in path]
            }
        except nx.NetworkXNoPath:
            return {"error": f"未找到 {entity_a} 和 {entity_b} 之间的关联路径"}
    
    # 6. 智能推荐
    elif tool_name == "smart_recommend":
        recommend_type = args.get("recommend_type", "similar_industry")
        limit = args.get("limit", 5)
        
        conn = get_db()
        cursor = conn.cursor()
        
        if recommend_type == "high_value":
            cursor.execute("""
                SELECT company_name, amount, stage, owner FROM opportunities 
                ORDER BY amount DESC LIMIT ?
            """, (limit,))
            results = [{"公司": r[0], "金额": f"¥{r[1]:,.2f}", "阶段": r[2], "负责人": r[3]} for r in cursor.fetchall()]
            return {"推荐类型": "高价值客户", "结果": results}
        
        elif recommend_type == "at_risk":
            # 长期未跟进的商机
            cursor.execute("""
                SELECT company_name, stage, owner, created_time FROM opportunities 
                WHERE stage NOT LIKE '%合同%' ORDER BY created_time ASC LIMIT ?
            """, (limit,))
            results = [{"公司": r[0], "阶段": r[1], "负责人": r[2], "创建时间": r[3]} for r in cursor.fetchall()]
            return {"推荐类型": "可能流失客户", "结果": results}
        
        conn.close()
        return {"推荐类型": recommend_type, "结果": []}
    
    # 7. 数据聚合查询
    elif tool_name == "aggregate_query":
        group_by = args.get("group_by", "owner")
        metric = args.get("metric", "count")
        top_n = args.get("top_n", 10)
        filter_stage = args.get("filter_stage")
        
        conn = get_db()
        cursor = conn.cursor()
        
        field_map = {"owner": "owner", "stage": "stage", "industry": "industry", "product": "products"}
        field = field_map.get(group_by, "owner")
        
        if metric == "count":
            sql = f"SELECT {field}, COUNT(*) as val FROM opportunities"
        elif metric == "sum_amount":
            sql = f"SELECT {field}, SUM(amount) as val FROM opportunities"
        else:
            sql = f"SELECT {field}, AVG(amount) as val FROM opportunities"
        
        if filter_stage:
            sql += f" WHERE stage LIKE '%{filter_stage}%'"
        
        sql += f" GROUP BY {field} ORDER BY val DESC LIMIT {top_n}"
        
        cursor.execute(sql)
        results = []
        for r in cursor.fetchall():
            val = r[1]
            if metric in ["sum_amount", "avg_amount"]:
                val = f"¥{val:,.2f}" if val else "¥0"
            results.append({group_by: r[0] or "未知", "数值": val})
        
        conn.close()
        return {"分组维度": group_by, "统计指标": metric, "结果": results}
    
    # 8. 实体搜索
    elif tool_name == "search_entity":
        keyword = args.get("keyword", "")
        entity_type = args.get("entity_type", "all")
        
        G = get_graph()
        results = []
        
        for node, data in G.nodes(data=True):
            if keyword.lower() in node.lower():
                node_type = data.get("type", "Unknown")
                if entity_type == "all" or node_type == entity_type:
                    results.append({"名称": node, "类型": node_type})
                    if len(results) >= 10:
                        break
        
        return {"搜索词": keyword, "类型筛选": entity_type, "结果数": len(results), "结果": results}
    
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
            return ChatResponse(**result)
        except Exception as e:
            print(f"LLM 调用失败，降级到规则路由: {e}")
    
    # 降级：规则路由
    tool_used = None
    result = None
    
    try:
        if "推荐" in message:
            company = extract_entity(message, "公司")
            if company:
                result = recommend_similar_companies(company)
                tool_used = "recommend_similar_companies"
            else:
                result = "请指定公司名称，例如：'推荐与XX公司相似的客户'"
                
        elif "关联" in message or "共同" in message:
            companies = extract_companies(message)
            if len(companies) >= 2:
                result = find_common_contacts(companies[0], companies[1])
                tool_used = "find_common_contacts"
            else:
                result = "请指定两个公司名称，例如：'查找A公司和B公司的关联'"
                
        elif "画像" in message or "详情" in message:
            company = extract_entity(message, "公司")
            if company:
                result = get_company_profile(company)
                tool_used = "get_company_profile"
            else:
                result = "请指定公司名称，例如：'查看XX公司的画像'"
                
        elif "业绩" in message or "销售" in message:
            name = extract_entity(message, "人")
            if name:
                result = analyze_sales_performance(name)
                tool_used = "analyze_sales_performance"
            else:
                conn = get_db()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT owner, SUM(amount) as total, COUNT(*) as count
                    FROM opportunities 
                    WHERE owner IS NOT NULL AND owner != ''
                    GROUP BY owner 
                    ORDER BY total DESC 
                    LIMIT 5
                """)
                rows = cursor.fetchall()
                conn.close()
                result = {
                    "summary": "销售业绩 Top5",
                    "data": [{"name": r[0], "amount": r[1], "count": r[2]} for r in rows]
                }
                tool_used = "database_query"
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


def extract_entity(message: str, entity_type: str) -> Optional[str]:
    """从消息中提取实体（简单实现）"""
    # 这里可以接入更复杂的 NER，目前用简单规则
    G = get_graph()
    
    for node, data in G.nodes(data=True):
        if node in message:
            if entity_type == "公司" and data.get("type") == "Company":
                return node
            elif entity_type == "人" and data.get("type") == "Person":
                return node
    return None


def extract_companies(message: str) -> List[str]:
    """提取消息中的公司名称"""
    G = get_graph()
    companies = []
    for node, data in G.nodes(data=True):
        if data.get("type") == "Company" and node in message:
            companies.append(node)
    return companies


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


# ==================== 启动事件 ====================
@app.on_event("startup")
async def startup_event():
    """启动时加载图数据"""
    print("加载知识图谱...")
    get_graph()
    print("✓ 图谱加载完成")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
