# 商机知识图谱与Agent分析系统实施方案 (Full Stack Demo)

## 目标 (Goal)
构建一套轻量级 **商机情报洞察 Demo 系统**，包含企业级可视化大屏、交互式知识图谱以及 AI Agent 悬浮助手。

## 技术栈 (Tech Stack)
-   **Backend**: Python + FastAPI + **SQLite** (轻量持久化) + NetworkX (图计算)
-   **Frontend**: React + Vite + Ant Design (UI) + ECharts (图表) + Cytoscape.js (图可视化)
-   **Data**: CSV → SQLite 导入 + GraphML 图关系

---

## UI 设计规范 (参考 CRM 仪表盘风格)

### 整体布局
```
┌─────────────────────────────────────────────────────────┐
│  Header (蓝色渐变 #1890ff → #096dd9)                     │
│  Logo + 系统名称           用户信息 + KPI 速览卡片        │
├────────┬────────────────────────────────────────────────┤
│        │                                                │
│  左侧   │              主内容区 (白色背景)                │
│  导航栏 │  ┌─────────────────┬─────────────────────┐    │
│  (蓝色) │  │  数据面板        │  客户跟进/图谱       │    │
│        │  │  (多维 KPI 卡)   │  (Cytoscape 画布)   │    │
│  - 首页 │  └─────────────────┴─────────────────────┘    │
│  - 图谱 │                                                │
│  - 助手 │                                     [AI 🤖]   │
│        │                                   (悬浮按钮)    │
└────────┴────────────────────────────────────────────────┘
```

### 配色方案
| 元素 | 颜色 |
|------|------|
| 主色调 | `#1890ff` (Ant Design 蓝) |
| 侧边栏背景 | `#001529` (深蓝) |
| KPI 卡片 | 渐变色 + 圆角 + 阴影 |
| AI 助手按钮 | `#52c41a` (绿色悬浮圆形) |

---

## 模块设计

### 1. 后端服务 (Backend Service)
文件路径: `/knowledge_graph_agent/server_api.py`

**数据持久化 (SQLite):**
```
db/opportunities.db
├── opportunities (商机表)
├── companies (公司表)
├── contacts (联系人表)
└── products (产品表)
```

**数据初始化流程:**
1. 首次启动时，从 CSV 导入数据到 SQLite
2. 同时构建 NetworkX 图并缓存至内存
3. 后续 API 可混合查询 SQL + 图

**核心 API:**

#### `GET /api/stats/dashboard`
返回仪表盘所需的统计数据。

**Response:**
```json
{
  "total_opportunities": 1234,
  "total_amount": 56789000,
  "top_industries": [{"name": "互联网", "count": 100}, ...],
  "sales_ranking": [{"name": "张三", "amount": 1000000}, ...],
  "product_distribution": [{"name": "产品A", "count": 50}, ...]
}
```

#### `GET /api/graph/visualize`
返回用于 Cytoscape 渲染的 JSON 数据。

**Query Params:**
- `limit` (int, optional): 限制返回节点数，默认 200，防止前端卡顿

**Response:**
```json
{
  "nodes": [{"data": {"id": "c1", "label": "公司A", "type": "company"}}],
  "edges": [{"data": {"source": "c1", "target": "p1", "label": "拥有"}}]
}
```

#### `POST /api/agent/chat`
接收用户自然语言问题，返回结构化回复。

**Request:**
```json
{
  "message": "帮我查一下杨文议的业绩"
}
```

**Response:**
```json
{
  "answer": "杨文议的业绩如下...",
  "data": { /* 可选：结构化数据用于前端卡片渲染 */ },
  "tool_used": "analyze_sales_performance"
}
```

**Agent 逻辑 (Rule-based Router):**
由于没有配置真实 LLM Key，实现规则路由来模拟意图识别：
-   包含 "推荐" -> 调用 `recommend_similar_companies`
-   包含 "关联" -> 调用 `find_common_contacts`
-   包含 "画像" -> 调用 `get_company_profile`
-   包含 "业绩" -> 调用 `analyze_sales_performance`
-   其他 -> 调用 `search_company`

**统一错误响应:**
```json
{
  "success": false,
  "error": {
    "code": "NOT_FOUND",
    "message": "未找到相关公司信息"
  }
}
```

---

### 2. 前端应用 (Frontend App)

**目录结构:**
```
/knowledge_graph_agent/web_ui/
├── src/
│   ├── components/       # 可复用组件
│   │   ├── KPICard.tsx
│   │   ├── GraphCanvas.tsx
│   │   └── ChatWindow.tsx
│   ├── pages/            # 页面组件
│   │   ├── Dashboard.tsx
│   │   ├── GraphExplorer.tsx
│   │   └── Assistant.tsx
│   ├── services/         # API 请求封装
│   │   └── api.ts
│   ├── hooks/            # 自定义 Hooks
│   │   └── useGraph.ts
│   ├── App.tsx
│   └── main.tsx
├── package.json
└── vite.config.ts
```

**页面规划 (CRM 风格):**

#### 1. Dashboard (首页/工作台)
参考 CRM 仪表盘设计，包含：
-   **顶部 Header**: 蓝色渐变背景，右侧显示 5 个 KPI 速览卡片（商机数量、待跟进客户、登记户数、待处理事项、线索进单户）
-   **数据面板区**: 7 个小型数据卡片（新增客户数、新增线索数、新增个人好友数...），带同比增长指示
-   **回访/待办事项**: Tab 切换（回访中/销售/SOP/其他），列表展示
-   **客户跟进**: 日历视图 + 待办列表

#### 2. Graph Explorer (图谱探索)
-   **中央画布**: Cytoscape.js 渲染知识图谱
-   **左侧筛选栏**: 按节点类型（人/公司/产品）过滤
-   **右侧详情面板**: 点击节点显示属性卡片

#### 3. AI 助手 (悬浮按钮)
-   **位置**: 右下角固定悬浮，绿色圆形按钮 + AI 图标
-   **点击展开**: 弹出对话窗口，支持自然语言查询
-   **功能提示**: "您可以询问销售业绩分析、或向客户咨询模型..."

---

## 实施步骤 (Execution Steps)

### Phase 1: Database & Backend Setup
-   [ ] 创建 `init_db.py` 脚本，从 CSV 导入数据到 SQLite
-   [ ] 编写 `server_api.py`，集成 SQLite + `graph_tools.py`
-   [ ] 配置 CORS 中间件 (`CORSMiddleware`)
-   [ ] 实现三个核心 API 端点
-   [ ] 验证：`curl http://localhost:8000/api/stats/dashboard` 返回 JSON

### Phase 2: Frontend Setup
-   [ ] 使用 `npm create vite@latest web_ui -- --template react-ts` 初始化
-   [ ] 安装依赖：`npm install axios echarts echarts-for-react cytoscape react-cytoscapejs antd @ant-design/icons`
-   [ ] 配置 `vite.config.ts` 代理 (解决开发时跨域)
-   [ ] 创建 Ant Design Pro Layout 基础框架

### Phase 3: UI Implementation (CRM 风格)
-   [ ] 开发 `AppLayout` 组件 (Header + Sider + Content)
-   [ ] 开发 `Dashboard` 页面 (KPI 卡片 + 数据面板 + 回访待办)
-   [ ] 开发 `GraphExplorer` 页面 (Cytoscape 布局)
-   [ ] 开发 `AIAssistant` 悬浮组件 (右下角 + 对话窗口)

### Phase 4: Integration & Test
-   [ ] 联调前后端接口
-   [ ] 验收标准：
    -   Dashboard 数据正确展示，UI 符合 CRM 风格
    -   图谱节点可点击、可筛选
    -   AI 助手悬浮按钮可展开对话

---

## 交付物 (Deliverables)
-   Python 后端与数据处理脚本
-   React 前端项目源码
-   `README.md`: 一键启动指南（含 `uvicorn` + `npm run dev` 命令）
