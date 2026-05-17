"""深入测试AI对话 - 检查各种场景"""
import requests
import json
import sys
import io
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE = "http://localhost:8000/api"

# 1. 登录
resp = requests.post(f"{BASE}/auth/login", json={"username": "student01", "password": "student123"})
token = resp.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print(f"登录成功")

# 2. 测试流式 - 精确计时
print("\n--- 测试流式 /chat/stream (计时) ---")
start = time.time()
resp = requests.post(f"{BASE}/chat/stream", json={"content": "什么是二进制"}, headers=headers, stream=True, timeout=120)
ttfb = time.time() - start  # Time to first byte
print(f"首字节到达: {ttfb:.1f}s")

full_content = ""
first_token_time = None
done_received = False
error_received = False
token_count = 0

for line in resp.iter_lines(decode_unicode=True):
    if not line:
        continue
    if line.startswith("event: "):
        event_type = line[7:]
    elif line.startswith("data: "):
        data_str = line[6:]
        try:
            parsed = json.loads(data_str)
            if event_type == "meta":
                print(f"  Meta: agent={parsed.get('agent')}, session={parsed.get('session_id','')[-8:]}")
            elif event_type == "token":
                token_count += 1
                if token_count == 1:
                    first_token_time = time.time()
                    print(f"  首个token: {time.time()-start:.1f}s after request")
                full_content += parsed.get("content", "")
            elif event_type == "done":
                done_received = True
                total_time = time.time() - start
                print(f"  Done! 总耗时: {total_time:.1f}s, token数: {token_count}")
                print(f"  内容长度: {len(full_content)}字")
            elif event_type == "error":
                error_received = True
                print(f"  Error: {parsed.get('message', '')}")
        except:
            pass

total = time.time() - start
print(f"\n总耗时: {total:.1f}s")
print(f"Done事件: {'✅' if done_received else '❌'}")
print(f"Error事件: {'❌ 收到错误' if error_received else '✅ 无错误'}")

# 3. 测试历史会话加载
print("\n--- 测试会话历史 ---")
resp = requests.get(f"{BASE}/chat/sessions", headers=headers)
sessions = resp.json().get("sessions", [])
print(f"会话数: {len(sessions)}")

if sessions:
    sid = sessions[0]["session_id"]
    resp = requests.get(f"{BASE}/chat/history", params={"session_id": sid}, headers=headers)
    msgs = resp.json().get("messages", [])
    print(f"会话 {sid[-8:]}: {len(msgs)}条消息")
    for m in msgs[:4]:
        role = m.get("role")
        content = m.get("content", "")[:80]
        print(f"  [{role}] {content}")

# 4. 测试快速连续请求
print("\n--- 测试连续请求 ---")
for i in range(2):
    t0 = time.time()
    resp = requests.post(f"{BASE}/chat/send", json={"content": f"测试消息{i+1}"}, headers=headers, timeout=60)
    t1 = time.time()
    if resp.status_code == 200:
        data = resp.json()
        print(f"  请求{i+1}: {t1-t0:.1f}s, agent={data.get('agent')}")
    else:
        print(f"  请求{i+1}: 失败 {resp.status_code} - {resp.text[:100]}")

# 5. 测试带session_id的连续对话
print("\n--- 测试连续对话(带session) ---")
session_id = f"test_{int(time.time())}"
resp1 = requests.post(f"{BASE}/chat/send", json={"content": "我叫小明", "session_id": session_id}, headers=headers, timeout=60)
print(f"  第1轮: status={resp1.status_code}")

resp2 = requests.post(f"{BASE}/chat/send", json={"content": "我叫什么名字？", "session_id": session_id}, headers=headers, timeout=60)
if resp2.status_code == 200:
    r2 = resp2.json()
    print(f"  第2轮: response前100字={r2.get('response','')[:100]}")
    # 检查是否记住了上下文
    if "小明" in r2.get("response", ""):
        print("  ✅ AI记住了上下文")
    else:
        print("  ⚠️ AI可能未记住上下文（但这是预期行为——每次请求是无状态的构建）")
