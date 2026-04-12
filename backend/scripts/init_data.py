"""
数据库初始化脚本 —— 创建初始数据
包含：管理员账号、10大考点知识点、示例题目
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tortoise import Tortoise
from app.core.config import settings
from app.core.security import get_password_hash


KNOWLEDGE_POINTS_DATA = [
    # 考点1: 数据、信息与知识
    {"code": "KP01-01", "name": "数据的概念与分类", "chapter": 1, "chapter_name": "数据、信息与知识",
     "description": "数据是对客观事物的描述，可分为数字型、文字型、图像型、音频型等。数字化是将各种形式的数据转换为二进制数据的过程。",
     "difficulty": 2},
    {"code": "KP01-02", "name": "信息的特征", "chapter": 1, "chapter_name": "数据、信息与知识",
     "description": "信息是经过加工处理后有一定意义的数据。信息具有依附性、可传递性、时效性、共享性等特征。DIKW模型：数据→信息→知识→智慧。",
     "difficulty": 2},
    {"code": "KP01-03", "name": "知识的类型与获取", "chapter": 1, "chapter_name": "数据、信息与知识",
     "description": "知识是对信息的提炼和归纳，分为陈述性知识和程序性知识。知识的获取途径包括直接经验和间接经验。",
     "difficulty": 3},

    # 考点2: 数据采集、编码与分析
    {"code": "KP02-01", "name": "二进制与进制转换", "chapter": 2, "chapter_name": "数据采集、编码与分析",
     "description": "计算机内部使用二进制（0和1）表示数据。十进制转二进制：除2取余法；二进制转十进制：权值求和法。1字节=8位，1KB=1024字节。",
     "difficulty": 3},
    {"code": "KP02-02", "name": "字符编码ASCII与Unicode", "chapter": 2, "chapter_name": "数据采集、编码与分析",
     "description": "ASCII码用7位二进制编码128个字符，扩展ASCII用8位。Unicode支持全球字符，UTF-8是最常用的Unicode实现，汉字通常占3字节。",
     "difficulty": 3},
    {"code": "KP02-03", "name": "数据采集方法", "chapter": 2, "chapter_name": "数据采集、编码与分析",
     "description": "数据采集方法：传感器采集、问卷调查、爬虫抓取、数据库查询等。数据质量标准：准确性、完整性、一致性、时效性。",
     "difficulty": 2},

    # 考点3: 人工智能及应用
    {"code": "KP03-01", "name": "人工智能概述与发展", "chapter": 3, "chapter_name": "人工智能及应用",
     "description": "人工智能(AI)是让机器模拟人类智能的技术。发展历程：符号主义→连接主义→统计学习→深度学习。三要素：数据、算法、算力。",
     "difficulty": 2},
    {"code": "KP03-02", "name": "机器学习与深度学习", "chapter": 3, "chapter_name": "人工智能及应用",
     "description": "机器学习分类：监督学习(有标签数据)、无监督学习(无标签数据)、强化学习(奖惩机制)。深度学习使用多层神经网络，擅长图像识别、NLP等任务。",
     "difficulty": 4},
    {"code": "KP03-03", "name": "AI应用与伦理", "chapter": 3, "chapter_name": "人工智能及应用",
     "description": "AI应用：人脸识别、语音助手、自动驾驶、医疗诊断、推荐系统。AI伦理问题：数据隐私、算法偏见、就业影响、安全风险等。",
     "difficulty": 2},

    # 考点4: 信息社会
    {"code": "KP04-01", "name": "信息社会特征", "chapter": 4, "chapter_name": "信息社会",
     "description": "信息社会以信息技术为核心，信息成为重要生产要素。特征：数字化、网络化、智能化、全球化。信息素养包含信息意识、知识、能力和道德。",
     "difficulty": 2},
    {"code": "KP04-02", "name": "信息安全与知识产权", "chapter": 4, "chapter_name": "信息社会",
     "description": "知识产权保护原创作品、发明、商标等。软件著作权保护期为50年。网络礼仪：尊重他人、不传谣、保护隐私。",
     "difficulty": 2},

    # 考点5: 信息系统组成
    {"code": "KP05-01", "name": "计算机硬件组成", "chapter": 5, "chapter_name": "信息系统组成与支撑技术",
     "description": "计算机五大组成：运算器、控制器、存储器、输入设备、输出设备。CPU=运算器+控制器。存储器分为内存(RAM/ROM)和外存(硬盘/U盘)。",
     "difficulty": 3},
    {"code": "KP05-02", "name": "操作系统与软件", "chapter": 5, "chapter_name": "信息系统组成与支撑技术",
     "description": "操作系统是管理计算机资源的系统软件，负责进程管理、内存管理、文件管理、设备管理。常见OS：Windows、Linux、macOS、Android。",
     "difficulty": 2},
    {"code": "KP05-03", "name": "计算机网络基础", "chapter": 5, "chapter_name": "信息系统组成与支撑技术",
     "description": "网络按规模分：LAN局域网、MAN城域网、WAN广域网。TCP/IP协议族：HTTP(80)、HTTPS(443)、FTP(21)、SMTP(25)。IP地址用于唯一标识网络设备。",
     "difficulty": 3},

    # 考点6: 传感与控制/物联网
    {"code": "KP06-01", "name": "传感器与控制系统", "chapter": 6, "chapter_name": "传感与控制、物联网技术",
     "description": "传感器将物理量转化为电信号：温度传感器、光传感器、压力传感器等。控制系统：闭环控制(有反馈)比开环控制(无反馈)更精确稳定。",
     "difficulty": 3},
    {"code": "KP06-02", "name": "物联网技术与应用", "chapter": 6, "chapter_name": "传感与控制、物联网技术",
     "description": "物联网(IoT)三层架构：感知层(传感器)→网络层(传输)→应用层(服务)。通信技术：WiFi、蓝牙、ZigBee、NB-IoT。应用：智能家居、智慧城市、工业4.0。",
     "difficulty": 3},

    # 考点7: 信息系统安全
    {"code": "KP07-01", "name": "信息安全威胁", "chapter": 7, "chapter_name": "信息系统的安全",
     "description": "常见威胁：计算机病毒(自我复制)、木马(伪装有用软件)、蠕虫(网络自动传播)、勒索软件、钓鱼攻击、DDoS攻击。",
     "difficulty": 2},
    {"code": "KP07-02", "name": "加密技术基础", "chapter": 7, "chapter_name": "信息系统的安全",
     "description": "对称加密(如AES)：加解密用同一密钥，速度快。非对称加密(如RSA)：公钥加密、私钥解密，更安全。HTTPS=HTTP+SSL/TLS加密。",
     "difficulty": 4},
    {"code": "KP07-03", "name": "安全防护措施", "chapter": 7, "chapter_name": "信息系统的安全",
     "description": "防护措施：防火墙(过滤网络流量)、杀毒软件、入侵检测系统、数据备份、强密码策略、双因素认证(2FA)。定期更新软件修补漏洞。",
     "difficulty": 2},

    # 考点8: 算法与问题解决
    {"code": "KP08-01", "name": "算法概念与特征", "chapter": 8, "chapter_name": "算法与问题解决",
     "description": "算法是解决问题的步骤序列。五大特征：有穷性、确定性、可行性、输入(≥0个)、输出(≥1个)。算法描述：自然语言、流程图、伪代码。",
     "difficulty": 2},
    {"code": "KP08-02", "name": "常用算法：排序与查找", "chapter": 8, "chapter_name": "算法与问题解决",
     "description": "排序算法：冒泡(O(n²))、选择(O(n²))、插入(O(n²))、快速(O(nlogn))。查找：顺序查找O(n)、二分查找O(logn)(需有序)。",
     "difficulty": 4},
    {"code": "KP08-03", "name": "算法复杂度", "chapter": 8, "chapter_name": "算法与问题解决",
     "description": "时间复杂度衡量算法运行时间随数据规模增长的趋势。常见：O(1)常数、O(logn)对数、O(n)线性、O(n²)平方。空间复杂度衡量内存使用。",
     "difficulty": 4},

    # 考点9: Python基础
    {"code": "KP09-01", "name": "Python基础语法", "chapter": 9, "chapter_name": "Python基础知识",
     "description": "变量无需声明类型，动态类型。基本类型：int、float、str、bool、list、tuple、dict、set。缩进表示代码块，注释用#。",
     "difficulty": 2},
    {"code": "KP09-02", "name": "Python流程控制", "chapter": 9, "chapter_name": "Python基础知识",
     "description": "条件语句：if/elif/else。循环：for in range()、while。控制：break(退出循环)、continue(跳过当前迭代)、pass(占位符)。",
     "difficulty": 3},
    {"code": "KP09-03", "name": "Python函数与模块", "chapter": 9, "chapter_name": "Python基础知识",
     "description": "函数用def定义，return返回值，参数可有默认值。内置函数：print()、input()、len()、range()、type()。模块用import导入。",
     "difficulty": 3},
    {"code": "KP09-04", "name": "Python数据结构操作", "chapter": 9, "chapter_name": "Python基础知识",
     "description": "列表：有序可变，append/remove/sort方法。字典：键值对，{key:value}，get()方法。列表推导式：[x*2 for x in range(5) if x>2]。",
     "difficulty": 3},

    # 考点10: Python第三方库
    {"code": "KP10-01", "name": "NumPy数值计算", "chapter": 10, "chapter_name": "Python第三方库",
     "description": "NumPy提供多维数组ndarray，支持向量化运算。import numpy as np；np.array()创建数组；np.mean()、np.std()统计函数；矩阵运算效率极高。",
     "difficulty": 3},
    {"code": "KP10-02", "name": "Pandas数据分析", "chapter": 10, "chapter_name": "Python第三方库",
     "description": "Pandas核心结构：Series(一维)和DataFrame(二维)。read_csv()读取数据；head()、describe()查看；groupby()分组；dropna()处理缺失值。",
     "difficulty": 4},
    {"code": "KP10-03", "name": "Matplotlib数据可视化", "chapter": 10, "chapter_name": "Python第三方库",
     "description": "import matplotlib.pyplot as plt；plt.plot()折线图；plt.bar()柱状图；plt.pie()饼图；plt.scatter()散点图；plt.show()显示；plt.savefig()保存。",
     "difficulty": 3},
    {"code": "KP10-04", "name": "Turtle图形编程", "chapter": 10, "chapter_name": "Python第三方库",
     "description": "Turtle用于绘图教学。t=turtle.Turtle()；t.forward()前进；t.left()/right()转向；t.penup()/pendown()抬放笔；t.circle()画圆；t.color()设颜色。",
     "difficulty": 2},
]


SAMPLE_QUESTIONS = [
    {
        "kp_code": "KP01-01",
        "q_type": "single",
        "difficulty": 2,
        "stem": "下列关于数据和信息关系的说法，正确的是（  ）",
        "options": {
            "A": "数据就是信息",
            "B": "信息是经过加工处理后有意义的数据",
            "C": "信息是数据的原始形式",
            "D": "数据的价值高于信息"
        },
        "answer": "B",
        "analysis": "数据是对客观事物的原始记录，信息是数据经过处理后具有一定意义的内容。DIKW模型中：数据→信息→知识→智慧，信息是有意义的数据，所以B正确。",
    },
    {
        "kp_code": "KP02-01",
        "q_type": "single",
        "difficulty": 3,
        "stem": "十进制数25转换为二进制数是（  ）",
        "options": {
            "A": "11001",
            "B": "10011",
            "C": "11010",
            "D": "10111"
        },
        "answer": "A",
        "analysis": "25÷2=12余1，12÷2=6余0，6÷2=3余0，3÷2=1余1，1÷2=0余1。从余数从下往上读得11001。验证：16+8+1=25✓",
    },
    {
        "kp_code": "KP08-02",
        "q_type": "single",
        "difficulty": 3,
        "stem": "对于有序数列使用二分查找算法，若数列有1024个元素，最多需要查找（  ）次",
        "options": {
            "A": "10",
            "B": "512",
            "C": "1024",
            "D": "5"
        },
        "answer": "A",
        "analysis": "二分查找时间复杂度O(log₂n)。log₂1024=10，因此最多需要10次比较。这比顺序查找(最多1024次)效率高得多。",
    },
    {
        "kp_code": "KP09-01",
        "q_type": "single",
        "difficulty": 2,
        "stem": "以下Python代码的输出结果是（  ）\n```python\ndata = [1, 2, 3, 4, 5]\nprint(data[1:4])\n```",
        "options": {
            "A": "[1, 2, 3]",
            "B": "[2, 3, 4]",
            "C": "[2, 3, 4, 5]",
            "D": "[1, 2, 3, 4]"
        },
        "answer": "B",
        "analysis": "Python列表切片[start:end]，包含start但不含end。data[1:4]取索引1、2、3的元素，即2、3、4，所以输出[2, 3, 4]。",
    },
    {
        "kp_code": "KP07-02",
        "q_type": "single",
        "difficulty": 4,
        "stem": "以下关于对称加密和非对称加密的说法，正确的是（  ）",
        "options": {
            "A": "对称加密使用两个不同的密钥",
            "B": "RSA是对称加密算法",
            "C": "非对称加密的公钥用于加密，私钥用于解密",
            "D": "对称加密比非对称加密更安全"
        },
        "answer": "C",
        "analysis": "非对称加密使用密钥对：公钥（可公开）用于加密，私钥（自己保管）用于解密。RSA是非对称加密。对称加密(如AES)用同一密钥加解密，速度快但密钥传输有风险。",
    },
    {
        "kp_code": "KP03-01",
        "q_type": "single",
        "difficulty": 2,
        "stem": "人工智能的三要素是（  ）",
        "options": {
            "A": "硬件、软件、网络",
            "B": "数据、算法、算力",
            "C": "传感器、处理器、执行器",
            "D": "输入、处理、输出"
        },
        "answer": "B",
        "analysis": "AI三要素：①数据（AI的'食粮'，提供训练素材）；②算法（AI的'大脑'，如神经网络）；③算力（AI的'肌肉'，提供计算能力）。这三者缺一不可。",
    },
]


async def init_data():
    """初始化数据库基础数据"""
    print("🚀 开始初始化数据库...")

    # 1. 初始化 Tortoise
    await Tortoise.init(config=settings.tortoise_config)
    await Tortoise.generate_schemas(safe=True)
    print("✅ 数据表创建完成")

    # 2. 创建管理员账号
    from app.models.user import User
    admin_exists = await User.exists(username="admin")
    if not admin_exists:
        admin = await User.create(
            username="admin",
            email="admin@gzxxjs.edu.cn",
            hashed_password=get_password_hash("admin123456"),
            real_name="系统管理员",
            role="admin",
        )
        print(f"✅ 管理员账号创建: admin / admin123456")
    else:
        print("ℹ️  管理员账号已存在，跳过")

    # 3. 创建测试教师
    teacher_exists = await User.exists(username="teacher01")
    if not teacher_exists:
        from app.models.user import TeacherProfile
        teacher = await User.create(
            username="teacher01",
            email="teacher01@gzxxjs.edu.cn",
            hashed_password=get_password_hash("teacher123"),
            real_name="张老师",
            role="teacher",
        )
        await TeacherProfile.create(user=teacher, subject="信息技术", title="一级教师")
        print(f"✅ 测试教师账号: teacher01 / teacher123")

    # 4. 创建测试学生
    student_exists = await User.exists(username="student01")
    if not student_exists:
        from app.models.user import StudentProfile
        student = await User.create(
            username="student01",
            email="student01@gzxxjs.edu.cn",
            hashed_password=get_password_hash("student123"),
            real_name="李同学",
            role="student",
        )
        await StudentProfile.create(
            user=student,
            grade="高二",
            difficulty_preference=3,
        )
        print(f"✅ 测试学生账号: student01 / student123")

    # 5. 导入知识点
    from app.models.course import KnowledgePoint
    kp_count = await KnowledgePoint.all().count()
    if kp_count == 0:
        for kp_data in KNOWLEDGE_POINTS_DATA:
            await KnowledgePoint.create(**kp_data)
        print(f"✅ 知识点导入完成: {len(KNOWLEDGE_POINTS_DATA)} 个")
    else:
        print(f"ℹ️  知识点已存在({kp_count}个)，跳过")

    # 6. 导入示例题目
    from app.models.course import Question
    q_count = await Question.all().count()
    if q_count == 0:
        for q_data in SAMPLE_QUESTIONS:
            kp_code = q_data.pop("kp_code")
            kp = await KnowledgePoint.get_or_none(code=kp_code)
            await Question.create(
                knowledge_point=kp,
                source="manual",
                **q_data,
            )
        print(f"✅ 示例题目导入完成: {len(SAMPLE_QUESTIONS)} 道")
    else:
        print(f"ℹ️  题目已存在({q_count}道)，跳过")

    # 7. 创建智能体默认配置
    from app.models.system import AgentConfig
    for agent_name in ["dispatch", "learning", "teaching", "system"]:
        await AgentConfig.get_or_create(
            agent_name=agent_name,
            defaults={
                "model_name": settings.ollama_model,
                "temperature": 0.5,
                "max_tokens": 2048,
                "is_enabled": True,
            }
        )
    print("✅ 智能体配置初始化完成")

    await Tortoise.close_connections()
    print("\n🎉 数据库初始化完成！")
    print("\n📋 测试账号：")
    print("   管理员: admin / admin123456")
    print("   教师:   teacher01 / teacher123")
    print("   学生:   student01 / student123")


if __name__ == "__main__":
    asyncio.run(init_data())
