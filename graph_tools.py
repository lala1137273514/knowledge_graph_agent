import networkx as nx
import os

GRAPH_FILE = r"c:\Users\11372\Desktop\商机2.0数据\knowledge_graph_agent\business_graph.graphml"

# Global Graph Cache
_G = None

def get_graph():
    global _G
    if _G is None:
        print(f"Loading Graph from {GRAPH_FILE}...")
        _G = nx.read_graphml(GRAPH_FILE)
    return _G

# --- Tools ---

def search_company(keyword: str):
    """
    Search for companies by keyword. Returns a list of node IDs.
    """
    G = get_graph()
    results = []
    for node, data in G.nodes(data=True):
        # Check type is Company and keyword matches
        # Note: In GraphML, custom attributes might need handling if not preserved perfectly, 
        # but NetworkX generally handles them well.
        if data.get('type') == 'Company' and keyword in node:
            results.append(node)
    
    return results[:10] # Limit to 10

def get_company_profile(company_name: str):
    """
    Get detailed profile of a company including connected people, products, and industry.
    """
    G = get_graph()
    if company_name not in G:
        return f"Company '{company_name}' not found."
    
    info = {"Name": company_name}
    
    # Check attributes
    node_attrs = G.nodes[company_name]
    info['Industry'] = node_attrs.get('industry', 'Unknown')
    
    # Check neighbors
    neighbors = {"Products": [], "Contacts": [], "Sales": []}
    
    # We need to check edge direction or types.
    # Graph is DiGraph.
    # Person -> Manages -> Company (In-edge to Company)
    # Contact -> Works_for -> Company (In-edge to Company)
    # Company -> Belongs_to -> Industry (Out-edge)
    # Company -> Interested_in -> Product (Out-edge)
    
    # In-edges (Who points to Company)
    for u, _, attr in G.in_edges(company_name, data=True):
        u_type = G.nodes[u].get('type')
        if u_type == 'Person':
            neighbors["Sales"].append(f"{u} (Stage: {attr.get('stage')}, Amount: {attr.get('amount')})")
        elif u_type == 'Contact':
            neighbors["Contacts"].append(u)
            
    # Out-edges (Company points to what)
    for _, v, attr in G.out_edges(company_name, data=True):
        v_type = G.nodes[v].get('type')
        if v_type == 'Product':
            neighbors["Products"].append(v)
        elif v_type == 'Industry':
            info['Industry'] = v # Overwrite with node if connected
            
    info.update(neighbors)
    return info

def find_common_contacts(company_a: str, company_b: str):
    """
    Check if two companies share any contacts (Hidden Relation).
    """
    G = get_graph()
    if company_a not in G or company_b not in G:
        return "One or both companies not found."
    
    # Contacts act as bridges: Company <- Contact -> Company
    # But direction is Contact -> Company. So we look for common predecessors.
    preds_a = set(G.predecessors(company_a))
    preds_b = set(G.predecessors(company_b))
    
    common = preds_a.intersection(preds_b)
    # Filter only Contact type nodes
    common_contacts = [n for n in common if G.nodes[n].get('type') == 'Contact']
    
    if common_contacts:
        return f"Found shared contacts between {company_a} and {company_b}: {common_contacts}"
    return "No direct shared contacts found."

def trace_contact_path(phone: str):
    """
    Given a phone number, find all companies linked to it.
    """
    G = get_graph()
    if phone not in G:
        return "Contact not found."
        
    companies = []
    # Contact -> Company
    for v in G.successors(phone):
        if G.nodes[v].get('type') == 'Company':
            companies.append(v)
            
    return f"Contact {phone} is linked to: {companies}"

def recommend_similar_companies(company_name: str):
    """
    Recommend potential customers based on Industry similarity.
    """
    G = get_graph()
    if company_name not in G:
        return "Company not found."
    
    # 1. Find Industry
    industry = None
    for v in G.successors(company_name):
        if G.nodes[v].get('type') == 'Industry':
            industry = v
            break
            
    if not industry:
        # Fallback to attribute
        industry = G.nodes[company_name].get('industry')
        
    if not industry or industry == '未知行业':
        return "Cannot recommend: Industry is unknown."
        
    # 2. Find other companies in this industry
    # Logic: Industry <- Belongs_To - Company
    # So look for predecessors of the Industry node
    # Note: If checking attribute, we iterate all nodes (slow). If using nodes, we use graph (fast).
    # Since builder adds Industry nodes, we can use predecessors.
    
    recommendations = []
    if industry in G:
        for u in G.predecessors(industry):
            if u != company_name and G.nodes[u].get('type') == 'Company':
                recommendations.append(u)
    
    # Simple formatting
    return f"Similar companies in '{industry}': {recommendations[:5]} (Total: {len(recommendations)})"

def analyze_sales_performance(sales_name: str):
    """
    Analyze summary stats for a sales person.
    """
    G = get_graph()
    if sales_name not in G:
        return "Sales person not found."
    
    total_amount = 0.0
    company_count = 0
    stages = {}
    
    # Person -> Company
    for _, v, attr in G.out_edges(sales_name, data=True):
        if G.nodes[v].get('type') == 'Company':
            company_count += 1
            amt = attr.get('amount', 0.0)
            total_amount += float(amt)
            
            stg = attr.get('stage', 'Unknown')
            stages[stg] = stages.get(stg, 0) + 1
            
    return {
        "Name": sales_name,
        "Total Companies": company_count,
        "Total Amount": f"{total_amount:,.2f}",
        "Stage Distribution": stages
    }
