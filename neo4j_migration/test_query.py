from neo4j import GraphDatabase

d = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password123'))
s = d.session()

# 直接测试 GraphRAG 中的查询
keyword = "医疗"
print(f"测试关键词: {keyword}")

result = s.run("""
    MATCH (n)
    WHERE n.name CONTAINS $keyword OR n.phone CONTAINS $keyword
    RETURN 
        coalesce(n.name, n.phone) AS id,
        labels(n)[0] AS type,
        properties(n) AS props
    LIMIT 15
""", keyword=keyword)

records = list(result)
print(f"找到 {len(records)} 条记录:")
for r in records:
    print(f"  - {r['type']}: {r['id']}")

s.close()
d.close()
