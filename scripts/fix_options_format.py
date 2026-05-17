# -*- coding: utf-8 -*-
"""
修正 questions 表中 options 字段格式
将数组格式 ["A.选项内容", "B.选项内容"] 统一转为对象格式 {"A": "选项内容", "B": "选项内容"}
同时修正对象格式中值带 A. 前缀的双重格式问题
"""
import re
import json
import pymysql

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "LAUFER1215yy",
    "database": "gzxxjsits",
    "charset": "utf8mb4",
}


def normalize_options(options) -> dict:
    """将各种格式的选项统一为 {"A": "...", "B": "...", "C": "...", "D": "..."} 格式"""
    if not options:
        return {}

    if isinstance(options, dict):
        result = {}
        for key, val in options.items():
            if isinstance(val, str):
                val = re.sub(r'^[A-Da-d][\.．、:：]\s*', '', val)
            result[key] = val
        return result

    if isinstance(options, list):
        result = {}
        for i, item in enumerate(options):
            if isinstance(item, dict):
                label = item.get("label", chr(65 + i))
                text = item.get("text", "")
                result[label.upper()] = text
            elif isinstance(item, str):
                match = re.match(r'^([A-Da-d])[\.．、:：]\s*(.*)', item)
                if match:
                    result[match.group(1).upper()] = match.group(2).strip()
                else:
                    result[chr(65 + i)] = item.strip()
        return result

    return {}


def main():
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # 读取所有题目
    cursor.execute("SELECT id, options FROM questions")
    rows = cursor.fetchall()

    fixed_count = 0
    for row in rows:
        qid, options_raw = row
        if not options_raw:
            continue

        try:
            options = json.loads(options_raw)
        except (json.JSONDecodeError, TypeError):
            continue

        normalized = normalize_options(options)

        # 检查是否需要修正
        if options == normalized:
            continue

        new_json = json.dumps(normalized, ensure_ascii=False)
        cursor.execute(
            "UPDATE questions SET options = %s WHERE id = %s",
            (new_json, qid)
        )
        fixed_count += 1
        print(f"  修正 ID={qid}: {options_raw[:60]}... => {new_json[:60]}...")

    conn.commit()
    cursor.close()
    conn.close()

    print(f"\n修正完成: 共修正 {fixed_count} 道题目的选项格式")


if __name__ == "__main__":
    main()
