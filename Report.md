# 商机知识图谱与 Agent 分析系统 - 技术报告

## 📊 系统概览

本系统是一个轻量级的**商机数据中台 Demo**，实现了可视化仪表盘、知识图谱探索和 AI Agent 智能助手三大核心功能。

### 数据规模
| 指标 | 数值 |
|------|------|
| 商机记录 | 1,569 条 |
| 总金额 | ¥54,674,342 |
| 销售人员 | 10+ |
| 产品线 | 10+ |

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + Vite)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  Dashboard   │  │ GraphExplorer│  │  AI 助手     │       │
│  │  (ECharts)   │  │ (Cytoscape)  │  │  (Chat UI)   │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP API
┌────────────────────────────┴────────────────────────────────┐
│                   Backend (FastAPI)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ /api/stats   │  │ /api/graph   │  │ /api/agent   │       │
│  │  dashboard   │  │  visualize   │  │    chat      │       │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘       │
│         │                 │                 │                │
│  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴───────┐       │
│  │   SQLite     │  │   NetworkX   │  │  LLM Service │       │
│  │  Database    │  │    Graph     │  │  (GPT-4o)    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

---

## 🤖 Agent Tool 调用链路

### 完整调用流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端 (React)
    participant B as 后端 (FastAPI)
    participant L as LLM (GPT-4o-mini)
    participant T as Tool 执行器
    participant D as 数据源 (SQLite/Graph)
    
    U->>F: 输入问题: "分析杨文议的业绩"
    F->>B: POST /api/agent/chat
    B->>L: 第一次调用 (带 Tools 定义)
    L-->>B: tool_calls: analyze_sales_performance
    B->>T: 执行工具 (sales_name: "杨文议")
    T->>D: SQL 查询
    D-->>T: 业绩数据
    T-->>B: 工具结果 JSON
    B->>L: 第二次调用 (携带工具结果)
    L-->>B: 自然语言回复
    B-->>F: { answer, data, tool_used }
    F-->>U: 显示 Markdown 格式
```

### 核心代码逻辑

```python
# llm_service.py - agent_chat 函数
async def agent_chat(user_message: str, tool_executor):
    # 1. 构建消息
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]
    
    # 2. 第一次 LLM 调用 - 决定使用什么工具
    response = await call_llm(messages, tools=TOOLS)
    
    if response["tool_calls"]:  # LLM 选择了工具
        tool_name = response["tool_calls"][0]["function"]["name"]
        tool_args = response["tool_calls"][0]["function"]["arguments"]
        
        # 3. 执行工具
        tool_result = tool_executor(tool_name, tool_args)
        
        # 4. 第二次 LLM 调用 - 生成自然语言回复
        messages.append({"role": "tool", "content": tool_result})
        final_response = await call_llm(messages)
        
        return {"answer": final_response, "tool_used": tool_name}
```

---

## 🔧 可用工具列表

| 工具名称 | 功能描述 | 参数 | 数据源 |
|---------|---------|------|--------|
| `analyze_sales_performance` | 分析销售人员业绩 | `sales_name: str` | SQLite |
| `search_company` | 搜索公司 | `keyword: str` | NetworkX Graph |
| `get_company_profile` | 获取公司画像 | `company_name: str` | NetworkX Graph |
| `recommend_similar_companies` | 推荐相似客户 | `company_name: str` | NetworkX Graph |
| `find_common_contacts` | 查找共同联系人 | `company_a, company_b: str` | NetworkX Graph |
| `get_dashboard_stats` | 获取仪表盘统计 | 无 | SQLite |

### 工具定义示例

```python
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "analyze_sales_performance",
            "description": "分析销售人员的业绩表现",
            "parameters": {
                "type": "object",
                "properties": {
                    "sales_name": {
                        "type": "string",
                        "description": "销售人员姓名"
                    }
                },
                "required": ["sales_name"]
            }
        }
    }
]
```

---

## ✅ 已实现功能

### 1. 仪表盘 Dashboard
- KPI 卡片（商机数/金额/销售/产品）
- 阶段漏斗图
- 行业饼图
- 销售业绩柱状图
- 热门产品表格

### 2. 知识图谱 GraphExplorer
- Cytoscape.js 可视化
- 节点类型筛选（公司/销售/联系人/产品/行业）
- 节点搜索高亮
- **节点间距调节滑块**
- **点击节点显示关联信息**
- 缩放控制

### 3. AI 助手 ChatWindow
- 悬浮窗交互
- **实时显示工具调用**
- **Markdown 渲染**
- 工具标签显示

---

## 📁 项目文件结构

```
knowledge_graph_agent/
├── server_api.py        # FastAPI 后端
├── llm_service.py       # LLM 服务 + Tool 定义
├── graph_tools.py       # 图谱分析工具
├── init_db.py           # 数据库初始化
├── db/
│   └── opportunities.db # SQLite 数据库
├── business_graph.graphml
└── web_ui/              # React 前端
    ├── src/
    │   ├── App.tsx
    │   ├── components/
    │   │   └── ChatWindow.tsx
    │   ├── pages/
    │   │   ├── Dashboard.tsx
    │   │   └── GraphExplorer.tsx
    │   └── services/
    │       └── api.ts
    └── package.json
```

---

## 🚀 启动命令

```bash
# 后端
cd knowledge_graph_agent
python -m uvicorn server_api:app --port 8000

# 前端
cd web_ui
npm run dev
```

**访问地址**: http://localhost:3000

---

## 🔑 LLM 配置

| 配置项 | 值 |
|--------|-----|
| API URL | https://api.gpt.ge |
| Model | gpt-4o-mini |
| 超时 | 60 秒 |

---

*报告生成时间: 2025-12-25*
