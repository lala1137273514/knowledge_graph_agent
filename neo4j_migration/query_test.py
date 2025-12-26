from neo4j import GraphDatabase

d = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password123'))
s = d.session()

# 搜索多鱼
r = list(s.run('MATCH (n:Company) WHERE n.name CONTAINS "多鱼" RETURN n.name LIMIT 10'))
print('搜索 "多鱼":', [x['n.name'] for x in r])

# 搜索莲池
r = list(s.run('MATCH (n:Company) WHERE n.name CONTAINS "莲池" RETURN n.name LIMIT 10'))
print('搜索 "莲池":', [x['n.name'] for x in r])

# 搜索图书馆
r = list(s.run('MATCH (n:Company) WHERE n.name CONTAINS "图书馆" RETURN n.name LIMIT 10'))
print('搜索 "图书馆":', [x['n.name'] for x in r])

s.close()
d.close()
