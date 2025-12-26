"""
Neo4j 图查询工具集

功能：替代原有的 graph_tools.py，使用 Cypher 查询 Neo4j
所有查询结果格式与原版本保持兼容，确保 API 无缝切换
"""
from neo4j import GraphDatabase
from typing import List, Dict, Any, Optional
from neo4j_config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE

# ==================== 数据库连接管理 ====================

class Neo4jConnection:
    """
    Neo4j 连接管理器 (单例模式)
    
    为什么用单例？
    - 避免每次查询都创建新连接（性能开销大）
    - 连接池自动管理
    """
    _instance = None
    _driver = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_driver(self):
        if self._driver is None:
            print(f"🔌 初始化 Neo4j 连接: {NEO4J_URI}")
            self._driver = GraphDatabase.driver(
                NEO4J_URI, 
                auth=(NEO4J_USER, NEO4J_PASSWORD)
            )
        return self._driver
    
    def close(self):
        if self._driver:
            self._driver.close()
            self._driver = None


def get_session():
    """获取数据库会话"""
    conn = Neo4jConnection()
    return conn.get_driver().session(database=NEO4J_DATABASE)


# ==================== 图查询工具函数 ====================

def search_company(keyword: str) -> List[str]:
    """
    搜索公司（模糊匹配）
    
    Args:
        keyword: 搜索关键词
    
    Returns:
        匹配的公司名称列表 (最多 10 条)
    
    示例:
        >>> search_company("科技")
        ["深圳XX科技", "北京YY科技", ...]
    """
    with get_session() as session:
        result = session.run("""
            MATCH (c:Company)
            WHERE c.name CONTAINS $keyword
            RETURN c.name AS name
            LIMIT 10
        """, keyword=keyword)
        
        return [record["name"] for record in result]


def get_company_profile(company_name: str) -> Dict[str, Any]:
    """
    获取公司完整画像
    
    包含：基本信息、负责销售、联系人、关联产品、同行业公司
    
    Args:
        company_name: 公司名称（支持模糊匹配）
    
    Returns:
        公司画像字典
    """
    with get_session() as session:
        # 首先尝试精确匹配
        result = session.run("""
            MATCH (c:Company)
            WHERE c.name = $name OR c.name CONTAINS $name
            RETURN c.name AS name, c.industry AS industry
            LIMIT 1
        """, name=company_name)
        
        record = result.single()
        if not record:
            return {"error": f"未找到公司: {company_name}"}
        
        actual_name = record["name"]
        
        # 获取详细信息
        result = session.run("""
            MATCH (c:Company {name: $name})
            OPTIONAL MATCH (c)<-[r:MANAGES]-(p:Person)
            OPTIONAL MATCH (c)<-[:WORKS_FOR]-(contact:Contact)
            OPTIONAL MATCH (c)-[:INTERESTED_IN]->(prod:Product)
            OPTIONAL MATCH (c)-[:BELONGS_TO]->(ind:Industry)
            RETURN c.name AS company,
                   c.industry AS industry,
                   collect(DISTINCT {
                       name: p.name, 
                       amount: r.amount, 
                       stage: r.stage
                   }) AS sales,
                   collect(DISTINCT contact.phone) AS contacts,
                   collect(DISTINCT prod.name) AS products,
                   ind.name AS industry_node
        """, name=actual_name)
        
        record = result.single()
        
        profile = {
            "Name": record["company"],
            "Industry": record["industry_node"] or record["industry"] or "未知",
            "Products": [p for p in record["products"] if p],
            "Contacts": [c for c in record["contacts"] if c],
            "Sales": []
        }
        
        # 处理销售信息
        for s in record["sales"]:
            if s["name"]:
                profile["Sales"].append(
                    f"{s['name']} (Stage: {s['stage']}, Amount: {s['amount']})"
                )
        
        # 获取同行业公司
        if profile["Industry"] != "未知":
            similar_result = session.run("""
                MATCH (c:Company {name: $name})-[:BELONGS_TO]->(i:Industry)<-[:BELONGS_TO]-(other:Company)
                WHERE other.name <> $name
                RETURN other.name AS name
                LIMIT 5
            """, name=actual_name)
            profile["SimilarCompanies"] = [r["name"] for r in similar_result]
        
        return profile


def find_common_contacts(company_a: str, company_b: str) -> str:
    """
    查找两个公司的共同联系人
    
    这是发现隐藏关系的关键功能
    
    Args:
        company_a: 公司 A 名称
        company_b: 公司 B 名称
    
    Returns:
        描述共同联系人的字符串
    """
    with get_session() as session:
        # 检查公司是否存在
        check_result = session.run("""
            OPTIONAL MATCH (a:Company) WHERE a.name CONTAINS $a
            OPTIONAL MATCH (b:Company) WHERE b.name CONTAINS $b
            RETURN a.name AS company_a, b.name AS company_b
        """, a=company_a, b=company_b)
        
        check = check_result.single()
        if not check["company_a"]:
            return f"公司 '{company_a}' 不存在"
        if not check["company_b"]:
            return f"公司 '{company_b}' 不存在"
        
        actual_a = check["company_a"]
        actual_b = check["company_b"]
        
        # 查找共同联系人
        result = session.run("""
            MATCH (c1:Company {name: $a})<-[:WORKS_FOR]-(contact:Contact)-[:WORKS_FOR]->(c2:Company {name: $b})
            RETURN contact.phone AS phone
        """, a=actual_a, b=actual_b)
        
        contacts = [r["phone"] for r in result]
        
        if contacts:
            return f"发现 {actual_a} 和 {actual_b} 的共同联系人: {contacts}"
        else:
            return f"{actual_a} 和 {actual_b} 没有直接的共同联系人"


def recommend_similar_companies(company_name: str, limit: int = 5) -> str:
    """
    推荐同行业的类似公司
    
    Args:
        company_name: 参考公司名称
        limit: 返回数量
    
    Returns:
        推荐结果描述
    """
    with get_session() as session:
        # 获取公司所属行业
        result = session.run("""
            MATCH (c:Company)-[:BELONGS_TO]->(i:Industry)
            WHERE c.name CONTAINS $name
            RETURN c.name AS company, i.name AS industry
            LIMIT 1
        """, name=company_name)
        
        record = result.single()
        if not record:
            return f"公司 '{company_name}' 不存在或没有行业信息"
        
        actual_name = record["company"]
        industry = record["industry"]
        
        # 查找同行业公司
        result = session.run("""
            MATCH (i:Industry {name: $industry})<-[:BELONGS_TO]-(c:Company)
            WHERE c.name <> $company
            RETURN c.name AS name
            LIMIT $limit
        """, industry=industry, company=actual_name, limit=limit)
        
        similar = [r["name"] for r in result]
        
        return f"'{industry}' 行业的相似公司: {similar} (共 {len(similar)} 个)"


def analyze_sales_performance(sales_name: str) -> Dict[str, Any]:
    """
    分析销售人员业绩
    
    Args:
        sales_name: 销售人员姓名
    
    Returns:
        业绩统计字典，包含客户数、总金额、阶段分布
    """
    with get_session() as session:
        # 模糊匹配销售人员
        result = session.run("""
            MATCH (p:Person)
            WHERE p.name CONTAINS $name
            RETURN p.name AS name
            LIMIT 1
        """, name=sales_name)
        
        record = result.single()
        if not record:
            return {"error": f"未找到销售人员: {sales_name}"}
        
        actual_name = record["name"]
        
        # 获取业绩统计
        result = session.run("""
            MATCH (p:Person {name: $name})-[r:MANAGES]->(c:Company)
            RETURN 
                p.name AS name,
                count(c) AS company_count,
                sum(r.amount) AS total_amount,
                collect({stage: r.stage, amount: r.amount}) AS details
        """, name=actual_name)
        
        record = result.single()
        
        # 统计阶段分布
        stage_distribution = {}
        for detail in record["details"]:
            stage = detail["stage"] or "未知"
            stage_distribution[stage] = stage_distribution.get(stage, 0) + 1
        
        return {
            "Name": record["name"],
            "Total Companies": record["company_count"],
            "Total Amount": f"{record['total_amount']:,.2f}",
            "Stage Distribution": stage_distribution
        }


def trace_contact_path(phone: str) -> str:
    """
    追踪联系人关联的所有公司
    
    Args:
        phone: 手机号
    
    Returns:
        关联公司描述
    """
    with get_session() as session:
        result = session.run("""
            MATCH (ct:Contact {phone: $phone})-[:WORKS_FOR]->(c:Company)
            RETURN c.name AS company
        """, phone=phone)
        
        companies = [r["company"] for r in result]
        
        if companies:
            return f"联系人 {phone} 关联的公司: {companies}"
        else:
            return f"未找到联系人 {phone} 或该联系人没有关联公司"


def get_graph_visualization(node_limit: int = 200) -> Dict[str, List]:
    """
    获取图谱可视化数据（Cytoscape.js 格式）
    
    优化策略：以关系为中心获取连通子图，避免孤立节点
    
    Args:
        node_limit: 最大节点数量
    
    Returns:
        包含 nodes 和 edges 的字典
    """
    with get_session() as session:
        # 以关系为中心查询，确保返回连通子图
        # 优先获取 Sales -> Company 核心关系，再扩展到 Industry/Product
        result = session.run("""
            // 1. 获取销售-公司核心关系
            MATCH (p:Person)-[r:MANAGES]->(c:Company)
            WITH p, r, c
            LIMIT $edge_limit
            
            // 2. 扩展获取公司的行业和产品
            OPTIONAL MATCH (c)-[r2:BELONGS_TO]->(i:Industry)
            OPTIONAL MATCH (c)-[r3:INTERESTED_IN]->(prod:Product)
            
            // 3. 收集所有节点和边
            WITH collect(DISTINCT {
                source: p.name, 
                target: c.name, 
                relation: 'MANAGES',
                source_type: 'Person',
                target_type: 'Company'
            }) AS edges1,
            collect(DISTINCT CASE WHEN i IS NOT NULL THEN {
                source: c.name, 
                target: i.name, 
                relation: 'BELONGS_TO',
                source_type: 'Company',
                target_type: 'Industry'
            } END) AS edges2,
            collect(DISTINCT CASE WHEN prod IS NOT NULL THEN {
                source: c.name, 
                target: prod.name, 
                relation: 'INTERESTED_IN',
                source_type: 'Company',
                target_type: 'Product'
            } END) AS edges3
            
            RETURN edges1 + edges2 + edges3 AS all_edges
        """, edge_limit=node_limit // 2)
        
        record = result.single()
        all_edges = record["all_edges"] if record else []
        
        # 构建节点和边
        nodes = []
        node_ids = set()
        edges = []
        
        for edge in all_edges:
            if edge is None:
                continue
                
            source_id = edge["source"]
            target_id = edge["target"]
            
            # 添加源节点
            if source_id and source_id not in node_ids:
                nodes.append({
                    "data": {
                        "id": source_id,
                        "label": source_id[:20] + "..." if len(str(source_id)) > 20 else source_id,
                        "type": edge["source_type"]
                    }
                })
                node_ids.add(source_id)
            
            # 添加目标节点
            if target_id and target_id not in node_ids:
                nodes.append({
                    "data": {
                        "id": target_id,
                        "label": target_id[:20] + "..." if len(str(target_id)) > 20 else target_id,
                        "type": edge["target_type"]
                    }
                })
                node_ids.add(target_id)
            
            # 添加边
            if source_id and target_id:
                edges.append({
                    "data": {
                        "source": source_id,
                        "target": target_id,
                        "label": edge["relation"]
                    }
                })
        
        # 如果节点不够，补充一些联系人关系
        if len(nodes) < node_limit:
            remaining = node_limit - len(nodes)
            contact_result = session.run("""
                MATCH (ct:Contact)-[r:WORKS_FOR]->(c:Company)
                WHERE c.name IN $company_names
                RETURN ct.phone AS contact, c.name AS company
                LIMIT $limit
            """, company_names=list([n["data"]["id"] for n in nodes if n["data"]["type"] == "Company"])[:50], 
                 limit=remaining)
            
            for record in contact_result:
                contact_id = record["contact"]
                company_id = record["company"]
                
                if contact_id and contact_id not in node_ids:
                    nodes.append({
                        "data": {
                            "id": contact_id,
                            "label": contact_id,
                            "type": "Contact"
                        }
                    })
                    node_ids.add(contact_id)
                    
                    if company_id in node_ids:
                        edges.append({
                            "data": {
                                "source": contact_id,
                                "target": company_id,
                                "label": "WORKS_FOR"
                            }
                        })
        
        return {"nodes": nodes, "edges": edges}


def get_dashboard_stats() -> Dict[str, Any]:
    """
    获取仪表盘统计数据
    
    Returns:
        统计信息字典
    """
    with get_session() as session:
        # 节点统计
        result = session.run("""
            MATCH (c:Company) WITH count(c) AS companies
            MATCH (p:Person) WITH companies, count(p) AS persons
            MATCH (ct:Contact) WITH companies, persons, count(ct) AS contacts
            MATCH (i:Industry) WITH companies, persons, contacts, count(i) AS industries
            MATCH (pr:Product) 
            RETURN companies, persons, contacts, industries, count(pr) AS products
        """)
        
        record = result.single()
        
        stats = {
            "total_companies": record["companies"],
            "total_sales": record["persons"],
            "total_contacts": record["contacts"],
            "total_industries": record["industries"],
            "total_products": record["products"]
        }
        
        # 销售排行榜
        result = session.run("""
            MATCH (p:Person)-[r:MANAGES]->(c:Company)
            RETURN p.name AS name, sum(r.amount) AS amount, count(c) AS count
            ORDER BY amount DESC
            LIMIT 10
        """)
        
        stats["sales_ranking"] = [
            {"name": r["name"], "amount": r["amount"], "count": r["count"]}
            for r in result
        ]
        
        # 行业分布
        result = session.run("""
            MATCH (c:Company)-[:BELONGS_TO]->(i:Industry)
            RETURN i.name AS name, count(c) AS count
            ORDER BY count DESC
            LIMIT 5
        """)
        
        stats["top_industries"] = [
            {"name": r["name"], "count": r["count"]}
            for r in result
        ]
        
        return stats


def graph_rag_retrieve(query: str, entities: List[str] = None, max_hops: int = 2) -> Dict[str, Any]:
    """
    GraphRAG 检索工具 - 从知识图谱中检索相关子图并序列化为上下文
    
    工作流程：
    1. 从查询/实体中识别关键词
    2. 从 Neo4j 检索相关节点及其 1-2 跳邻居
    3. 将子图信息序列化为结构化的自然语言上下文
    
    Args:
        query: 用户原始问题
        entities: 已识别的实体列表（可选）
        max_hops: 最大跳数（默认 2 跳）
    
    Returns:
        包含图谱上下文和检索元数据的字典
    """
    with get_session() as session:
        # 1. 提取关键词（如果没有提供有效实体）
        # 处理 entities 为 None、空列表 [] 或空字符串的情况
        if not entities or (isinstance(entities, list) and len(entities) == 0):
            import re
            # 扩展的停用词列表
            stop_words = [
                # 动词短语
                "查看", "分析", "查一下", "帮我查", "请帮我", "能不能", "可不可以",
                "查找", "搜索", "找出", "列出", "告诉我", "显示", "查询",
                # 疑问词
                "怎么样", "如何", "什么", "哪些", "哪个", "哪里", "多少",
                "是什么", "有什么", "有哪些", "是哪些",
                # 代词/助词
                "这个", "那个", "帮我", "请问", "告诉", "所有", "全部",
                "有关", "相关", "关于", "一下", "一些",
                # 结构词
                "公司的", "的公司", "公司", "关系", "网络", "关联", 
                "图谱", "情况", "业绩", "信息", "详情", "资料", "数据",
                # 常见后缀
                "类的", "类", "的", "有", "是"
            ]
            
            # 从 query 中移除停用词
            clean_query = query
            for sw in sorted(stop_words, key=len, reverse=True):  # 先移除长的
                clean_query = clean_query.replace(sw, " ")
            
            # 提取剩余的中文词组（2 字符以上）
            raw_entities = [w.strip() for w in re.findall(r'[\u4e00-\u9fa5]+', clean_query) if len(w.strip()) >= 2]
            
            # 对于较长的词组，尝试简单分词（每 2-3 字符作为一个关键词）
            entities = []
            for entity in raw_entities:
                if len(entity) <= 4:
                    entities.append(entity)
                else:
                    # 长词组：保留原词 + 拆分成短词
                    entities.append(entity)
                    # 简单拆分：每 2 字符一个词
                    for i in range(0, len(entity) - 1, 2):
                        sub = entity[i:i+2]
                        if sub not in entities:
                            entities.append(sub)
        
        if not entities:
            return {
                "context": "未能从问题中提取到有效的实体信息。请提供具体的公司名或人名，例如：'查看创迹无限的关系网络'",
                "entities_found": [],
                "subgraph_nodes": 0,
                "subgraph_edges": 0
            }
        
        # 2. 从图谱中检索相关节点
        all_nodes = []
        all_relations = []
        entities_found = []
        
        print(f"[GraphRAG] 提取的关键词: {entities}")  # 调试日志
        
        for entity in entities[:5]:  # 最多处理 5 个实体
            # 搜索匹配的节点（增加 LIMIT 以支持类别查询）
            result = session.run("""
                MATCH (n)
                WHERE n.name CONTAINS $keyword OR n.phone CONTAINS $keyword
                RETURN 
                    coalesce(n.name, n.phone) AS id,
                    labels(n)[0] AS type,
                    properties(n) AS props
                LIMIT 15
            """, keyword=entity)
            
            for record in result:
                node_id = record["id"]
                node_type = record["type"]
                
                if node_id not in [n["id"] for n in all_nodes]:
                    all_nodes.append({
                        "id": node_id,
                        "type": node_type,
                        "props": dict(record["props"])
                    })
                    entities_found.append({"keyword": entity, "matched": node_id, "type": node_type})
        
        # 3. 获取关联关系（1-2 跳）
        if all_nodes:
            node_ids = [n["id"] for n in all_nodes]
            
            # 1 跳关系
            result = session.run("""
                UNWIND $node_ids AS node_id
                MATCH (n)-[r]-(m)
                WHERE coalesce(n.name, n.phone) = node_id
                RETURN 
                    coalesce(n.name, n.phone) AS source,
                    type(r) AS relation,
                    coalesce(m.name, m.phone) AS target,
                    labels(m)[0] AS target_type,
                    properties(r) AS rel_props
                LIMIT 50
            """, node_ids=node_ids)
            
            for record in result:
                # 添加目标节点
                target_id = record["target"]
                if target_id and target_id not in [n["id"] for n in all_nodes]:
                    all_nodes.append({
                        "id": target_id,
                        "type": record["target_type"],
                        "props": {}
                    })
                
                # 添加关系
                all_relations.append({
                    "source": record["source"],
                    "relation": record["relation"],
                    "target": target_id,
                    "props": dict(record["rel_props"]) if record["rel_props"] else {}
                })
        
        # 4. 序列化为自然语言上下文
        context_parts = []
        
        # 节点描述
        if all_nodes:
            context_parts.append("### 相关实体")
            type_groups = {}
            for node in all_nodes:
                node_type = node["type"]
                if node_type not in type_groups:
                    type_groups[node_type] = []
                type_groups[node_type].append(node)
            
            type_names = {
                "Company": "公司", "Person": "销售人员", 
                "Contact": "联系人", "Industry": "行业", "Product": "产品"
            }
            
            for node_type, nodes in type_groups.items():
                type_label = type_names.get(node_type, node_type)
                node_list = [n["id"] for n in nodes[:10]]
                context_parts.append(f"- **{type_label}** ({len(nodes)}个): {', '.join(node_list[:5])}" + 
                                    (f" 等" if len(nodes) > 5 else ""))
        
        # 关系描述
        if all_relations:
            context_parts.append("\n### 关键关系")
            relation_groups = {}
            for rel in all_relations:
                rel_type = rel["relation"]
                if rel_type not in relation_groups:
                    relation_groups[rel_type] = []
                relation_groups[rel_type].append(rel)
            
            relation_names = {
                "MANAGES": "负责", "WORKS_FOR": "工作于",
                "BELONGS_TO": "属于", "INTERESTED_IN": "感兴趣"
            }
            
            for rel_type, rels in relation_groups.items():
                rel_label = relation_names.get(rel_type, rel_type)
                # 取前 5 条示例
                examples = []
                for rel in rels[:5]:
                    example = f"{rel['source']} → {rel['target']}"
                    if rel["props"].get("amount"):
                        example += f" (金额: {rel['props']['amount']})"
                    if rel["props"].get("stage"):
                        example += f" (阶段: {rel['props']['stage']})"
                    examples.append(example)
                context_parts.append(f"- **{rel_label}** ({len(rels)}条): " + "; ".join(examples))
        
        # 5. 生成统计摘要
        context_parts.append(f"\n### 检索统计")
        context_parts.append(f"- 发现节点: {len(all_nodes)} 个")
        context_parts.append(f"- 发现关系: {len(all_relations)} 条")
        context_parts.append(f"- 匹配实体: {len(entities_found)} 个")
        
        context = "\n".join(context_parts) if context_parts else "未检索到相关图谱信息。"
        
        return {
            "context": context,
            "entities_found": entities_found,
            "subgraph_nodes": len(all_nodes),
            "subgraph_edges": len(all_relations),
            "raw_nodes": all_nodes[:20],  # 只返回前 20 个节点的原始数据
            "raw_relations": all_relations[:30]  # 只返回前 30 条关系的原始数据
        }


# ==================== 测试入口 ====================

if __name__ == "__main__":
    print("🧪 测试 Neo4j 图查询工具")
    print("=" * 50)
    
    # 测试搜索
    print("\n1. 搜索公司 '科技':")
    companies = search_company("科技")
    print(f"   结果: {companies[:3]}...")
    
    # 测试公司画像
    if companies:
        print(f"\n2. 获取公司画像 '{companies[0]}':")
        profile = get_company_profile(companies[0])
        print(f"   结果: {profile}")
    
    # 测试统计
    print("\n3. 仪表盘统计:")
    stats = get_dashboard_stats()
    print(f"   公司数: {stats.get('total_companies')}")
    print(f"   销售数: {stats.get('total_sales')}")
    
    print("\n✅ 测试完成!")
