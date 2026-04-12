# -*- coding: utf-8 -*-
"""
PPT课件内容提取并写入知识点content_html
将PPT文本内容关联到对应的知识点
"""
import re
import sys
import io
import pymysql
from pathlib import Path
from pptx import Presentation

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "LAUFER1215yy",
    "database": "gzxxjsits",
    "charset": "utf8mb4",
}

PPT_DIR = Path(r"H:\工作\2025\202509\初期材料\高中信息技术\PPT")

# PPT文件名 → 考点映射
# 文件名前缀如 "1.1" 对应 粤教版第一章第一节
# 需要映射到我们的10大考点
PPT_CHAPTER_MAP = {
    "1.1": 1,   # 数据及其特征 → 考点1 数据信息知识
    "1.2": 2,   # 数据编码 → 考点2 数据采集编码
    "1.3": 1,   # 信息及其特征 → 考点1 数据信息知识
    "2.1": 1,   # 知识与智慧 → 考点1
    "2.2": 4,   # 数字化学习与创新 → 考点4 信息社会
    "3.1": 8,   # 计算机解决问题 → 考点8 算法问题
    "3.2": 8,   # 算法及其描述 → 考点8 算法问题
    "3.3": 9,   # 程序设计语言 → 考点9 Python基础
    "4.1": 9,   # 程序设计语言基础 → 考点9 Python基础
    "4.2": 9,   # 顺序结构 → 考点9 Python基础
    "4.3": 9,   # 选择结构 → 考点9 Python基础
    "4.4": 9,   # 循环结构 → 考点9 Python基础
    "5.1": 5,   # 认识大数据 → 考点5 信息系统组成
    "5.2": 2,   # 数据的采集 → 考点2 数据采集编码
    "5.3": 10,  # 数据的分析 → 考点10 Python第三方库
    "5.4": 10,  # 数据的可视化表达 → 考点10 Python第三方库
    "6.1": 3,   # 认识人工智能 → 考点3 人工智能
    "6.2": 3,   # 人工智能的应用 → 考点3 人工智能
}


def extract_ppt_text(pptx_path: str) -> str:
    """从PPT中提取所有文本"""
    prs = Presentation(pptx_path)
    texts = []

    for slide_num, slide in enumerate(prs.slides, 1):
        slide_texts = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_texts.append(shape.text.strip())
        if slide_texts:
            # 每张幻灯片用标题分隔
            slide_text = "\n".join(slide_texts)
            texts.append(f"--- 第{slide_num}页 ---\n{slide_text}")

    return "\n\n".join(texts)


def text_to_html(text: str, title: str) -> str:
    """将PPT文本转为HTML格式"""
    # 分页处理
    pages = text.split("\n\n")
    html_parts = [f'<h2 class="ppt-title">{title}</h2>']

    for page in pages:
        page = page.strip()
        if not page:
            continue
        # 提取页码
        page_match = re.match(r'--- 第(\d+)页 ---\s*(.*)', page, re.DOTALL)
        if page_match:
            page_content = page_match.group(2)
            # 按行处理
            lines = page_content.split('\n')
            if lines:
                # 第一行通常是标题
                html_parts.append(f'<h3>{lines[0]}</h3>')
                for line in lines[1:]:
                    line = line.strip()
                    if line:
                        html_parts.append(f'<p>{line}</p>')

    return "\n".join(html_parts)


def get_ppt_prefix(filename: str) -> str:
    """从文件名提取前缀如 '1.1'"""
    match = re.match(r'^(\d+\.\d+)', filename)
    return match.group(1) if match else ""


def main():
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # 获取所有知识点
    cursor.execute("SELECT id, code, name, chapter, chapter_name, content_html FROM knowledge_points ORDER BY chapter, id")
    all_kps = cursor.fetchall()
    kp_map = {}  # chapter -> list of kps
    for kp in all_kps:
        ch = kp[3]
        if ch not in kp_map:
            kp_map[ch] = []
        kp_map[ch].append({
            "id": kp[0],
            "code": kp[1],
            "name": kp[2],
            "chapter": kp[3],
            "chapter_name": kp[4],
            "content_html": kp[5],
        })

    # 处理每个PPT
    pptx_files = sorted(PPT_DIR.glob("*.pptx"))
    print(f"找到 {len(pptx_files)} 个PPT课件\n")

    updated = 0
    for pptx_file in pptx_files:
        prefix = get_ppt_prefix(pptx_file.name)
        chapter = PPT_CHAPTER_MAP.get(prefix)

        if not chapter:
            print(f"  跳过: {pptx_file.name} (无映射)")
            continue

        print(f"处理: {pptx_file.name} -> 考点{chapter}")

        # 提取文本
        try:
            text = extract_ppt_text(str(pptx_file))
        except Exception as e:
            print(f"  读取失败: {e}")
            continue

        # 找到对应的第一个空知识点（content_html为空的）
        kps = kp_map.get(chapter, [])
        target_kp = None
        for kp in kps:
            if not kp["content_html"]:
                target_kp = kp
                break

        if not target_kp:
            # 如果所有知识点都有内容，找最匹配的
            if kps:
                target_kp = kps[0]
            else:
                print(f"  跳过: 考点{chapter}无知识点")
                continue

        # 生成HTML
        title = pptx_file.name.replace(" 课件  高中信息技术同步教学课件（粤教版2019）必修1", "").replace(".pptx", "").strip()
        html = text_to_html(text, title)

        # 更新知识点
        cursor.execute(
            "UPDATE knowledge_points SET content_html = %s, description = %s WHERE id = %s",
            (html, title, target_kp["id"])
        )
        updated += 1
        print(f"  -> 写入知识点 [{target_kp['code']}] {target_kp['name']} ({len(html)} 字符)")

    conn.commit()

    # 统计更新后的情况
    print(f"\n{'='*60}")
    print(f"更新了 {updated} 个知识点的课件内容")
    print(f"\n知识点内容统计:")
    cursor.execute("""
        SELECT chapter, chapter_name,
               COUNT(*) as total,
               SUM(CASE WHEN content_html != '' AND content_html IS NOT NULL THEN 1 ELSE 0 END) as has_content
        FROM knowledge_points
        GROUP BY chapter, chapter_name
        ORDER BY chapter
    """)
    for row in cursor.fetchall():
        ch, name, total, has = row
        print(f"  考点{ch} ({name}): {has}/{total} 有内容")

    conn.close()


if __name__ == "__main__":
    main()
