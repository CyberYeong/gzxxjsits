"""测试禁用 thinking"""
import asyncio
import sys
import io
import time
import json
import httpx

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


async def test_no_think():
    """测试在消息前加 /no_think"""
    t0 = time.time()
    print('=== /no_think in message ===')
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream('POST', 'http://localhost:11434/api/chat', json={
            'model': 'qwen3.5:latest',
            'messages': [{'role': 'user', 'content': '/no_think\nSay hi in one word'}],
            'stream': True,
        }) as resp:
            line_count = 0
            content_chunks = 0
            thinking_chunks = 0
            first_content_time = None
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                line_count += 1
                data = json.loads(line)
                msg = data.get('message', {})
                content = msg.get('content', '')
                thinking = msg.get('thinking', '')
                if content:
                    content_chunks += 1
                    if first_content_time is None:
                        first_content_time = time.time()
                        print(f'  First content at: {first_content_time-t0:.1f}s')
                    if content_chunks <= 5:
                        print(f'  content={repr(content[:80])}')
                if thinking:
                    thinking_chunks += 1
            t1 = time.time()
            print(f'  Total: {t1-t0:.1f}s, lines: {line_count}, content: {content_chunks}, thinking: {thinking_chunks}')


async def test_think_false():
    """测试 think: false 参数"""
    t0 = time.time()
    print('\n=== think: false parameter ===')
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream('POST', 'http://localhost:11434/api/chat', json={
            'model': 'qwen3.5:latest',
            'messages': [{'role': 'user', 'content': 'Say hi in one word'}],
            'stream': True,
            'think': False,
        }) as resp:
            line_count = 0
            content_chunks = 0
            thinking_chunks = 0
            first_content_time = None
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                line_count += 1
                data = json.loads(line)
                msg = data.get('message', {})
                content = msg.get('content', '')
                thinking = msg.get('thinking', '')
                if content:
                    content_chunks += 1
                    if first_content_time is None:
                        first_content_time = time.time()
                        print(f'  First content at: {first_content_time-t0:.1f}s')
                    if content_chunks <= 5:
                        print(f'  content={repr(content[:80])}')
                if thinking:
                    thinking_chunks += 1
            t1 = time.time()
            print(f'  Total: {t1-t0:.1f}s, lines: {line_count}, content: {content_chunks}, thinking: {thinking_chunks}')


async def test_generate():
    """测试 /api/generate 端点"""
    t0 = time.time()
    print('\n=== /api/generate endpoint ===')
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream('POST', 'http://localhost:11434/api/generate', json={
            'model': 'qwen3.5:latest',
            'prompt': 'Say hi in one word',
            'stream': True,
        }) as resp:
            line_count = 0
            content_chunks = 0
            first_content_time = None
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                line_count += 1
                data = json.loads(line)
                response_text = data.get('response', '')
                if response_text:
                    content_chunks += 1
                    if first_content_time is None:
                        first_content_time = time.time()
                        print(f'  First content at: {first_content_time-t0:.1f}s')
                    if content_chunks <= 5:
                        print(f'  response={repr(response_text[:80])}')
            t1 = time.time()
            print(f'  Total: {t1-t0:.1f}s, lines: {line_count}, content: {content_chunks}')


asyncio.run(test_no_think())
asyncio.run(test_think_false())
asyncio.run(test_generate())
