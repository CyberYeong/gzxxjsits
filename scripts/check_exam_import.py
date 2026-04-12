# -*- coding: utf-8 -*-
"""检查并清理导入的真题数据"""
import pymysql

conn = pymysql.connect(
    host='localhost', port=3306, user='root', password='LAUFER1215yy',
    database='gzxxjsits', charset='utf8mb4'
)
cursor = conn.cursor()

# 查看导入的题目统计
print('=== 题库总览 ===')
cursor.execute('SELECT COUNT(*) FROM questions')
total = cursor.fetchone()[0]
print(f'总题目数: {total}')

cursor.execute("SELECT COUNT(*) FROM questions WHERE source = 'exam'")
exam = cursor.fetchone()[0]
print(f'真题导入: {exam}')

cursor.execute("SELECT COUNT(*) FROM questions WHERE source != 'exam'")
other = cursor.fetchone()[0]
print(f'原有题目: {other}')

# 按考点统计
print('\n=== 真题按考点分布 ===')
cursor.execute('''
    SELECT kp.chapter, kp.chapter_name, COUNT(q.id) as cnt
    FROM questions q
    LEFT JOIN knowledge_points kp ON q.knowledge_point_id = kp.id
    WHERE q.source = 'exam'
    GROUP BY kp.chapter, kp.chapter_name
    ORDER BY kp.chapter
''')
for row in cursor.fetchall():
    ch, name, cnt = row
    print(f'  考点{ch} ({name or "未分类"}): {cnt} 道')

# 按题型统计
print('\n=== 真题按题型分布 ===')
cursor.execute("SELECT q_type, COUNT(*) FROM questions WHERE source = 'exam' GROUP BY q_type")
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]} 道')

# 清理垃圾数据
print('\n=== 清理垃圾数据 ===')
garbage_patterns = [
    '答题前%', '请在答题卡%', '注意事项%', '机密%', '考试时间%',
    '云南省%', '答题卡%',
]

# 先查看要删除的
cursor.execute("""
    SELECT id, LEFT(stem, 50) FROM questions 
    WHERE source = 'exam' AND (
        stem LIKE '答题前%' OR stem LIKE '请在答题卡%' OR stem LIKE '注意事项%'
        OR stem LIKE '机密%' OR stem LIKE '考试时间%' OR stem LIKE '%云南省202%'
        OR stem LIKE '在每小题给出的%'
    )
""")
garbage = cursor.fetchall()
print(f'发现 {len(garbage)} 条垃圾数据:')
for row in garbage:
    print(f'  ID={row[0]}: {row[1]}...')

if garbage:
    ids = [row[0] for row in garbage]
    cursor.execute(f"DELETE FROM questions WHERE id IN ({','.join(map(str, ids))})")
    conn.commit()
    print(f'\n已删除 {len(garbage)} 条垃圾数据')

# 未分类的题目
print('\n=== 未分类到考点的真题 ===')
cursor.execute("""
    SELECT id, LEFT(stem, 50), q_type FROM questions 
    WHERE source = 'exam' AND knowledge_point_id IS NULL
""")
uncategorized = cursor.fetchall()
print(f'共 {len(uncategorized)} 道未分类')
for row in uncategorized[:10]:
    print(f'  ID={row[0]} [{row[2]}]: {row[1]}...')

conn.close()
