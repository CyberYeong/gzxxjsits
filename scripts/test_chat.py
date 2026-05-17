"""测试AI对话功能"""
import requests
import json
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE = "http://localhost:8000/api"

# 1. 登录
resp = requests.post(f"{BASE}/auth/login", json={"username": "student01", "password": "student123"})
print(f"登录状态: {resp.status_code}")
if resp.status_code != 200:
    print(f"登录失败: {resp.text}")
    sys.exit(1)
token = resp.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print(f"Token: {token[:20]}...")

# 2. 测试非流式对话
print("\n--- 测试非流式 /chat/send ---")
resp = requests.post(f"{BASE}/chat/send", json={"content": "什么是二进制？"}, headers=headers)
print(f"状态: {resp.status_code}")
if resp.status_code == 200:
    data = resp.json()
    print(f"Agent: {data.get('agent')}")
    print(f"Session: {data.get('session_id')}")
    print(f"Response (前200字): {data.get('response', '')[:200]}")
else:
    print(f"错误: {resp.text[:500]}")

# 3. 测试流式对话
print("\n--- 测试流式 /chat/stream ---")
try:
    resp = requests.post(f"{BASE}/chat/stream", json={"content": "帮我解释什么是算法"}, headers=headers, stream=True, timeout=60)
    print(f"状态: {resp.status_code}")
    print(f"Content-Type: {resp.headers.get('content-type')}")
    
    if resp.status_code == 200:
        full_content = ""
        event_count = 0
        for line in resp.iter_lines(decode_unicode=True):
            if not line:
                continue
            event_count += 1
            if line.startswith("event: "):
                event_type = line[7:]
                print(f"  事件: {event_type}", end="")
            elif line.startswith("data: "):
                data_str = line[6:]
                try:
                    parsed = json.loads(data_str)
                    if "content" in parsed:
                        full_content += parsed["content"]
                    print(f" data keys: {list(parsed.keys())}")
                except:
                    print(f" raw: {data_str[:100]}")
            if event_count > 20:
                print("  ... (截断)")
                break
        
        print(f"\n流式内容(前200字): {full_content[:200]}")
    else:
        print(f"错误: {resp.text[:500]}")
except Exception as e:
    print(f"流式请求异常: {e}")

# 4. 测试获取历史
print("\n--- 测试 /chat/sessions ---")
resp = requests.get(f"{BASE}/chat/sessions", headers=headers)
print(f"状态: {resp.status_code}")
if resp.status_code == 200:
    sessions = resp.json().get("sessions", [])
    print(f"会话数: {len(sessions)}")
    for s in sessions[:3]:
        print(f"  {s.get('session_id', '?')[-8:]}: {s.get('msg_count', 0)}条")
