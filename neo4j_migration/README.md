# 商机知识图谱 - Neo4j 版本

## 📋 快速开始

### 前置要求

1. **安装 Docker Desktop**
   - 下载: https://www.docker.com/products/docker-desktop/
   - 安装后启动 Docker Desktop
   - 确保系统托盘有 🐳 图标

### 一键启动

```bash
# 1. 双击运行启动脚本
启动Neo4j.bat

# 2. 等待 Neo4j 就绪后，导入数据（首次运行）
python neo4j_builder.py

# 3. 启动 Neo4j 版 API 服务
python -m uvicorn server_api_neo4j:app --port 8001 --reload
```

> **注意**: Neo4j 版 API 服务运行在 **8001 端口**，与原版本（8000端口）可并行运行。

---

## 🌐 访问 Neo4j 浏览器

- **地址**: http://localhost:7474
- **用户名**: `neo4j`
- **密码**: `password123`

### 首次使用 Neo4j 浏览器

1. 打开浏览器访问 http://localhost:7474
2. 在登录界面输入用户名和密码
3. 连接成功后，可以在顶部输入框执行 Cypher 查询

### 常用 Cypher 查询示例

```cypher
// 查看所有节点类型和数量
MATCH (n) RETURN labels(n)[0] AS type, count(*) AS count ORDER BY count DESC

// 查看公司列表
MATCH (c:Company) RETURN c.name, c.industry LIMIT 20

// 查看销售业绩
MATCH (p:Person)-[r:MANAGES]->(c:Company)
RETURN p.name, count(c) AS customers, sum(r.amount) AS total
ORDER BY total DESC

// 可视化子图 (点击左侧图标)
MATCH (p:Person)-[r]->(c:Company) RETURN p, r, c LIMIT 50
```

---

## 📁 文件说明

| 文件 | 说明 |
|------|------|
| `docker-compose.yml` | Neo4j 容器配置 |
| `neo4j_config.py` | 数据库连接配置 |
| `neo4j_builder.py` | 数据导入工具 |
| `neo4j_graph_tools.py` | 图查询工具 |
| `启动Neo4j.bat` | 一键启动脚本 |

---

## 🔧 常见问题

### 1. Docker 未运行

**错误**: `❌ Docker 未运行`

**解决**: 
1. 打开 Docker Desktop 应用
2. 等待系统托盘出现 🐳 图标
3. 重新运行启动脚本

### 2. 端口被占用

**错误**: `port 7474 is already in use`

**解决**:
```bash
# 查找占用端口的进程
netstat -ano | findstr :7474

# 停止其他 Neo4j 实例
docker stop business_neo4j
docker rm business_neo4j
```

### 3. 连接失败

**错误**: `无法连接到 Neo4j`

**解决**:
1. 确认容器正在运行: `docker ps`
2. 等待更长时间 (Neo4j 首次启动较慢)
3. 查看日志: `docker logs business_neo4j`

### 4. 内存不足

**错误**: `OutOfMemoryError`

**解决**: 修改 `docker-compose.yml` 中的内存配置
```yaml
NEO4J_dbms_memory_heap_initial__size: 256m
NEO4J_dbms_memory_heap_max__size: 512m
```

---

## 📊 数据模型

### 节点 (Nodes)

| 标签 | 属性 | 说明 |
|------|------|------|
| `Company` | name, industry | 公司 |
| `Person` | name, role | 销售人员 |
| `Contact` | phone | 联系人 |
| `Industry` | name | 行业 |
| `Product` | name | 产品 |

### 关系 (Relationships)

| 类型 | 方向 | 属性 | 说明 |
|------|------|------|------|
| `MANAGES` | Person → Company | amount, stage | 负责 |
| `WORKS_FOR` | Contact → Company | - | 工作于 |
| `BELONGS_TO` | Company → Industry | - | 属于 |
| `INTERESTED_IN` | Company → Product | - | 感兴趣 |

---

## 🚀 与原版本对比

| 特性 | NetworkX 版本 | Neo4j 版本 |
|------|---------------|------------|
| 存储 | 内存 + GraphML 文件 | 持久化数据库 |
| 数据规模 | 适合 <10万节点 | 支持百万级 |
| 查询语言 | Python 代码 | Cypher (声明式) |
| 可视化 | 仅前端 Cytoscape | 内置 Neo4j Browser |
| 运维 | 无需 | 需要 Docker |

---

*创建时间: 2025-12-26*
