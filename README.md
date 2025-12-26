# 商机知识图谱与 Agent 分析系统

## 快速启动

### 1. 初始化数据库（仅首次）
```bash
cd knowledge_graph_agent
python init_db.py
```

### 2. 启动后端服务
```bash
python -m uvicorn server_api:app --port 8000
```

### 3. 启动前端服务
```bash
cd web_ui
npm install  # 仅首次
npm run dev
```

### 4. 访问系统
- **前端**: http://localhost:3000
- **API 文档**: http://localhost:8000/docs

---

## 功能说明

| 功能 | 说明 |
|------|------|
| 仪表盘 | 商机总数、金额、阶段分布、行业分布、销售排名 |
| 图谱探索 | 可视化公司-联系人-产品关系网络 |
| AI 助手 | 支持"查看销售业绩"、"推荐相似公司"等查询 |

## AI 助手支持的查询

- `查看销售业绩` - 查询销售 Top5
- `推荐与XX公司相似的客户` - 行业相似推荐
- `查看XX公司的画像` - 公司详情
- `查找A公司和B公司的关联` - 共同联系人

---

## 技术栈
- **后端**: FastAPI + SQLite + NetworkX
- **前端**: React + Vite + Ant Design + ECharts
