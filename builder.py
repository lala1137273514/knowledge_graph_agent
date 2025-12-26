import pandas as pd
import networkx as nx
import os
import re

# Logic configuration
CSV_PATH = r"c:\Users\11372\Desktop\商机2.0数据\商机数据_20251225_151551.csv"
OUTPUT_DIR = r"c:\Users\11372\Desktop\商机2.0数据\knowledge_graph_agent"
GRAPH_FILE = os.path.join(OUTPUT_DIR, "business_graph.graphml")

def clean_and_load_data(file_path):
    print("Loading and cleaning data...")
    df = pd.read_csv(file_path)
    
    # 1. Clean Company Name
    df['公司名称'] = df['公司名称'].fillna('').astype(str).str.strip()
    
    # 2. Clean Phone (as Contact ID)
    df['联系人①手机号'] = df['联系人①手机号'].astype(str).str.replace(r'\.0$', '', regex=True).replace('nan', '')
    
    # 3. Clean Industry (Auto-fill based on keywords)
    def normalize_industry(row):
        ind = str(row['行业子类'])
        comp = str(row['公司名称'])
        
        if ind == 'nan' or ind.strip() == '':
            # Keyword matching for missing industries
            if '口腔' in comp or '牙' in comp: return '口腔科'
            if '整形' in comp or '医美' in comp or '美容' in comp: return '整形科'
            if '律' in comp or '法务' in comp: return '律师行业'
            if '教育' in comp or '培训' in comp: return '教育行业'
            if '眼科' in comp: return '眼科'
            return '未知行业'
        
        # Normalize "其他: xxx"
        if '其他' in ind:
            parts = ind.split(':')
            if len(parts) > 1:
                return parts[1].strip()
            return ind
            
        return ind

    df['行业_clean'] = df.apply(normalize_industry, axis=1)
    
    # 4. Clean Products
    df['商机产品'] = df['商机产品'].fillna('').astype(str)
    
    return df

def build_graph(df):
    print("Building Knowledge Graph...")
    G = nx.DiGraph()
    
    for idx, row in df.iterrows():
        # --- Entities ---
        company_name = row['公司名称']
        if not company_name: continue # Skip if no company name
        
        person_name = str(row['负责人']).split('(')[0] # Remove (已停用)
        phone = row['联系人①手机号']
        industry = row['行业_clean']
        products = row['商机产品'].split('|')
        
        # 1. Add Nodes
        G.add_node(company_name, type='Company', industry=industry)
        if person_name:
            G.add_node(person_name, type='Person', role='Sales')
        if phone and len(phone) >= 7:
            G.add_node(phone, type='Contact')
        if industry and industry != '未知行业':
            G.add_node(industry, type='Industry')
            
        for prod in products:
            if prod.strip():
                G.add_node(prod.strip(), type='Product')

        # --- Relations ---
        
        # Person -[MANAGES]-> Company
        if person_name:
            amount = row['商机金额']
            stage = row['商机阶段']
            # We can store edge attributes
            G.add_edge(person_name, company_name, relation='MANAGES', amount=float(amount) if pd.notnull(amount) else 0.0, stage=stage)
        
        # Contact -[WORKS_FOR]-> Company
        if phone and len(phone) >= 7:
            G.add_edge(phone, company_name, relation='WORKS_FOR')
            
        # Company -[BELONGS_TO]-> Industry
        if industry and industry != '未知行业':
            G.add_edge(company_name, industry, relation='BELONGS_TO')
            
        # Company -[INTERESTED_IN]-> Product
        for prod in products:
            if prod.strip():
                G.add_edge(company_name, prod.strip(), relation='INTERESTED_IN')

    print(f"Graph Built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return G

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    df = clean_and_load_data(CSV_PATH)
    G = build_graph(df)
    
    print(f"Saving graph to {GRAPH_FILE}...")
    nx.write_graphml(G, GRAPH_FILE)
    print("Done!")

if __name__ == "__main__":
    main()
