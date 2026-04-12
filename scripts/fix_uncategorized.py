# -*- coding: utf-8 -*-
"""修正未分类的真题"""
import pymysql

conn = pymysql.connect(
    host='localhost', port=3306, user='root', password='LAUFER1215yy',
    database='gzxxjsits', charset='utf8mb4'
)
cursor = conn.cursor()

# ID 12: 二进制 → 考点2
# ID 33: Python逻辑表达式 → 考点9
# ID 68: BMP图像 → 考点2
# ID 89: Excel公式 → 考点10
# ID 116: Excel公式 → 考点10
# ID 200: Excel数据统计 → 考点10

corrections = [
    (12, 2, "数据采集、编码与分析"),   # 二进制表示
    (33, 9, "Python基础知识"),         # Python逻辑表达式
    (68, 2, "数据采集、编码与分析"),   # BMP图像编码
    (89, 10, "Python第三方库"),        # Excel公式计算
    (116, 10, "Python第三方库"),       # Excel函数
    (200, 10, "Python第三方库"),       # Excel数据统计函数
]

for qid, chapter, chapter_name in corrections:
    # 获取考点对应的知识点ID
    cursor.execute("SELECT id FROM knowledge_points WHERE chapter = %s ORDER BY id LIMIT 1", (chapter,))
    row = cursor.fetchone()
    if row:
        kp_id = row[0]
        cursor.execute("UPDATE questions SET knowledge_point_id = %s WHERE id = %s", (kp_id, qid))
        print(f"ID={qid} -> 考点{chapter} ({chapter_name})")

conn.commit()

# 最终统计
print("\n=== 最终题库统计 ===")
cursor.execute("""
    SELECT kp.chapter, kp.chapter_name, COUNT(q.id) as cnt
    FROM questions q
    LEFT JOIN knowledge_points kp ON q.knowledge_point_id = kp.id
    WHERE q.source = 'exam'
    GROUP BY kp.chapter, kp.chapter_name
    ORDER BY kp.chapter
""")
total = 0
for row in cursor.fetchall():
    ch, name, cnt = row
    total += cnt
    print(f'  考点{ch} ({name or "未分类"}): {cnt} 道')
print(f'\n总计: {total} 道真题')

conn.close()
