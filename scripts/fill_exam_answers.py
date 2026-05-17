# -*- coding: utf-8 -*-
"""
为真题填充选择题答案
从"历次学考答案.docx"中提取的答案数据
用法: python scripts/fill_exam_answers.py
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import pymysql

DB_CONFIG = {
    "host": "localhost", "port": 3306,
    "user": "root", "password": "LAUFER1215yy",
    "database": "gzxxjsits", "charset": "utf8mb4",
}

# 答案数据：每次考试的选择题答案（从答案文件中提取）
ANSWER_MAP = {
    "2021年春季": "CABCCDABACBACBDABBACDBDD",
    "2022年春季": "BCCDCADBACBDABDCBDACDBDA",
    "2022年秋季": "DBCBDABDDCADBDACDBCAACBC",
    "2023年春季": "DDAABDCACBAACBBADACBADC",
    "2023年秋季": "CABCCDABAACABDCDBDBCCDDA",
}

# 文件名关键字 → 答案key映射
FILE_TO_ANSWER = {
    "云南省2021年春季学期期末普通高中学业水平考试信息技术试卷": "2021年春季",
    "云南省2022年春季学期期末普通高中学业水平考试信息技术试卷": "2022年春季",
    "云南省2022年秋季学期期末普通高中学业水平合格性考试信息技术试卷": "2022年秋季",
    "云南省2023年春季学期期末普通高中学业水平考试信息技术试卷": "2023年春季",
    "云南省2023年秋季学期期末普通高中学业水平合格性考试信息技术试卷1": "2023年秋季",
    "云南省2023年秋季学期期末普通高中学业水平合格性考试信息技术试卷2": "2023年秋季",
    # 以下试卷暂无答案数据
    # "云南省2021年秋季": None,
    # "云南省2024年春季": None,
    # "云南省2024年秋季": None,
}


def main():
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    updated = 0
    for file_prefix, answer_key in FILE_TO_ANSWER.items():
        answers = ANSWER_MAP.get(answer_key)
        if not answers:
            print(f"⏭️  {file_prefix} — 无答案数据，跳过")
            continue

        # 获取该文件的所有选择题，按id排序
        cur.execute("""
            SELECT id FROM questions
            WHERE source='exam' AND q_type='single' AND tags LIKE %s
            AND (answer IS NULL OR answer='')
            ORDER BY id
        """, (f"%{file_prefix[:30]}%",))

        rows = cur.fetchall()
        print(f"📄 {file_prefix}: 找到 {len(rows)} 道选择题, 答案长度={len(answers)}")

        for i, (q_id,) in enumerate(rows):
            if i < len(answers):
                cur.execute("UPDATE questions SET answer = %s WHERE id = %s", (answers[i].upper(), q_id))
                updated += 1

    conn.commit()

    cur.execute("SELECT COUNT(*) FROM questions WHERE source='exam' AND answer != '' AND answer IS NOT NULL")
    has_answer = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM questions WHERE source='exam' AND (answer IS NULL OR answer='')")
    still_empty = cur.fetchone()[0]

    print(f"\n✅ 本次更新: {updated} 道")
    print(f"📊 有答案: {has_answer} 道, 无答案: {still_empty} 道")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
