"""
Neo4j 数据导入工具

功能：读取商机 CSV 数据，构建知识图谱并导入 Neo4j

使用方法：
    1. 确保 Neo4j 已启动 (docker-compose up -d)
    2. 运行: python neo4j_builder.py
"""
import pandas as pd
import os
from neo4j import GraphDatabase
from neo4j_config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE

# ==================== 配置 ====================
CSV_PATH = r"c:\Users\11372\Desktop\商机2.0数据\商机数据_20251225_151551.csv"


class Neo4jBuilder:
    """
    Neo4j 知识图谱构建器
    
    这个类负责：
    1. 连接 Neo4j 数据库
    2. 清洗 CSV 数据
    3. 创建节点（公司、销售、联系人、行业、产品）
    4. 创建关系（MANAGES, WORKS_FOR, BELONGS_TO, INTERESTED_IN）
    """
    
    def __init__(self, uri, user, password, database="neo4j"):
        """初始化数据库连接"""
        print(f"🔌 连接 Neo4j: {uri}")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.database = database
        
        # 测试连接
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run("RETURN 1 AS test")
                result.single()
            print("✅ Neo4j 连接成功!")
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            raise
    
    def close(self):
        """关闭数据库连接"""
        self.driver.close()
        print("🔌 Neo4j 连接已关闭")
    
    def clean_database(self):
        """
        清空数据库中的所有数据
        ⚠️ 危险操作，仅在初次导入时使用
        """
        print("⚠️ 正在清空数据库...")
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("✅ 数据库已清空")
    
    def create_constraints(self):
        """
        创建唯一约束和索引
        这可以加速查询并防止重复节点
        """
        print("📐 创建索引和约束...")
        
        constraints = [
            # 公司名称唯一
            "CREATE CONSTRAINT company_name IF NOT EXISTS FOR (c:Company) REQUIRE c.name IS UNIQUE",
            # 联系人手机号唯一
            "CREATE CONSTRAINT contact_phone IF NOT EXISTS FOR (ct:Contact) REQUIRE ct.phone IS UNIQUE",
            # 销售人员名称索引 (非唯一)
            "CREATE INDEX person_name IF NOT EXISTS FOR (p:Person) ON (p.name)",
            # 行业名称唯一
            "CREATE CONSTRAINT industry_name IF NOT EXISTS FOR (i:Industry) REQUIRE i.name IS UNIQUE",
            # 产品名称唯一
            "CREATE CONSTRAINT product_name IF NOT EXISTS FOR (pr:Product) REQUIRE pr.name IS UNIQUE",
        ]
        
        with self.driver.session(database=self.database) as session:
            for cypher in constraints:
                try:
                    session.run(cypher)
                except Exception as e:
                    # 某些约束可能已存在或不支持，忽略错误
                    print(f"  ⚡ {str(e)[:50]}...")
        
        print("✅ 索引和约束创建完成")
    
    def clean_and_load_data(self, csv_path):
        """
        加载并清洗 CSV 数据
        与原 builder.py 逻辑相同
        """
        print(f"📂 加载数据: {csv_path}")
        df = pd.read_csv(csv_path)
        print(f"   原始记录数: {len(df)}")
        
        # 1. 清洗公司名称
        df['公司名称'] = df['公司名称'].fillna('').astype(str).str.strip()
        
        # 2. 清洗手机号
        df['联系人①手机号'] = df['联系人①手机号'].astype(str).str.replace(r'\.0$', '', regex=True).replace('nan', '')
        
        # 3. 清洗行业
        def normalize_industry(row):
            ind = str(row['行业子类'])
            comp = str(row['公司名称'])
            
            if ind == 'nan' or ind.strip() == '':
                if '口腔' in comp or '牙' in comp: return '口腔科'
                if '整形' in comp or '医美' in comp or '美容' in comp: return '整形科'
                if '律' in comp or '法务' in comp: return '律师行业'
                if '教育' in comp or '培训' in comp: return '教育行业'
                if '眼科' in comp: return '眼科'
                return '未知行业'
            
            if '其他' in ind:
                parts = ind.split(':')
                if len(parts) > 1:
                    return parts[1].strip()
                return ind
                
            return ind
        
        df['行业_clean'] = df.apply(normalize_industry, axis=1)
        
        # 4. 清洗产品
        df['商机产品'] = df['商机产品'].fillna('').astype(str)
        
        # 5. 过滤无效记录
        df = df[df['公司名称'] != '']
        print(f"   有效记录数: {len(df)}")
        
        return df
    
    def import_data(self, df):
        """
        批量导入数据到 Neo4j
        
        使用 MERGE 确保不会创建重复节点
        """
        print("🚀 开始导入数据...")
        
        # 统计计数器
        stats = {
            "companies": 0,
            "persons": 0,
            "contacts": 0,
            "industries": 0,
            "products": 0,
            "relationships": 0
        }
        
        # 批量处理，提高效率
        batch_size = 100
        total = len(df)
        
        with self.driver.session(database=self.database) as session:
            for batch_start in range(0, total, batch_size):
                batch_end = min(batch_start + batch_size, total)
                batch = df.iloc[batch_start:batch_end]
                
                for _, row in batch.iterrows():
                    company_name = row['公司名称']
                    if not company_name:
                        continue
                    
                    person_name = str(row['负责人']).split('(')[0].strip()
                    phone = row['联系人①手机号'].strip()
                    industry = row['行业_clean']
                    products = [p.strip() for p in row['商机产品'].split('|') if p.strip()]
                    amount = float(row['商机金额']) if pd.notnull(row['商机金额']) else 0.0
                    stage = str(row['商机阶段']) if pd.notnull(row['商机阶段']) else ''
                    
                    # ===== 创建节点 =====
                    
                    # 1. 公司节点
                    session.run("""
                        MERGE (c:Company {name: $name})
                        SET c.industry = $industry
                    """, name=company_name, industry=industry)
                    stats["companies"] += 1
                    
                    # 2. 销售人员节点
                    if person_name and person_name != 'nan':
                        session.run("""
                            MERGE (p:Person {name: $name})
                            SET p.role = 'Sales'
                        """, name=person_name)
                        stats["persons"] += 1
                        
                        # 关系: Person -[MANAGES]-> Company
                        session.run("""
                            MATCH (p:Person {name: $person})
                            MATCH (c:Company {name: $company})
                            MERGE (p)-[r:MANAGES]->(c)
                            SET r.amount = $amount, r.stage = $stage
                        """, person=person_name, company=company_name, amount=amount, stage=stage)
                        stats["relationships"] += 1
                    
                    # 3. 联系人节点
                    if phone and len(phone) >= 7:
                        session.run("""
                            MERGE (ct:Contact {phone: $phone})
                        """, phone=phone)
                        stats["contacts"] += 1
                        
                        # 关系: Contact -[WORKS_FOR]-> Company
                        session.run("""
                            MATCH (ct:Contact {phone: $phone})
                            MATCH (c:Company {name: $company})
                            MERGE (ct)-[:WORKS_FOR]->(c)
                        """, phone=phone, company=company_name)
                        stats["relationships"] += 1
                    
                    # 4. 行业节点
                    if industry and industry != '未知行业':
                        session.run("""
                            MERGE (i:Industry {name: $name})
                        """, name=industry)
                        stats["industries"] += 1
                        
                        # 关系: Company -[BELONGS_TO]-> Industry
                        session.run("""
                            MATCH (c:Company {name: $company})
                            MATCH (i:Industry {name: $industry})
                            MERGE (c)-[:BELONGS_TO]->(i)
                        """, company=company_name, industry=industry)
                        stats["relationships"] += 1
                    
                    # 5. 产品节点
                    for prod in products:
                        session.run("""
                            MERGE (pr:Product {name: $name})
                        """, name=prod)
                        stats["products"] += 1
                        
                        # 关系: Company -[INTERESTED_IN]-> Product
                        session.run("""
                            MATCH (c:Company {name: $company})
                            MATCH (pr:Product {name: $product})
                            MERGE (c)-[:INTERESTED_IN]->(pr)
                        """, company=company_name, product=prod)
                        stats["relationships"] += 1
                
                # 打印进度
                progress = (batch_end / total) * 100
                print(f"   进度: {batch_end}/{total} ({progress:.1f}%)")
        
        print("\n📊 导入统计:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        return stats
    
    def verify_import(self):
        """验证导入结果"""
        print("\n🔍 验证导入结果...")
        
        with self.driver.session(database=self.database) as session:
            # 统计各类节点数量
            result = session.run("""
                MATCH (c:Company) WITH count(c) AS companies
                MATCH (p:Person) WITH companies, count(p) AS persons
                MATCH (ct:Contact) WITH companies, persons, count(ct) AS contacts
                MATCH (i:Industry) WITH companies, persons, contacts, count(i) AS industries
                MATCH (pr:Product) 
                RETURN companies, persons, contacts, industries, count(pr) AS products
            """)
            record = result.single()
            
            print("   节点统计:")
            print(f"   - Company: {record['companies']}")
            print(f"   - Person: {record['persons']}")
            print(f"   - Contact: {record['contacts']}")
            print(f"   - Industry: {record['industries']}")
            print(f"   - Product: {record['products']}")
            
            # 统计关系数量
            result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) AS rel_type, count(r) AS count
                ORDER BY count DESC
            """)
            
            print("   关系统计:")
            for record in result:
                print(f"   - {record['rel_type']}: {record['count']}")


def main():
    """主函数：执行完整的数据导入流程"""
    print("=" * 60)
    print("🚀 Neo4j 知识图谱导入工具")
    print("=" * 60)
    
    # 创建构建器实例
    builder = Neo4jBuilder(
        uri=NEO4J_URI,
        user=NEO4J_USER,
        password=NEO4J_PASSWORD,
        database=NEO4J_DATABASE
    )
    
    try:
        # 1. 清空旧数据（可选，首次运行建议启用）
        builder.clean_database()
        
        # 2. 创建索引和约束
        builder.create_constraints()
        
        # 3. 加载和清洗数据
        df = builder.clean_and_load_data(CSV_PATH)
        
        # 4. 导入数据
        builder.import_data(df)
        
        # 5. 验证结果
        builder.verify_import()
        
        print("\n" + "=" * 60)
        print("✅ 导入完成!")
        print(f"🌐 访问 Neo4j 浏览器: http://localhost:7474")
        print(f"   用户名: {NEO4J_USER}")
        print(f"   密码: {NEO4J_PASSWORD}")
        print("=" * 60)
        
    finally:
        builder.close()


if __name__ == "__main__":
    main()
