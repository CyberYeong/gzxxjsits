"""
虚拟数据生成脚本 — 生成完整的系统演示数据
包含：教师、学生、班级、练习记录、作业、学习画像、系统日志等
"""
import asyncio
import sys
import os
import random
from datetime import datetime, timedelta

# Windows 下修复 GBK 编码问题
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# 将 backend 目录加入 Python 路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
backend_dir = os.path.join(backend_dir, "backend") if os.path.exists(os.path.join(backend_dir, "backend", "app")) else backend_dir
sys.path.insert(0, backend_dir)

from tortoise import Tortoise
from app.core.security import get_password_hash

# ============================================================
# 基础数据定义
# ============================================================

# 姓氏和名字
SURNAMES = ["王", "李", "张", "刘", "陈", "杨", "赵", "黄", "周", "吴",
            "徐", "孙", "胡", "朱", "高", "林", "何", "郭", "马", "罗",
            "梁", "宋", "郑", "谢", "韩", "唐", "冯", "于", "董", "萧"]
GIRL_NAMES = ["欣怡", "梓涵", "雨萱", "思琪", "诗涵", "若曦", "佳怡", "梦瑶",
              "语嫣", "雅琪", "紫萱", "晓彤", "嘉欣", "美琳", "雨彤", "心怡",
              "思颖", "晓雯", "诗雨", "静怡", "芷若", "馨月", "雅静", "婉婷"]
BOY_NAMES = ["浩然", "子轩", "宇航", "博文", "志远", "天佑", "明辉", "俊杰",
             "文博", "思源", "嘉豪", "晨阳", "子墨", "浩宇", "明哲", "致远",
             "文昊", "修远", "睿哲", "瀚文", "子涵", "瑞霖", "逸飞", "鸿轩"]

# 10大考点名称
CHAPTER_NAMES = {
    1: "数据、信息与知识",
    2: "数据采集、编码与分析",
    3: "人工智能及应用",
    4: "信息社会",
    5: "信息系统组成与支撑技术",
    6: "传感与控制、物联网技术",
    7: "信息系统的安全",
    8: "算法与问题解决",
    9: "Python基础知识",
    10: "Python第三方库",
}

# 教师数据
TEACHERS = [
    {"username": "teacher01", "real_name": "张老师", "email": "zhang@qjnz.edu.cn",
     "subject": "信息技术", "title": "高级教师", "bio": "从事信息技术教学15年，擅长算法与编程教学"},
    {"username": "teacher02", "real_name": "王老师", "email": "wang@qjnz.edu.cn",
     "subject": "信息技术", "title": "一级教师", "bio": "专注信息系统与网络安全方向教学"},
    {"username": "teacher03", "real_name": "李老师", "email": "li@qjnz.edu.cn",
     "subject": "信息技术", "title": "二级教师", "bio": "年轻教师，擅长Python编程和AI应用教学"},
]

# 班级数据
CLASSES = [
    {"name": "综合高中2501班", "description": "2025级综合高中1班，共40人", "teacher_idx": 0},
    {"name": "综合高中2502班", "description": "2025级综合高中2班，共38人", "teacher_idx": 0},
    {"name": "综合高中2503班", "description": "2025级综合高中3班，共42人", "teacher_idx": 1},
    {"name": "综合高中2504班", "description": "2025级综合高中4班，共39人", "teacher_idx": 1},
    {"name": "综合高中2505班", "description": "2025级综合高中5班，共41人", "teacher_idx": 2},
]

# 作业模板
ASSIGNMENT_TEMPLATES = [
    {"title": "第一章 数据、信息与知识 单元测试", "chapters": [1], "assign_type": "homework"},
    {"title": "第二章 数据采集与编码 练习", "chapters": [2], "assign_type": "homework"},
    {"title": "第三-四章 人工智能与信息社会 测验", "chapters": [3, 4], "assign_type": "quiz"},
    {"title": "第五章 信息系统组成 单元测试", "chapters": [5], "assign_type": "homework"},
    {"title": "第六-七章 物联网与信息安全 测验", "chapters": [6, 7], "assign_type": "quiz"},
    {"title": "第八章 算法与问题解决 专项训练", "chapters": [8], "assign_type": "homework"},
    {"title": "第九章 Python基础 编程练习", "chapters": [9], "assign_type": "homework"},
    {"title": "第十章 Python第三方库 实践作业", "chapters": [10], "assign_type": "homework"},
    {"title": "期中模拟考试（选择题部分）", "chapters": [1, 2, 3, 4, 5], "assign_type": "exam"},
    {"title": "期末综合模拟测试", "chapters": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "assign_type": "exam"},
]

# AI 反馈模板
AI_FEEDBACK_TEMPLATES = [
    "答题认真，基础知识掌握较好，建议加强{weak_point}的练习。",
    "整体表现不错，但{weak_point}部分需要多加巩固，可以尝试做更多相关练习题。",
    "基础概念理解到位，应用题还需加强。建议复习{weak_point}相关知识点。",
    "答题速度较快，但准确率有待提高。重点复习{weak_point}章节。",
    "表现优秀！继续保持，可以在{weak_point}方面进一步突破。",
    "部分题目存在概念混淆，建议重新学习{weak_point}的基础定义和例题。",
    "对{weak_point}的理解还不够深入，建议结合教材和课件进行系统复习。",
    "基本掌握了核心知识点，{weak_point}需要多练习，建议每天做5道相关题目。",
]


def generate_student_name(index: int) -> str:
    """根据索引生成学生姓名"""
    surname = SURNAMES[index % len(SURNAMES)]
    is_girl = index % 3 == 0  # 约1/3女生
    names = GIRL_NAMES if is_girl else BOY_NAMES
    name = names[(index // len(SURNAMES)) % len(names)]
    return surname + name


def random_date(days_back: int = 60) -> datetime:
    """生成最近 N 天内的随机时间"""
    now = datetime.now()
    delta = timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return now - delta


async def generate_mock_data():
    """生成虚拟数据"""
    print("🚀 开始生成虚拟数据...")

    # 初始化数据库 — 直接配置，避免 .env 路径问题
    db_url = "mysql://root:LAUFER1215yy@localhost:3306/gzxxjsits"
    tortoise_config = {
        "connections": {
            "default": db_url,
        },
        "apps": {
            "models": {
                "models": [
                    "app.models.user",
                    "app.models.course",
                    "app.models.learning",
                    "app.models.assessment",
                    "app.models.system",
                ],
                "default_connection": "default",
            },
        },
    }
    await Tortoise.init(config=tortoise_config)
    await Tortoise.generate_schemas(safe=True)

    from app.models.user import User, StudentProfile, TeacherProfile, ClassRoom, ClassMember
    from app.models.course import KnowledgePoint, Question
    from app.models.learning import LearningRecord, PracticeSession, PracticeAnswer, LearningPath, ChatMessage
    from app.models.assessment import Assignment, AssignmentSubmission
    from app.models.system import SystemLog, AgentConfig

    # ============================================================
    # 1. 创建教师（跳过已有的）
    # ============================================================
    print("\n📌 创建教师...")
    teacher_users = []
    for t in TEACHERS:
        user, created = await User.get_or_create(
            username=t["username"],
            defaults={
                "email": t["email"],
                "hashed_password": get_password_hash("teacher123"),
                "real_name": t["real_name"],
                "role": "teacher",
                "is_active": True,
            }
        )
        if created:
            await TeacherProfile.create(
                user=user,
                subject=t["subject"],
                title=t["title"],
                bio=t["bio"],
            )
            print(f"  ✅ 创建教师: {t['real_name']} ({t['username']})")
        else:
            # 更新信息确保一致
            user.real_name = t["real_name"]
            user.email = t["email"]
            await user.save()
            tp = await TeacherProfile.get_or_none(user=user)
            if tp:
                tp.title = t["title"]
                tp.bio = t["bio"]
                await tp.save()
            print(f"  ℹ️  教师已存在: {t['real_name']}")
        teacher_users.append(user)

    # ============================================================
    # 2. 创建班级（跳过已有的）
    # ============================================================
    print("\n📌 创建班级...")
    classrooms = []
    for cls in CLASSES:
        teacher = teacher_users[cls["teacher_idx"]]
        cr, created = await ClassRoom.get_or_create(
            name=cls["name"],
            defaults={
                "teacher": teacher,
                "description": cls["description"],
                "is_active": True,
            }
        )
        if not created:
            cr.teacher = teacher
            cr.description = cls["description"]
            await cr.save()
        classrooms.append(cr)
        status = "✅ 创建" if created else "ℹ️  已存在"
        print(f"  {status} 班级: {cls['name']} (班主任: {teacher.real_name})")

    # ============================================================
    # 3. 创建学生（每个班级约8-10人，共约45人）
    # ============================================================
    print("\n📌 创建学生...")
    student_count = 45
    existing_students = await User.filter(role="student", is_active=True).count()
    start_idx = existing_students  # 避免用户名冲突

    student_users = list(await User.filter(role="student", is_active=True))

    for i in range(start_idx, student_count):
        stu_num = f"stu{2025001 + i}"
        real_name = generate_student_name(i)
        email = f"{stu_num}@qjnz.edu.cn"

        user = await User.create(
            username=stu_num,
            email=email,
            hashed_password=get_password_hash("123456"),
            real_name=real_name,
            role="student",
            is_active=True,
        )
        student_users.append(user)

        # 创建学生画像（随机数据）
        overall_score = round(random.uniform(35, 95), 1)
        # 根据分数决定掌握和薄弱的知识点
        all_kp_ids = list(range(1, 31))  # 1-30
        mastered_count = max(1, int(overall_score / 100 * 30))
        random.shuffle(all_kp_ids)
        mastered = all_kp_ids[:mastered_count]
        weak = all_kp_ids[mastered_count:mastered_count + random.randint(2, 8)]

        cognitive_styles = ["visual", "verbal", "balanced"]
        await StudentProfile.create(
            user=user,
            grade="高二",
            cognitive_style=random.choice(cognitive_styles),
            difficulty_preference=random.randint(1, 5),
            total_study_time=random.randint(120, 3600),  # 2-60小时
            overall_score=overall_score,
            weak_points=weak,
            mastered_points=mastered,
        )

    print(f"  ✅ 共 {len(student_users)} 名学生")

    # ============================================================
    # 4. 分配学生到班级
    # ============================================================
    print("\n📌 分配学生到班级...")
    random.shuffle(student_users)
    students_per_class = len(student_users) // len(classrooms)
    remainder = len(student_users) % len(classrooms)

    idx = 0
    for ci, cr in enumerate(classrooms):
        count = students_per_class + (1 if ci < remainder else 0)
        class_students = student_users[idx:idx + count]
        idx += count

        added = 0
        for stu in class_students:
            exists = await ClassMember.exists(classroom=cr, user=stu)
            if not exists:
                await ClassMember.create(classroom=cr, user=stu)
                added += 1
        print(f"  ✅ {cr.name}: 新增 {added} 名学生")

    # ============================================================
    # 5. 生成练习记录
    # ============================================================
    print("\n📌 生成练习记录...")
    questions = await Question.filter(is_active=True).all()
    knowledge_points = await KnowledgePoint.all()

    if questions:
        # 每个学生 3-8 次练习
        practice_count = 0
        answer_count = 0
        for stu in student_users:
            num_sessions = random.randint(3, 8)
            for _ in range(num_sessions):
                # 随机选一个考点
                chapter = random.randint(1, 10)
                chapter_kps = [kp for kp in knowledge_points if kp.chapter == chapter]
                chapter_qs = [q for q in questions if q.knowledge_point_id in [kp.id for kp in chapter_kps]]

                if not chapter_qs:
                    continue

                # 选 5-15 道题
                num_q = min(random.randint(5, 15), len(chapter_qs))
                selected_qs = random.sample(chapter_qs, num_q)

                profile = await StudentProfile.get_or_none(user=stu)
                base_score = profile.overall_score if profile else 50

                # 正确率与学生水平相关
                correct_rate = min(0.95, max(0.2, base_score / 100 + random.uniform(-0.15, 0.15)))

                correct_count = 0
                session = await PracticeSession.create(
                    student=stu,
                    session_type="practice",
                    title=f"考点{chapter} {CHAPTER_NAMES[chapter]} 练习",
                    knowledge_points=[kp.id for kp in chapter_kps],
                    total_questions=num_q,
                    status="completed",
                    score=0,
                    start_time=random_date(45),
                )

                for q in selected_qs:
                    is_correct = random.random() < correct_rate
                    if is_correct:
                        correct_count += 1
                        student_answer = q.answer
                    else:
                        # 选一个错误答案
                        if q.options and isinstance(q.options, dict):
                            wrong_options = [k for k in q.options.keys() if k != q.answer]
                            student_answer = random.choice(wrong_options) if wrong_options else "X"
                        else:
                            student_answer = "错误答案"

                    await PracticeAnswer.create(
                        session=session,
                        question=q,
                        student_answer=student_answer,
                        is_correct=is_correct,
                        score=100.0 / num_q if is_correct else 0,
                        time_spent_seconds=random.randint(15, 180),
                    )
                    answer_count += 1

                session.answered_questions = num_q
                session.correct_count = correct_count
                session.score = round(correct_count / num_q * 100, 1)
                session.end_time = session.start_time + timedelta(minutes=random.randint(5, 30))
                await session.save()
                practice_count += 1

        print(f"  ✅ 生成 {practice_count} 次练习, {answer_count} 条答题记录")

    # ============================================================
    # 6. 生成学习记录
    # ============================================================
    print("\n📌 生成学习记录...")
    record_count = 0
    for stu in student_users[:30]:  # 只为前30个学生生成
        num_records = random.randint(5, 20)
        for _ in range(num_records):
            kp = random.choice(knowledge_points) if knowledge_points else None
            if not kp:
                continue
            action = random.choice(["view", "practice", "complete", "skip"])
            await LearningRecord.create(
                student=stu,
                knowledge_point=kp,
                action=action,
                duration_seconds=random.randint(30, 1800),
                progress=round(random.uniform(0, 100), 1),
                mastery_level=random.randint(0, 5),
            )
            record_count += 1
    print(f"  ✅ 生成 {record_count} 条学习记录")

    # ============================================================
    # 7. 生成作业
    # ============================================================
    print("\n📌 生成作业和提交记录...")
    assignment_count = 0
    submission_count = 0

    for cr in classrooms:
        # 每个班级 4-6 个作业
        num_assignments = random.randint(4, 6)
        selected_templates = random.sample(ASSIGNMENT_TEMPLATES, min(num_assignments, len(ASSIGNMENT_TEMPLATES)))

        for tmpl in selected_templates:
            # 获取该考点的题目
            chapter_qs = []
            for ch in tmpl["chapters"]:
                chapter_kps = [kp for kp in knowledge_points if kp.chapter == ch]
                chapter_qs.extend([q for q in questions if q.knowledge_point_id in [kp.id for kp in chapter_kps]])

            if not chapter_qs:
                continue

            # 选 10-20 道题
            num_q = min(random.randint(10, 20), len(chapter_qs))
            selected_qs = random.sample(chapter_qs, num_q)
            q_ids = [q.id for q in selected_qs]

            teacher = await cr.teacher
            start_time = random_date(30)
            end_time = start_time + timedelta(days=random.randint(3, 14))

            assignment = await Assignment.create(
                title=tmpl["title"],
                assign_type=tmpl["assign_type"],
                classroom=cr,
                teacher=teacher,
                knowledge_points=[kp.id for ch in tmpl["chapters"] for kp in knowledge_points if kp.chapter == ch],
                question_ids=q_ids,
                total_score=100.0,
                time_limit_minutes=random.choice([30, 45, 60, 90]) if tmpl["assign_type"] == "exam" else 0,
                start_time=start_time,
                end_time=end_time,
                description=f"请认真完成本次{tmpl['assign_type']}，注意时间安排。",
                is_published=True,
                auto_grade=True,
            )
            assignment_count += 1

            # 班级中 60-90% 的学生提交作业
            members = await ClassMember.filter(classroom=cr).prefetch_related("user")
            for member in members:
                if random.random() < random.uniform(0.6, 0.9):
                    # 生成答案
                    answers = {}
                    total_correct = 0
                    for q_id in q_ids:
                        q = next((q for q in selected_qs if q.id == q_id), None)
                        if not q:
                            continue
                        profile = await StudentProfile.get_or_none(user=member.user)
                        base = profile.overall_score if profile else 50
                        is_correct = random.random() < min(0.9, max(0.2, base / 100 + random.uniform(-0.1, 0.1)))
                        if is_correct:
                            answers[str(q_id)] = q.answer
                            total_correct += 1
                        else:
                            if q.options and isinstance(q.options, dict):
                                wrong = [k for k in q.options.keys() if k != q.answer]
                                answers[str(q_id)] = random.choice(wrong) if wrong else "X"
                            else:
                                answers[str(q_id)] = "错误答案"

                    score = round(total_correct / len(q_ids) * 100, 1) if q_ids else 0
                    weak_chapter = random.choice(tmpl["chapters"])
                    weak_name = CHAPTER_NAMES.get(weak_chapter, "综合")
                    feedback = random.choice(AI_FEEDBACK_TEMPLATES).format(weak_point=weak_name)

                    status = random.choice(["graded", "graded", "graded", "returned"])

                    await AssignmentSubmission.create(
                        assignment=assignment,
                        student=member.user,
                        answers=answers,
                        score=score,
                        ai_feedback=feedback,
                        status=status,
                        submitted_at=start_time + timedelta(
                            hours=random.randint(1, int((end_time - start_time).total_seconds() / 3600))
                        ),
                        graded_at=start_time + timedelta(days=random.randint(1, 3)) if status in ["graded", "returned"] else None,
                    )
                    submission_count += 1

    print(f"  ✅ 生成 {assignment_count} 个作业, {submission_count} 份提交")

    # ============================================================
    # 8. 生成系统日志
    # ============================================================
    print("\n📌 生成系统日志...")
    log_actions = [
        ("用户登录", "auth"), ("查看学习路径", "learning"), ("AI对话", "chat"),
        ("提交作业", "assignment"), ("开始练习", "practice"), ("查看学情", "teaching"),
        ("管理班级", "admin"), ("修改配置", "admin"), ("查看知识点", "learning"),
        ("批改作业", "teaching"), ("导出成绩", "teaching"), ("重置密码", "admin"),
    ]
    log_count = 0
    all_users = list(student_users) + teacher_users
    for _ in range(200):
        user = random.choice(all_users)
        action, agent_type = random.choice(log_actions)
        await SystemLog.create(
            user=user,
            action=action,
            resource=random.choice(["user", "class", "assignment", "knowledge", "practice", "system"]),
            detail={"ip": f"192.168.1.{random.randint(1, 254)}", "browser": random.choice(["Chrome", "Edge", "Firefox"])},
            ip_address=f"192.168.1.{random.randint(1, 254)}",
            agent_type=agent_type,
            latency_ms=random.randint(50, 3000),
            status=random.choice(["success"] * 9 + ["error"]),
            created_at=random_date(30),
        )
        log_count += 1
    print(f"  ✅ 生成 {log_count} 条系统日志")

    # ============================================================
    # 9. 生成AI对话记录
    # ============================================================
    print("\n📌 生成AI对话记录...")
    chat_count = 0
    chat_topics = [
        ("什么是二进制？", "二进制是计算机使用的基本计数系统，只包含0和1两个数字...", "learning"),
        ("Python中列表和元组有什么区别？", "列表(list)是可变的，用[]定义；元组(tuple)是不可变的，用()定义...", "learning"),
        ("如何理解算法的时间复杂度？", "时间复杂度用来衡量算法运行时间随数据规模增长的趋势...", "learning"),
        ("帮我解释一下TCP/IP协议", "TCP/IP是互联网的基础协议族，TCP负责可靠传输，IP负责寻址路由...", "learning"),
        ("物联网的三层架构是什么？", "物联网三层架构：感知层(传感器采集)→网络层(数据传输)→应用层(服务提供)...", "learning"),
        ("我想查看学生的学情分析", "好的，我来帮您分析学生整体学习情况...", "teaching"),
        ("这次考试成绩分布如何？", "根据数据分析，本次考试平均分72.5分，最高分98分...", "teaching"),
        ("系统目前的运行状态如何？", "系统运行正常，当前在线用户12人，今日AI对话367次...", "system"),
    ]
    for stu in student_users[:20]:
        num_chats = random.randint(1, 4)
        for _ in range(num_chats):
            session_id = f"sess_{stu.id}_{random.randint(1000, 9999)}"
            topic = random.choice(chat_topics)
            msg_time = random_date(20)

            await ChatMessage.create(
                user=stu, session_id=session_id, role="user",
                content=topic[0], agent_type="dispatch",
                tokens_used=random.randint(20, 100),
                created_at=msg_time,
            )
            await ChatMessage.create(
                user=stu, session_id=session_id, role="assistant",
                content=topic[1], agent_type=topic[2],
                tokens_used=random.randint(100, 500),
                created_at=msg_time + timedelta(seconds=random.randint(1, 10)),
            )
            chat_count += 2
    print(f"  ✅ 生成 {chat_count} 条对话记录")

    # ============================================================
    # 10. 更新学生画像的综合分
    # ============================================================
    print("\n📌 更新学生画像数据...")
    profiles = await StudentProfile.all().prefetch_related("user")
    for profile in profiles:
        # 基于练习记录重新计算综合分
        sessions = await PracticeSession.filter(student=profile.user, status="completed")
        if sessions:
            avg_score = sum(s.score for s in sessions) / len(sessions)
            profile.overall_score = round(avg_score, 1)
            profile.total_study_time = sum(
                (s.end_time - s.start_time).seconds // 60
                for s in sessions if s.end_time and s.start_time
            )
        await profile.save()
    print(f"  ✅ 更新 {len(profiles)} 个学生画像")

    await Tortoise.close_connections()

    print("\n" + "=" * 60)
    print("🎉 虚拟数据生成完成！")
    print("=" * 60)
    print(f"\n📊 数据统计：")
    print(f"   教师: {len(teacher_users)} 名")
    print(f"   学生: {len(student_users)} 名")
    print(f"   班级: {len(classrooms)} 个")
    print(f"   题目: {len(questions)} 道")
    print(f"   知识点: {len(knowledge_points)} 个")
    print(f"\n🔑 测试账号：")
    print(f"   管理员: admin / admin123456")
    print(f"   教师:   teacher01~03 / teacher123")
    print(f"   学生:   stu2025001~{2025000 + len(student_users)} / 123456")
    print(f"   原学生: student01 / student123")


if __name__ == "__main__":
    asyncio.run(generate_mock_data())
