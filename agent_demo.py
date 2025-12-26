import graph_tools as tools
import json

def run_agent_turn(query, tool_func, *args):
    print(f"\n🐼 [User]: {query}")
    print(f"🤖 [Agent]: Calling tool `{tool_func.__name__}` with args {args}...")
    result = tool_func(*args)
    
    # Pretty print result
    if isinstance(result, dict):
        print(f"✅ [Result]:\n{json.dumps(result, ensure_ascii=False, indent=2)}")
    else:
        print(f"✅ [Result]: {result}")

def main():
    print("=== 商机 KNOWLEDGE GRAPH AGENT DEMO ===")
    
    # Scenario 1: Search Company
    run_agent_turn(
        "帮我查一下 '启航' 相关的公司",
        tools.search_company,
        "启航"
    )
    
    # Scenario 2: Company 360 Profile
    company_name = "启航（深圳）破产清算事务所有限公司"
    run_agent_turn(
        f"给我看下 '{company_name}' 的详细画像",
        tools.get_company_profile,
        company_name
    )
    
    # Scenario 3: Hidden Relations (Group Discovery)
    # Using the phone number found in audit: 18588936464
    # which connects "启航（深圳）..." and "广东澳誉律师事务所"
    company_a = "启航（深圳）破产清算事务所有限公司"
    company_b = "广东澳誉律师事务所"
    run_agent_turn(
        f"查一下 '{company_a}' 和 '{company_b}' 有没有关联关系？",
        tools.find_common_contacts,
        company_a,
        company_b
    )
    
    # Scenario 4: Trace Contact Path
    phone = "18588936464"
    run_agent_turn(
        f"这个手机号 '{phone}' 关联了哪些公司？",
        tools.trace_contact_path,
        phone
    )

    # Scenario 5: Recommendations
    run_agent_turn(
        f"基于 '{company_a}' 的行业，推荐一些相似客户",
        tools.recommend_similar_companies,
        company_a
    )
    
    # Scenario 6: Sales Performance
    sales_person = "杨文议"
    run_agent_turn(
        f"分析一下销售冠军 '{sales_person}' 的业绩",
        tools.analyze_sales_performance,
        sales_person
    )

if __name__ == "__main__":
    main()
