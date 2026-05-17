"""测试 Ollama 原始流式响应"""
import asyncio
import sys
import io
import time
import json
import httpx

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


async def test():
    t0 = time.time()
    print('=== Ollama Raw Stream ===')
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream('POST', 'http://localhost:11434/api/chat', json={
            'model': 'qwen3.5:latest',
            'messages': [{'role': 'user', 'content': 'Say hi in one word'}],
            'stream': True,
        }) as resp:
            line_count = 0
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                line_count += 1
                if line_count <= 20:
                    data = json.loads(line)
                    msg = data.get('message', {})
                    content = msg.get('content', '')
                    thinking = msg.get('thinking', '')
                    done = data.get('done', False)
                    print(f'  [{line_count}] content={repr(content[:80])}, thinking_len={len(thinking)}, done={done}')
                elif line_count == 21:
                    print('  ... (truncated)')
    t1 = time.time()
    print(f'  Total: {t1-t0:.1f}s, lines: {line_count}')


asyncio.run(test())
