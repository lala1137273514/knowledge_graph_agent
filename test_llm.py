"""测试 LLM API 连通性"""
import httpx
import asyncio
import json

API_KEY = "sk-IAUJd9KeQUEnMuT9699446A6F4Da47149925Ed2f4a194cE8"
BASE_URL = "https://api.gpt.ge"

async def test_llm():
    url = f"{BASE_URL}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "你好"}],
        "max_tokens": 50
    }
    
    print(f"请求 URL: {url}")
    print(f"请求体: {json.dumps(payload, ensure_ascii=False)}")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            print(f"\n状态码: {response.status_code}")
            print(f"响应: {response.text[:1000]}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"\n✓ LLM 响应成功: {data['choices'][0]['message']['content']}")
            else:
                print(f"\n✗ API 错误: {response.text}")
    except Exception as e:
        print(f"\n✗ 请求异常: {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(test_llm())
