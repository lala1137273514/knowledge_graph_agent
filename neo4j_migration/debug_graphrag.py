import re
from neo4j import GraphDatabase

# 模拟新的关键词提取逻辑
query = "医疗类的公司有哪些"

stop_words = [
    "查看", "分析", "查一下", "帮我查", "请帮我", "能不能", "可不可以",
    "查找", "搜索", "找出", "列出", "告诉我", "显示", "查询",
    "怎么样", "如何", "什么", "哪些", "哪个", "哪里", "多少",
    "是什么", "有什么", "有哪些", "是哪些",
    "这个", "那个", "帮我", "请问", "告诉", "所有", "全部",
    "有关", "相关", "关于", "一下", "一些",
    "公司的", "的公司", "公司", "关系", "网络", "关联", 
    "图谱", "情况", "业绩", "信息", "详情", "资料", "数据",
    "类的", "类", "的", "有", "是"
]

clean_query = query
for sw in sorted(stop_words, key=len, reverse=True):
    clean_query = clean_query.replace(sw, " ")

print(f"原始查询: {query}")
print(f"移除停用词后: '{clean_query}'")

raw_entities = [w.strip() for w in re.findall(r'[\u4e00-\u9fa5]+', clean_query) if len(w.strip()) >= 2]
print(f"原始提取: {raw_entities}")

# 分词处理
entities = []
for entity in raw_entities:
    if len(entity) <= 4:
        entities.append(entity)
    else:
        entities.append(entity)
        for i in range(0, len(entity) - 1, 2):
            sub = entity[i:i+2]
            if sub not in entities:
                entities.append(sub)

print(f"最终关键词: {entities}")

# 检查数据库
d = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password123'))
s = d.session()

# 看一些公司名样例
r = list(s.run('MATCH (n:Company) RETURN n.name LIMIT 30'))
print(f'\n公司名样例:')
for x in r[:15]:
    print(f"  - {x['n.name']}")

# 搜索医疗相关
print(f'\n搜索 "医疗":')
r = list(s.run('MATCH (n:Company) WHERE n.name CONTAINS "医疗" RETURN n.name LIMIT 10'))
print([x["n.name"] for x in r])

print(f'\n搜索 "医":')
r = list(s.run('MATCH (n:Company) WHERE n.name CONTAINS "医" RETURN n.name LIMIT 10'))
print([x["n.name"] for x in r])

s.close()
d.close()
