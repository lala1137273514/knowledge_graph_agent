"""
Neo4j 数据库连接配置

这个文件管理所有 Neo4j 相关的配置，便于统一修改
"""
import os

# ==================== 连接配置 ====================
# Neo4j Bolt 协议地址 (Python 程序连接用)
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")

# 用户名 (Neo4j 默认用户名是 neo4j)
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")

# 密码 (与 docker-compose.yml 中的 NEO4J_AUTH 保持一致)
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password123")

# 数据库名称 (Neo4j 5.x 默认为 neo4j)
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")


# ==================== 连接池配置 ====================
# 最大连接数
MAX_CONNECTION_POOL_SIZE = 50

# 连接超时时间 (秒)
CONNECTION_TIMEOUT = 30


# ==================== 常用 Cypher 查询模板 ====================
# 这些是预定义的查询语句，方便在代码中复用

CYPHER_TEMPLATES = {
    # 搜索公司 (模糊匹配)
    "search_company": """
        MATCH (c:Company)
        WHERE c.name CONTAINS $keyword
        RETURN c.name AS name, c.industry AS industry
        LIMIT 10
    """,
    
    # 获取公司画像
    "company_profile": """
        MATCH (c:Company {name: $company_name})
        OPTIONAL MATCH (c)<-[r:MANAGES]-(p:Person)
        OPTIONAL MATCH (c)<-[:WORKS_FOR]-(contact:Contact)
        OPTIONAL MATCH (c)-[:INTERESTED_IN]->(prod:Product)
        OPTIONAL MATCH (c)-[:BELONGS_TO]->(ind:Industry)
        RETURN c.name AS company,
               c.industry AS industry,
               collect(DISTINCT {name: p.name, amount: r.amount, stage: r.stage}) AS sales,
               collect(DISTINCT contact.phone) AS contacts,
               collect(DISTINCT prod.name) AS products,
               ind.name AS industry_node
    """,
    
    # 查找共同联系人
    "common_contacts": """
        MATCH (c1:Company {name: $company_a})<-[:WORKS_FOR]-(contact:Contact)-[:WORKS_FOR]->(c2:Company {name: $company_b})
        RETURN contact.phone AS phone
    """,
    
    # 销售业绩分析
    "sales_performance": """
        MATCH (p:Person {name: $sales_name})-[r:MANAGES]->(c:Company)
        RETURN p.name AS sales_name,
               count(c) AS company_count,
               sum(r.amount) AS total_amount,
               collect({company: c.name, amount: r.amount, stage: r.stage}) AS details
    """,
    
    # 同行业公司推荐
    "similar_companies": """
        MATCH (c:Company {name: $company_name})-[:BELONGS_TO]->(ind:Industry)<-[:BELONGS_TO]-(similar:Company)
        WHERE similar.name <> $company_name
        RETURN similar.name AS name, ind.name AS industry
        LIMIT $limit
    """,
    
    # 图谱可视化数据 (获取节点和边)
    "visualize_graph": """
        MATCH (n)
        WITH n LIMIT $node_limit
        OPTIONAL MATCH (n)-[r]->(m)
        RETURN 
            labels(n)[0] AS source_type, 
            n.name AS source_name,
            type(r) AS relation,
            labels(m)[0] AS target_type,
            m.name AS target_name
    """,
    
    # 统计信息
    "dashboard_stats": """
        MATCH (c:Company) 
        WITH count(c) AS company_count
        MATCH (p:Person) 
        WITH company_count, count(p) AS sales_count
        MATCH (prod:Product) 
        WITH company_count, sales_count, count(prod) AS product_count
        MATCH (ind:Industry) 
        RETURN company_count, sales_count, product_count, count(ind) AS industry_count
    """
}


# ==================== 辅助函数 ====================
def get_connection_params():
    """返回连接参数字典，用于 py2neo 或 neo4j-driver"""
    return {
        "uri": NEO4J_URI,
        "user": NEO4J_USER,
        "password": NEO4J_PASSWORD,
        "database": NEO4J_DATABASE
    }


def print_config():
    """打印当前配置（调试用，隐藏密码）"""
    print("=" * 40)
    print("Neo4j 配置信息:")
    print(f"  URI: {NEO4J_URI}")
    print(f"  User: {NEO4J_USER}")
    print(f"  Password: {'*' * len(NEO4J_PASSWORD)}")
    print(f"  Database: {NEO4J_DATABASE}")
    print("=" * 40)


if __name__ == "__main__":
    # 直接运行此文件可查看配置
    print_config()
