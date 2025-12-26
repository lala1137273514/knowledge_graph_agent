"""
SQLite 数据库初始化脚本
从 CSV 导入商机数据到 SQLite
"""
import sqlite3
import pandas as pd
import os

# 路径配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(os.path.dirname(BASE_DIR), "商机数据_20251225_151551.csv")
DB_FILE = os.path.join(BASE_DIR, "db", "opportunities.db")


def init_database():
    """初始化数据库，创建表结构"""
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 创建商机表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS opportunities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            opportunity_name TEXT,
            company_name TEXT,
            amount REAL DEFAULT 0,
            stage TEXT,
            owner TEXT,
            created_time TEXT,
            industry TEXT,
            products TEXT,
            contact_phone TEXT,
            contact_wechat1 TEXT,
            contact_wechat2 TEXT
        )
    ''')
    
    # 创建索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_company ON opportunities(company_name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_owner ON opportunities(owner)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_stage ON opportunities(stage)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_industry ON opportunities(industry)')
    
    conn.commit()
    conn.close()
    print("✓ 数据库表结构创建完成")


def import_csv_data():
    """从 CSV 导入数据"""
    if not os.path.exists(CSV_FILE):
        print(f"✗ CSV 文件不存在: {CSV_FILE}")
        return
    
    # 读取 CSV
    df = pd.read_csv(CSV_FILE, encoding='utf-8')
    print(f"✓ 读取 CSV: {len(df)} 条记录")
    
    # 列名映射
    column_mapping = {
        '商机名称': 'opportunity_name',
        '公司名称': 'company_name',
        '商机金额': 'amount',
        '商机阶段': 'stage',
        '负责人': 'owner',
        '创建时间': 'created_time',
        '行业子类': 'industry',
        '商机产品': 'products',
        '联系人①手机号': 'contact_phone',
        '联系人①微信号': 'contact_wechat1',
        '联系人②微信号': 'contact_wechat2'
    }
    df = df.rename(columns=column_mapping)
    
    # 清洗数据
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)
    df = df.fillna('')
    
    # 写入数据库
    conn = sqlite3.connect(DB_FILE)
    df.to_sql('opportunities', conn, if_exists='replace', index=False)
    conn.close()
    print(f"✓ 数据导入完成: {len(df)} 条商机记录")


def get_stats():
    """获取统计信息（测试用）"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM opportunities")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(amount) FROM opportunities")
    total_amount = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT stage, COUNT(*) FROM opportunities GROUP BY stage ORDER BY COUNT(*) DESC LIMIT 5")
    stages = cursor.fetchall()
    
    cursor.execute("SELECT owner, SUM(amount) as total FROM opportunities GROUP BY owner ORDER BY total DESC LIMIT 10")
    top_sales = cursor.fetchall()
    
    conn.close()
    
    print(f"\n=== 数据统计 ===")
    print(f"总商机数: {total}")
    print(f"总金额: ¥{total_amount:,.2f}")
    print(f"\n阶段分布: {stages}")
    print(f"\n销售 Top10: {top_sales}")


if __name__ == "__main__":
    print("=== 初始化 SQLite 数据库 ===")
    init_database()
    import_csv_data()
    get_stats()
