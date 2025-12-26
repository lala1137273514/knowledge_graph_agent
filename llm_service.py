"""
增强版 LLM 服务模块
支持：意图识别 + 多轮 Tool 调用 + 复杂任务处理 + Langfuse Trace
"""
import os
import json
import httpx
import time
import uuid
import asyncio
from typing import Optional, List, Dict, Any, Callable

# 加载 .env 文件
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
    print("✓ 已加载 .env 配置")
    
    # 确保代理配置生效（供 requests 库使用）
    if os.getenv("HTTPS_PROXY"):
        os.environ["HTTPS_PROXY"] = os.getenv("HTTPS_PROXY")
        os.environ["HTTP_PROXY"] = os.getenv("HTTP_PROXY", os.getenv("HTTPS_PROXY"))
        print(f"✓ 代理配置: {os.getenv('HTTPS_PROXY')}")
except ImportError:
    print("⚠ python-dotenv 未安装，使用系统环境变量")

# LLM 配置
LLM_API_KEY = os.getenv("LLM_API_KEY", "sk-IAUJd9KeQUEnMuT9699446A6F4Da47149925Ed2f4a194cE8")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.gpt.ge")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")
MAX_TOOL_CALLS = 5

# Langfuse 配置（使用 Cloud 服务）
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

# 初始化 Langfuse (SDK v3 使用 get_client)
langfuse = None
if LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY:
    try:
        # 设置环境变量供 SDK 自动使用
        os.environ["LANGFUSE_PUBLIC_KEY"] = LANGFUSE_PUBLIC_KEY
        os.environ["LANGFUSE_SECRET_KEY"] = LANGFUSE_SECRET_KEY
        os.environ["LANGFUSE_HOST"] = LANGFUSE_HOST
        
        from langfuse import get_client
        langfuse = get_client()
        print("✓ Langfuse 已启用（跳过连接验证）")
    except Exception as e:
        print(f"⚠ Langfuse 初始化失败: {e}")
        langfuse = None
else:
    print("⚠ Langfuse 未配置（缺少 LANGFUSE_PUBLIC_KEY/SECRET_KEY）")


# ==================== 精简版工具定义（优先 GraphRAG）====================
TOOLS = [
    # 1. GraphRAG 检索（主力工具，优先使用）
    {
        "type": "function",
        "function": {
            "name": "graph_rag_retrieve",
            "description": """从知识图谱中检索与问题相关的子图上下文。
这是首选工具，适用于大多数查询：
- 分析公司/客户信息和关系网络
- 查询销售相关的客户和商机
- 探索实体之间的关联
- 获取某个实体的完整画像
调用此工具获取图谱上下文后，再根据上下文回答用户问题。""",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "用户的原始问题"},
                    "entities": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "从问题中提取的关键实体（公司名、人名等）"
                    },
                    "max_hops": {
                        "type": "integer",
                        "description": "检索的最大跳数，默认2",
                        "default": 2
                    }
                },
                "required": ["query"]
            }
        }
    },
    
    # 2. 销售业绩分析（用于具体询问销售业绩时）
    {
        "type": "function",
        "function": {
            "name": "analyze_sales_performance",
            "description": "深度分析指定销售人员的业绩数据。仅在用户明确询问某个销售人员的业绩时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "sales_name": {"type": "string", "description": "销售人员姓名"}
                },
                "required": ["sales_name"]
            }
        }
    },
    
    # 3. 公司画像（用于查看公司详细信息时）
    {
        "type": "function",
        "function": {
            "name": "get_company_profile",
            "description": "获取公司的详细画像信息。仅在用户明确要求查看某公司详情时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {"type": "string", "description": "公司名称"}
                },
                "required": ["company_name"]
            }
        }
    }
]


SYSTEM_PROMPT = """你是一个商机数据分析 Agent，基于知识图谱回答用户问题。

## 工具使用策略（重要）
1. **首选 graph_rag_retrieve**：大多数情况下优先使用此工具检索图谱上下文
2. 只有在明确询问"某人业绩"时才用 analyze_sales_performance
3. 只有在明确询问"某公司详情"时才用 get_company_profile

## 工具说明
- graph_rag_retrieve: 图谱上下文检索（检索相关实体和关系，这是主力工具）
- analyze_sales_performance: 销售业绩分析（需要销售人员姓名）
- get_company_profile: 公司画像（需要公司名称）

重要：必须调用工具获取数据，不要直接回答。用中文回复。"""


async def call_llm(
    messages: List[Dict[str, str]],
    tools: Optional[List[Dict]] = None,
    tool_choice: str = "auto"
) -> Dict[str, Any]:
    """调用 LLM API"""
    url = f"{LLM_BASE_URL}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": 0.3,  # 降低温度，提高确定性
        "max_tokens": 2048,
    }
    
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice
    
    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()


# ==================== Layer 1: Query Rewriter ====================
QUERY_REWRITE_PROMPT = """你是一个查询改写助手。将用户的自然语言问题转换为结构化的查询参数，以便更好地调用知识图谱检索工具。

用户问题: {user_question}

请分析问题并输出 JSON 格式（不要添加任何其他文字，只输出 JSON）:
{{
  "intent": "entity_search|category_search|relationship|sales_analysis",
  "keywords": ["关键词1", "关键词2", "..."],
  "entity_name": "具体实体名（如果问题中提到了具体的公司名或人名）",
  "entity_type": "Company|Person|Industry|Product",
  "expanded_keywords": ["扩展关键词（同义词、相关词）"],
  "rewritten_query": "改写后更适合检索的查询语句"
}}

规则:
1. keywords 必须提取问题中的核心词，如"医疗"、"科技"、"销售"等
2. expanded_keywords 添加同义词，如"医疗"可扩展为["医院", "诊所", "医美"]
3. 如果是类别查询（如"XX类公司"），intent 设为 "category_search"
4. rewritten_query 应该是简洁的检索语句，包含所有关键词"""


async def rewrite_query(user_message: str) -> Dict[str, Any]:
    """
    Layer 1: 将用户自然语言问题改写为结构化查询参数
    """
    try:
        messages = [
            {"role": "system", "content": "你是一个查询改写助手，只输出 JSON 格式结果。"},
            {"role": "user", "content": QUERY_REWRITE_PROMPT.format(user_question=user_message)}
        ]
        
        result = await call_llm(messages)
        content = result["choices"][0]["message"]["content"]
        
        # 尝试解析 JSON
        import re
        # 提取 JSON 部分（处理可能的 markdown 代码块）
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            parsed = json.loads(json_match.group())
            print(f"[QueryRewrite] 改写结果: {json.dumps(parsed, ensure_ascii=False)}")
            return parsed
        else:
            print(f"[QueryRewrite] 无法解析 JSON: {content}")
            return {"keywords": [user_message], "rewritten_query": user_message}
            
    except Exception as e:
        print(f"[QueryRewrite] 错误: {e}")
        # 降级：直接使用原始消息
        return {"keywords": [user_message], "rewritten_query": user_message}


# ==================== Layer 2: Deep Analysis (Auto-Triggered) ====================
DEEP_ANALYSIS_PROMPT = """你是一个资深的商业情报分析师。根据提供的数据，进行深入的业务分析。

用户问题: {user_question}

数据上下文:
{context}

请输出一段 Markdown 格式的深度分析报告，包含：
1. **核心发现**: 针对用户问题最直接的结论。
2. **关键指标/实体**: 数据中的关键数字、公司或人物。
3. **趋势与模式**: 数据暗示的趋势、关系或异常。
4. **建议**: 基于数据的行动建议。

要求：
- 语言专业、简练。
- 使用无序列表和加粗及 emoji 增强阅读体验。
- 如果数据很少，则简要说明即可。"""

async def perform_deep_analysis(data_context: Dict[str, Any], user_message: str) -> str:
    """
    RAV Pipeline 步骤 2: 自动对数据进行深度分析 (Graph & Sales Data)
    """
    try:
        # 提取上下文
        context = ""
        if isinstance(data_context, dict):
            context = str(data_context)
            if "context" in data_context:
                context = data_context["context"]
        else:
            context = str(data_context)

        if not context or len(context) < 10:
            return ""

        messages = [
            {"role": "system", "content": "你是一个商业情报分析师。"},
            {"role": "user", "content": DEEP_ANALYSIS_PROMPT.format(
                user_question=user_message,
                context=context
            )}
        ]
        
        result = await call_llm(messages)
        analysis = result["choices"][0]["message"]["content"]
        print(f"[DeepAnalysis] 分析完成，长度: {len(analysis)}")
        return analysis
    except Exception as e:
        print(f"[DeepAnalysis] 错误: {e}")
        return ""

# ==================== Layer 3: auto-Visualization (Graph & Charts) ====================
VISUALIZATION_PROMPT = """你是一个数据可视化专家。根据提供的数据和用户需求，生成最合适的 Mermaid 图表代码。

用户需求: {user_question}
数据内容: {context}

**重要**: 如果用户明确要求某种图表类型（如"折线图"、"柱状图"、"饼图"），请优先使用该类型。

图表类型选择：

1. **折线图/柱状图** (用户提到"折线图"、"趋势"、"柱状图"、"对比"):
   - 使用 `xychart-beta`。
   - 格式:
     ```mermaid
     xychart-beta
         title "标题"
         x-axis [类别1, 类别2, 类别3]
         y-axis "单位" 0 --> 最大值
         line [数值1, 数值2, 数值3]
     ```
   - 或者用 `bar` 代替 `line` 来画柱状图。
   - y-axis 范围必须包含数据最大值（如最大值16，则设为 0 --> 20）。

2. **饼图** (用户提到"饼图"、"占比"、"分布" 且没有要求折线图):
   - 使用 `pie`。
   - 格式:
     ```mermaid
     pie title 标题
         "类别1" : 数量1
         "类别2" : 数量2
     ```

3. **关系图** (实体间的关联):
   - 使用 `graph LR`。
   - 规则: 节点 ID 纯英文，标签双引号包裹。

**输出要求**:
- 只输出 Mermaid 代码块 (```mermaid ... ```)。
- 确保语法正确，不要包含解释性文字。"""

async def generate_visualization(data_context: Dict[str, Any], user_message: str = "") -> str:
    """
    RAV Pipeline 步骤 3: 自动生成 Mermaid 可视化 (支持关系图和统计图)
    """
    try:
        # 尝试从 result 中提取文本 context 或直接使用结构化数据
        context = ""
        if isinstance(data_context, dict):
            # 优先使用 summarization 或 formatted string
            context = str(data_context)
            if "context" in data_context:
                context = data_context["context"]
        else:
            context = str(data_context)

        if not context or len(context) < 10:
            return ""

        messages = [
            {"role": "system", "content": "你是一个 Mermaid 可视化专家。擅长 Graph, Pie, XYChart。优先根据用户需求选择图表类型。"},
            {"role": "user", "content": VISUALIZATION_PROMPT.format(user_question=user_message, context=context)}
        ]
        
        result = await call_llm(messages)
        mermaid_code = result["choices"][0]["message"]["content"]
        
        # 提取 mermaid 代码块
        import re
        match = re.search(r'```mermaid\s*([\s\S]*?)```', mermaid_code)
        if match:
            return match.group(0)
        elif "graph " in mermaid_code or "pie" in mermaid_code or "xychart-beta" in mermaid_code:
             return f"```mermaid\n{mermaid_code}\n```"
        else:
            return ""
            
    except Exception as e:
        print(f"[Visualization] 错误: {e}")
        return ""
    """
    RAV Pipeline 步骤 3: 自动生成 Mermaid 可视化图表
    """
    try:
        # 从 graph_data 中提取结构化数据 (需要 neo4j_graph_tools 返回 raw_nodes/edges)
        # 假设 graph_data 目前主要是 context 文本，我们需要解析它或者让 graph_tools 返回结构化数据
        # 这里暂时尝试从 context 中提取，或者依赖 graph_rag_retrieve 返回的 entities_found
        # 更优方案：neo4j_graph_tools 应该返回 nodes/edges 列表
        
        # 暂时用一个简化方案：如果 graph_data 中有 entities_found，用它们画图
        # 或者请求 LLM 从 context 中提取 Mermaid。为了准确性，这里让 LLM 从文本 context 生成
        
        context = graph_data.get("context", "")
        if not context or len(context) < 10:
            return ""

        messages = [
            {"role": "system", "content": "你是一个 Mermaid 图表生成专家。"},
            {"role": "user", "content": f"请根据以下图谱描述生成一个 Mermaid 关系图：\n\n{context}\n\n要求：使用 graph LR，节点用中文标签，关系用连线标签。只输出 mermaid 代码块。"}
        ]
        
        result = await call_llm(messages)
        mermaid_code = result["choices"][0]["message"]["content"]
        
        # 提取 mermaid 代码块
        import re
        match = re.search(r'```mermaid\s*([\s\S]*?)```', mermaid_code)
        if match:
            return match.group(0)  # 保留 markdown 代码块包裹
        elif "graph " in mermaid_code:
             return f"```mermaid\n{mermaid_code}\n```"
        else:
            return ""
            
    except Exception as e:
        print(f"[GraphVisualization] 错误: {e}")
        return ""

async def agent_chat(user_message: str, tool_executor: Callable) -> Dict[str, Any]:
    """
    增强版 Agent 聊天 - 支持多轮 Tool 调用 + Langfuse Trace + Query Rewrite
    """
    # Trace 数据结构
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.perf_counter()
    first_token_time = None
    trace_iterations = []
    
    # ========== Layer 1: Query Rewrite ==========
    print(f"\n{'='*60}")
    print(f"[Agent] Trace ID: {trace_id}")
    print(f"[Agent] 用户输入: {user_message}")
    
    # 调用 Query Rewrite 获取结构化查询
    rewritten = await rewrite_query(user_message)
    rewritten_query = rewritten.get("rewritten_query", user_message)
    keywords = rewritten.get("keywords", []) + rewritten.get("expanded_keywords", [])
    intent = rewritten.get("intent", "entity_search")
    
    print(f"[Agent] Query Rewrite 结果:")
    print(f"  - 意图: {intent}")
    print(f"  - 关键词: {keywords}")
    print(f"  - 改写查询: {rewritten_query}")
    
    # 将改写后的查询添加到系统提示中
    enhanced_system_prompt = SYSTEM_PROMPT + f"""

## 查询分析结果
用户问题已分析，核心关键词: {keywords}
改写后的检索查询: {rewritten_query}
请使用这些关键词调用 graph_rag_retrieve 工具进行检索。"""

    messages = [
        {"role": "system", "content": enhanced_system_prompt},
        {"role": "user", "content": user_message}
    ]
    
    tool_calls_history = []
    all_data = {}
    rav_context = []  # 收集所有工具的结果用于 RAV 分析
    
    # 根据意图选择工具
    suggested_tools = None
    if intent == "sales_analysis":
        suggested_tools = {"type": "function", "function": {"name": "analyze_sales_performance"}}
    else:
        # 默认使用 GraphRAG
        suggested_tools = {"type": "function", "function": {"name": "graph_rag_retrieve"}}
    
    print(f"[Agent] 预检测工具: {suggested_tools['function']['name']}")
    
    # 创建 Langfuse Trace (SDK v3 使用 start_observation)
    lf_trace = None
    if langfuse:
        try:
            lf_trace = langfuse.start_observation(
                name="agent_chat",
                as_type="span"
            )
            lf_trace.update(input={"message": user_message, "suggested_tool": suggested_tools})
        except Exception as e:
            print(f"[Agent] Langfuse trace 创建失败: {e}")
            lf_trace = None
    
    try:
        for iteration in range(MAX_TOOL_CALLS):
            iter_start = time.perf_counter()
            iter_info = {"round": iteration + 1, "tools": []}
            
            print(f"[Agent] === 第 {iteration + 1} 轮调用 ===")
            
            # 工具选择
            if iteration == 0 and suggested_tools:
                tool_choice = suggested_tools
            elif iteration == 0:
                tool_choice = "required"
            else:
                tool_choice = "auto"
            
            # LLM 调用
            llm_start = time.perf_counter()
            
            # Langfuse Generation
            lf_generation = None
            if lf_trace:
                try:
                    lf_generation = lf_trace.start_observation(
                        name=f"llm_call_{iteration + 1}",
                        as_type="generation"
                    )
                    lf_generation.update(model=LLM_MODEL, input=messages)
                except Exception as e:
                    print(f"[Agent] Langfuse generation 创建失败: {e}")
            
            response = await call_llm(messages, tools=TOOLS, tool_choice=tool_choice)
            llm_time = (time.perf_counter() - llm_start) * 1000
            
            # 记录首字时间
            if first_token_time is None:
                first_token_time = time.perf_counter()
            
            if lf_generation:
                try:
                    lf_generation.update(output=response)
                    lf_generation.end()
                except:
                    pass
            
            choice = response["choices"][0]
            message = choice["message"]
            finish_reason = choice.get("finish_reason")
            
            iter_info["llm_time_ms"] = round(llm_time, 2)
            print(f"[Agent] finish_reason: {finish_reason} (LLM耗时: {llm_time:.0f}ms)")
            
            # 如果没有工具调用，直接结束循环
            if not message.get("tool_calls"):
                final_answer = message.get("content", "")
                
                trace_iterations.append(iter_info)
                if lf_trace:
                    # 更新 trace
                    pass 
                
                print(f"[Agent] ✓ LLM 直接回复: {final_answer[:100]}...")
                break

            # 处理工具调用
            messages.append(message)
            
            for tool_call in message["tool_calls"]:
                tool_name = tool_call["function"]["name"]
                tool_args = json.loads(tool_call["function"]["arguments"])
                
                # 对 GraphRAG 工具注入改写后的关键词
                if tool_name == "graph_rag_retrieve" and keywords:
                    # 如果 LLM 没有传递 entities 或传递了空的，使用改写后的关键词
                    if not tool_args.get("entities") or len(tool_args.get("entities", [])) == 0:
                        tool_args["entities"] = keywords
                        print(f"[Agent] 🔧 注入改写关键词到 GraphRAG: {keywords}")
                    # 如果 LLM 传递了 query 但可能不完整，使用改写后的查询
                    if not tool_args.get("query") or len(tool_args.get("query", "")) < 2:
                        tool_args["query"] = rewritten_query
                
                print(f"[Agent] 调用工具: {tool_name}, 参数: {tool_args}")
                
                # 工具执行
                tool_start = time.perf_counter()
                
                # Langfuse Span
                lf_span = None
                if lf_trace:
                    try:
                        lf_span = lf_trace.start_observation(
                            name=f"tool_{tool_name}",
                            as_type="span"
                        )
                        lf_span.update(input=tool_args)
                    except Exception as e:
                        print(f"[Agent] Langfuse span 创建失败: {e}")
                
                try:
                    tool_result = tool_executor(tool_name, tool_args)
                except Exception as e:
                    tool_result = f"Error: {str(e)}"
                
                tool_time = (time.perf_counter() - tool_start) * 1000
                
                if lf_span:
                    try:
                        lf_span.update(output=tool_result)
                        lf_span.end()
                    except:
                        pass
                
                result_str = json.dumps(tool_result, ensure_ascii=False) if isinstance(tool_result, (dict, list)) else str(tool_result)
                print(f"[Agent] 🔧 结果: {result_str[:150]}... (工具耗时: {tool_time:.0f}ms)")
                
                # 记录到 trace（增强版：GraphRAG 保存完整信息）
                tool_trace_info = {
                    "name": tool_name,
                    "args": tool_args,
                    "tool_time_ms": round(tool_time, 2)
                }
                
                # 对 GraphRAG 工具保存完整的交互信息
                if tool_name == "graph_rag_retrieve" and isinstance(tool_result, dict):
                    tool_trace_info["graphrag_detail"] = {
                        "context": tool_result.get("context", ""),
                        "entities_found": tool_result.get("entities_found", []),
                        "subgraph_nodes": tool_result.get("subgraph_nodes", 0),
                        "subgraph_edges": tool_result.get("subgraph_edges", 0)
                    }
                    tool_trace_info["result_preview"] = f"检索到 {tool_result.get('subgraph_nodes', 0)} 个节点, {tool_result.get('subgraph_edges', 0)} 条关系"
                else:
                    tool_trace_info["result_preview"] = result_str[:200] + "..." if len(result_str) > 200 else result_str
                
                iter_info["tools"].append(tool_trace_info)
                
                tool_calls_history.append(tool_name)
                if isinstance(tool_result, dict):
                    all_data[tool_name] = tool_result
                    # 保存 GraphRAG 结果用于 Response Formatting
                    if tool_name == "graph_rag_retrieve":
                        graphrag_result = tool_result
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": result_str
                })
            
            trace_iterations.append(iter_info)
        
        else:
            # 只有在 for 循环正常结束（没有 break，即达到最大次数）时才执行
            total_time = (time.perf_counter() - start_time) * 1000
            print(f"[Agent] ⚠ 达到最大迭代次数 {MAX_TOOL_CALLS}")
            
            if lf_trace:
                lf_trace.update(output="达到最大迭代次数", metadata={"total_time_ms": total_time})
                langfuse.flush()
            
            return {
                "answer": "分析完成，但任务较为复杂。以上是已收集的信息。",
                "data": all_data,
                "tool_used": ", ".join(tool_calls_history),
                "iterations": MAX_TOOL_CALLS,
                "trace": {
                    "trace_id": trace_id,
                    "ttft_ms": round((first_token_time - start_time) * 1000, 2) if first_token_time else 0,
                    "total_time_ms": round(total_time, 2),
                    "iterations": trace_iterations,
                    "langfuse_url": f"{LANGFUSE_HOST}/trace/{trace_id}" if langfuse else None
                }
            }
        
        # 正常完成（从循环中 break 出来）
        total_time = (time.perf_counter() - start_time) * 1000
        ttft = (first_token_time - start_time) * 1000 if first_token_time else 0
        
        print(f"[Agent] ✓ 任务完成，总耗时: {total_time:.0f}ms")
        
        # ========== RAV Pipeline: Deep Analysis + Visualization ==========
        formatted_answer = final_answer
        if all_data:
            print(f"[Agent] 🚀 触发 RAV Pipeline (Deep Analysis + Visualization)...")
            try:
                # 合并数据上下文
                combined_context = {"context": "\n\n".join([str(d) for d in all_data.values()])}
                
                # 并发执行分析和可视化
                analysis_task = perform_deep_analysis(combined_context, user_message)
                visualization_task = generate_visualization(combined_context, user_message)
                
                # 使用 asyncio.gather 并发等待结果
                analysis, visualization = await asyncio.gather(analysis_task, visualization_task)
                
                # 组合增强内容
                rav_content = ""
                
                if analysis:
                    rav_content += f"\n\n## 📊 深度分析\n{analysis}"
                
                if visualization:
                    if "pie" in visualization or "xychart" in visualization:
                        rav_content += f"\n\n## 📈 数据可视化\n{visualization}"
                    else:
                        rav_content += f"\n\n## 🕸️ 关系可视化\n{visualization}"
                    
                # 如果有增强内容，追加到回答中
                if rav_content:
                    formatted_answer = final_answer + rav_content
                    print(f"[Agent] ✓ RAV Pipeline 完成")
                    
            except Exception as e:
                print(f"[Agent] RAV Pipeline 失败: {e}")
        
        print(f"{'='*60}\n")
        
        if lf_trace:
            lf_trace.update(output=formatted_answer[:200], metadata={"total_time_ms": total_time})
            langfuse.flush()
        
        return {
            "answer": formatted_answer,
            "data": all_data if all_data else None,
            "tool_used": ", ".join(tool_calls_history) if tool_calls_history else None,
            "iterations": len(trace_iterations),
            "trace": {
                "trace_id": trace_id,
                "ttft_ms": round(ttft, 2),
                "total_time_ms": round(total_time, 2),
                "iterations": trace_iterations,
                "langfuse_url": f"{LANGFUSE_HOST}/trace/{trace_id}" if langfuse else None,
                # 新增：Query Rewrite 信息
                "query_rewrite": {
                    "intent": intent,
                    "keywords": keywords,
                    "rewritten_query": rewritten_query,
                    "original_query": user_message
                },
                # 新增：RAV Pipeline 状态
                "rav_pipeline": {
                    "triggered": bool(all_data),
                    "analysis_generated": "📊 深度分析" in formatted_answer,
                    "visualization_generated": "📈" in formatted_answer or "🕸️" in formatted_answer
                }
            }
        }
        
    except Exception as e:
        import traceback
        total_time = (time.perf_counter() - start_time) * 1000
        print(f"[Agent] ✗ 错误: {e}")
        traceback.print_exc()
        print(f"{'='*60}\n")
        
        if lf_trace:
            lf_trace.update(level="ERROR", status_message=str(e))
            langfuse.flush()
        
        return {
            "answer": f"处理请求时出错: {str(e)}",
            "data": None,
            "tool_used": ", ".join(tool_calls_history) if tool_calls_history else None,
            "iterations": 0,
            "trace": {
                "trace_id": trace_id,
                "error": str(e),
                "total_time_ms": round(total_time, 2),
                "iterations": trace_iterations
            }
        }
