# -*- coding: utf-8 -*-
"""
云南省高中信息技术真题解析导入脚本 v2
使用 pymysql 直接连接 MySQL
"""
import re
import json
import pymysql
from pathlib import Path
from docx import Document

# ============ 数据库配置 ============
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "LAUFER1215yy",
    "database": "gzxxjsits",
    "charset": "utf8mb4",
}

# ============ 考点关键词映射 ============
CHAPTER_KEYWORDS = {
    1: ["数据", "信息", "知识", "智慧", "数据与信息", "信息特征", "信息处理",
        "欧姆定律", "信息获取", "信息来源", "信息的价值", "数据资源"],
    2: ["二进制", "编码", "采样", "量化", "点阵", "像素", "比特", "字节",
        "ASCII", "Unicode", "十六进制", "灯泡", "量化位数", "模拟信号", "数字信号",
        "图像存储", "存储容量", "颜色编码"],
    3: ["人工智能", "AI", "机器学习", "深度学习", "神经网络", "自然语言",
        "训练", "模型", "预测", "识别", "大语言模型", "图像识别",
        "语音识别", "自动驾驶", "图像获取", "特征提取", "图像预处理", "对象识别",
        "智能体", "提示词"],
    4: ["信息社会", "信息化", "数字鸿沟", "智慧城市", "网络化", "数字化",
        "平台", "移动互联网", "电子商务", "电子政务", "信息产业", "刷脸",
        "智慧旅游", "一部手机"],
    5: ["信息系统", "硬件", "软件", "数据", "用户", "通信", "网络", "服务器",
        "CPU", "内存", "存储", "输入设备", "输出设备", "路由器", "交换机",
        "传感器", "订单信息", "信息系统组成", "体系结构", "计算机", "手机参数"],
    6: ["物联网", "IoT", "RFID", "感知层", "网络层", "应用层",
        "蓝牙", "Wi-Fi", "NFC", "红外", "ZigBee",
        "智慧停车", "超声波", "空巢老人", "煤气", "火焰", "一氧化碳",
        "智能家居", "远程", "监控", "RFID演变", "公交卡", "门禁卡"],
    7: ["信息安全", "加密", "防火墙", "病毒", "木马", "钓鱼", "黑客", "密码",
        "漏洞", "备份", "数据保护", "隐私", "网络安全", "信息道德",
        "著作权", "知识产权", "合法", "侵权", "Wi-Fi热点", "万能钥匙",
        "杀毒", "防范"],
    8: ["算法", "流程图", "程序框图", "排序", "查找", "递归", "分治", "贪心",
        "枚举", "解析算法", "二分查找", "冒泡排序", "条件判断",
        "累加", "求和", "遍历", "算法描述", "伪代码"],
    9: ["Python", "变量", "数据类型", "列表", "字典", "元组", "集合", "字符串",
        "函数", "循环", "for", "while", "if", "elif", "else", "print", "input",
        "int", "float", "str", "len", "range", "def", "return", "import",
        "pandas", "DataFrame", "matplotlib", "plt", "abs", "type",
        "错误", "异常", "NameError", "TypeError", "ValueError",
        "colour", "print(", "字典存储", "逻辑表达式"],
    10: ["第三方库", "pandas", "numpy", "matplotlib", "jieba", "wordcloud", "词云",
        "第三方", "模块", "requests", "openpyxl", "pip", "install",
        "AVERAGEIF", "自动填充", "函数", "图表", "数据可视化", "统计分析",
        "COUNTIF", "SUMIF", "VLOOKUP"],
}


def classify_chapter(text: str) -> tuple[int, float]:
    """根据题目内容分类到考点，返回(考点号, 置信度)"""
    text_lower = text.lower()
    scores = {}
    for ch, keywords in CHAPTER_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in text_lower)
        scores[ch] = score

    max_score = max(scores.values())
    if max_score == 0:
        return (0, 0)
    best = max(scores, key=scores.get)
    return (best, max_score / max(len(text) / 50, 1))  # 归一化


def parse_exam(docx_path: str) -> list[dict]:
    """解析一份试卷docx，返回题目列表"""
    doc = Document(docx_path)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    questions = []
    current_q = None
    current_options = []
    choice_section = True  # 是否在选择题区域
    found_section2 = False

    for i, text in enumerate(paragraphs):
        # 检测第二部分（非选择题）
        if re.search(r'二[、．.]非选择题', text):
            # 保存当前未完成的题
            if current_q and current_q.get("stem"):
                current_q["options"] = current_options
                questions.append(current_q)
                current_q = None
                current_options = []
            choice_section = False
            found_section2 = True
            continue

        if not choice_section:
            # 非选择题解析
            non_choice_match = re.match(r'^(\d+)\.\s*[\(（](\d+)分[\)）]', text)
            if non_choice_match:
                if current_q:
                    questions.append(current_q)
                q_num = int(non_choice_match.group(1))
                score = non_choice_match.group(2)
                stem_text = text[non_choice_match.end():].strip()
                current_q = {
                    "source_file": Path(docx_path).name,
                    "q_num": q_num,
                    "stem": stem_text,
                    "options": [],
                    "sub_questions": [],
                    "is_choice": False,
                }
                continue

            # 小题
            sub_match = re.match(r'^[\(（](\d+)[\)）]', text)
            if sub_match and current_q:
                current_q["sub_questions"].append(text)
                continue

            # 题干延续
            if current_q:
                current_q["stem"] += " " + text
            continue

        # 选择题区域
        # 检测题号
        q_match = re.match(r'^(\d+)[\.．、]', text)
        option_match = re.match(r'^([A-Da-d])[\.．、\s]', text)

        if q_match and not option_match:
            # 保存上一题
            if current_q and current_q.get("stem"):
                current_q["options"] = current_options
                questions.append(current_q)

            q_num = int(q_match.group(1))
            stem_text = text[q_match.end():].strip()
            current_options = []
            current_q = {
                "source_file": Path(docx_path).name,
                "q_num": q_num,
                "stem": stem_text,
                "options": [],
                "is_choice": True,
            }

        elif option_match and current_q:
            # 检查是否一行多个选项
            all_opts = re.split(r'\s{2,}', text)
            if len(all_opts) > 1:
                for opt in all_opts:
                    opt_m = re.match(r'^([A-Da-d])[\.．、\s]\s*(.*)', opt.strip())
                    if opt_m:
                        current_options.append({
                            "label": opt_m.group(1).upper(),
                            "text": opt_m.group(2).strip()
                        })
            else:
                opt_letter = option_match.group(1).upper()
                opt_text = text[option_match.end():].strip()
                current_options.append({
                    "label": opt_letter,
                    "text": opt_text
                })
        elif current_q and not option_match:
            # 可能是题干的延续（不是选项，不是新题号）
            if not re.match(r'^[一二三四五六七八九十]+[、．]', text) and \
               not re.match(r'^注意', text) and \
               "机密" not in text and \
               "云南省" not in text and \
               "考试时间" not in text and \
               "答题卡" not in text:
                current_q["stem"] += " " + text

    # 保存最后一题
    if current_q and current_q.get("stem"):
        current_q["options"] = current_options
        questions.append(current_q)

    return questions


def get_knowledge_point_id(cursor, chapter: int) -> int | None:
    """获取考点对应的知识点ID"""
    if chapter <= 0:
        return None
    cursor.execute(
        "SELECT id FROM knowledge_points WHERE chapter = %s ORDER BY id LIMIT 1",
        (chapter,)
    )
    row = cursor.fetchone()
    return row[0] if row else None


def question_exists(cursor, stem: str) -> bool:
    """检查题目是否已存在"""
    stem_prefix = stem[:50]
    cursor.execute(
        "SELECT COUNT(*) FROM questions WHERE stem LIKE %s AND source = 'exam'",
        (stem_prefix + "%",)
    )
    count = cursor.fetchone()[0]
    return count > 0


def import_to_db(questions: list[dict], source_file: str) -> tuple[int, int]:
    """导入题目到数据库"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    imported = 0
    skipped = 0

    for q in questions:
        stem = q["stem"].strip()
        if not stem or len(stem) < 10:
            skipped += 1
            continue

        # 去重
        if question_exists(cursor, stem):
            skipped += 1
            continue

        # 确定题型
        is_choice = q.get("is_choice", False)
        options = q.get("options", [])
        subs = q.get("sub_questions", [])

        if is_choice and len(options) >= 2:
            q_type = "single"
        elif subs:
            q_type = "essay"
        else:
            q_type = "fill"

        # 分类考点
        full_text = stem
        if options:
            full_text += " " + " ".join(o.get("text", "") for o in options)

        chapter, confidence = classify_chapter(full_text)
        kp_id = get_knowledge_point_id(cursor, chapter)

        # 难度估算
        q_num = q.get("q_num", 15)
        if q_num <= 8:
            difficulty = 2
        elif q_num <= 16:
            difficulty = 3
        elif q_num <= 24:
            difficulty = 3
        else:
            difficulty = 4

        # 格式化选项 - 统一为 {"A": "选项内容", "B": "选项内容"} 对象格式
        options_dict = {}
        if options:
            for o in options:
                if o.get("text"):
                    options_dict[o["label"].upper()] = o["text"]

        # 如果有子题，追加到题干
        final_stem = stem
        if subs:
            final_stem += "\n" + "\n".join(subs)

        # 插入数据库
        try:
            cursor.execute("""
                INSERT INTO questions
                (knowledge_point_id, q_type, difficulty, stem, options, answer, analysis, source, tags, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                kp_id,
                q_type,
                difficulty,
                final_stem,
                json.dumps(options_dict, ensure_ascii=False) if options_dict else json.dumps({}),
                "",  # 答案待补
                f"来源: {source_file}",
                "exam",
                json.dumps(["真题", source_file[:30]], ensure_ascii=False),
                1,
            ))
            imported += 1
        except Exception as e:
            print(f"    ERROR: {e}")
            skipped += 1

    conn.commit()
    cursor.close()
    conn.close()
    return imported, skipped


def main():
    exam_dir = Path(r"C:\Users\admin\Desktop\202604\高中信息技术\题库\真题")
    docx_files = sorted(exam_dir.glob("*.docx"))

    # 强制UTF-8输出
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print(f"找到 {len(docx_files)} 份试卷文件:")
    for f in docx_files:
        print(f"  - {f.name}")

    total_imported = 0
    total_skipped = 0
    total_parsed = 0

    for f in docx_files:
        print(f"\n{'='*60}")
        print(f"解析: {f.name}")
        print('='*60)

        try:
            questions = parse_exam(str(f))
            print(f"  解析出 {len(questions)} 道题目")

            # 预览前3题
            for q in questions[:3]:
                ch, conf = classify_chapter(q["stem"])
                print(f"    Q{q['q_num']}: [{ch}pts] {q['stem'][:60]}...")

            imported, skipped = import_to_db(questions, f.name)
            total_imported += imported
            total_skipped += skipped
            total_parsed += len(questions)

            print(f"  导入 {imported} 道, 跳过 {skipped} 道")
        except Exception as e:
            print(f"  解析失败: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n{'='*60}")
    print(f"总计: 解析 {total_parsed} 道题目, 导入 {total_imported} 道, 跳过 {total_skipped} 道")
    print('='*60)


if __name__ == "__main__":
    main()
