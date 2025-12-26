# Neo4j 迁移实施计划

## 📋 概述

将现有的 NetworkX 内存图谱迁移到 **Neo4j 图数据库**，实现生产级的知识图谱系统。

---

## 🎯 目标

| 目标 | 描述 |
|------|------|
| **持久化** | 数据存储在数据库中，重启不丢失 |
| **可扩展** | 支持百万级节点 |
| **查询能力** | 使用强大的 Cypher 查询语言 |
| **易维护** | 可视化管理界面 |

---

## 🏗️ 技术架构

```
┌──────────────────────────────────────────────────────────┐
│                     前端 (React)                          │
│         保持不变，API 返回格式兼容                          │
└────────────────────────┬─────────────────────────────────┘
                         │ HTTP API
┌────────────────────────┴─────────────────────────────────┐
│                  后端 (FastAPI)                           │
│  server_api.py 修改为调用 Neo4j 版工具                      │
└────────────────────────┬─────────────────────────────────┘
                         │ Bolt 协议 (7687端口)
┌────────────────────────┴─────────────────────────────────┐
│                    Neo4j 数据库                            │
│          Docker 容器运行，数据持久化                         │
│          管理界面: http://localhost:7474                   │
└──────────────────────────────────────────────────────────┘
```

---

## 📁 文件清单

| 文件 | 用途 | 状态 |
|------|------|------|
| `docker-compose.yml` | Neo4j 一键部署 | 待创建 |
| `neo4j_config.py` | 数据库连接配置 | 待创建 |
| `neo4j_builder.py` | 从 CSV 导入数据到 Neo4j | 待创建 |
| `neo4j_graph_tools.py` | Cypher 版图查询工具 | 待创建 |
| `server_api_neo4j.py` | 适配 Neo4j 的 API 版本 | 待创建 |
| `启动Neo4j.bat` | Windows 一键启动脚本 | 待创建 |
| `README.md` | 使用说明 | 待创建 |

---

## 🚀 实施步骤

### Phase 1: 环境准备
1. 创建 Docker Compose 配置
2. 创建数据库配置文件
3. 创建启动脚本

### Phase 2: 数据迁移
1. 创建 Neo4j 数据导入工具
2. 运行导入脚本，验证数据

### Phase 3: 功能适配
1. 改写图查询工具（Cypher 版本）
2. 修改 Server API 使用 Neo4j

### Phase 4: 测试验证
1. 测试所有 API 端点
2. 验证前端兼容性

---

## 📊 Neo4j 数据模型

### 节点类型 (Labels)
- `(:Company {name, industry})`
- `(:Person {name, role})`
- `(:Contact {phone})`
- `(:Industry {name})`
- `(:Product {name})`

### 关系类型 (Relationships)
- `(:Person)-[:MANAGES {amount, stage}]->(:Company)`
- `(:Contact)-[:WORKS_FOR]->(:Company)`
- `(:Company)-[:BELONGS_TO]->(:Industry)`
- `(:Company)-[:INTERESTED_IN]->(:Product)`

---

## 📝 Cypher 查询示例

```cypher
// 1. 搜索公司
MATCH (c:Company) WHERE c.name CONTAINS '科技' RETURN c LIMIT 10

// 2. 获取公司画像（含关联实体）
MATCH (c:Company {name: 'XX公司'})
OPTIONAL MATCH (c)<-[:MANAGES]-(p:Person)
OPTIONAL MATCH (c)<-[:WORKS_FOR]-(contact:Contact)
OPTIONAL MATCH (c)-[:INTERESTED_IN]->(prod:Product)
RETURN c, collect(p), collect(contact), collect(prod)

// 3. 查找两公司的共同联系人
MATCH (c1:Company {name: 'A公司'})<-[:WORKS_FOR]-(contact)-[:WORKS_FOR]->(c2:Company {name: 'B公司'})
RETURN contact

// 4. 销售业绩统计
MATCH (p:Person {name: '杨文议'})-[r:MANAGES]->(c:Company)
RETURN p.name, count(c) AS companies, sum(r.amount) AS total_amount
```

---

*创建时间: 2025-12-26*
