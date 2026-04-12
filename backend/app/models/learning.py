"""
学习记录模型
"""
from tortoise import fields
from tortoise.models import Model


class LearningRecord(Model):
    """学习行为记录"""

    id = fields.IntField(pk=True)
    student = fields.ForeignKeyField("models.User", related_name="learning_records")
    knowledge_point = fields.ForeignKeyField("models.KnowledgePoint", null=True)
    resource = fields.ForeignKeyField("models.LearningResource", null=True)
    action = fields.CharField(
        max_length=32,
        description="行为: view/practice/complete/skip",
    )
    duration_seconds = fields.IntField(default=0, description="学习时长(秒)")
    progress = fields.FloatField(default=0.0, description="进度百分比 0-100")
    mastery_level = fields.SmallIntField(default=0, description="掌握程度 0-5")
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "learning_records"


class PracticeSession(Model):
    """练习会话"""

    id = fields.IntField(pk=True)
    student = fields.ForeignKeyField("models.User", related_name="practice_sessions")
    session_type = fields.CharField(
        max_length=16, default="practice", description="类型: practice/exam/homework"
    )
    title = fields.CharField(max_length=128, default="", description="练习标题")
    knowledge_points = fields.JSONField(default=list, description="涵盖知识点ID")
    total_questions = fields.IntField(default=0)
    answered_questions = fields.IntField(default=0)
    correct_count = fields.IntField(default=0)
    score = fields.FloatField(default=0.0)
    status = fields.CharField(
        max_length=16, default="in_progress", description="状态: in_progress/completed"
    )
    time_limit_minutes = fields.IntField(default=0, description="时间限制(0=不限)")
    start_time = fields.DatetimeField(auto_now_add=True)
    end_time = fields.DatetimeField(null=True)

    answers: fields.ReverseRelation["PracticeAnswer"]

    class Meta:
        table = "practice_sessions"


class PracticeAnswer(Model):
    """练习答案记录"""

    id = fields.IntField(pk=True)
    session = fields.ForeignKeyField("models.PracticeSession", related_name="answers")
    question = fields.ForeignKeyField("models.Question")
    student_answer = fields.TextField(description="学生答案")
    is_correct = fields.BooleanField(default=False)
    score = fields.FloatField(default=0.0)
    ai_feedback = fields.TextField(default="", description="AI点评")
    time_spent_seconds = fields.IntField(default=0)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "practice_answers"


class LearningPath(Model):
    """个性化学习路径"""

    id = fields.IntField(pk=True)
    student = fields.ForeignKeyField("models.User", related_name="learning_paths")
    title = fields.CharField(max_length=128, default="个性化学习路径")
    target_exam_date = fields.DateField(null=True, description="目标考试日期")
    path_nodes = fields.JSONField(default=list, description="路径节点列表")
    current_node_index = fields.IntField(default=0)
    completion_rate = fields.FloatField(default=0.0)
    is_active = fields.BooleanField(default=True)
    generated_by_ai = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "learning_paths"


class ChatMessage(Model):
    """AI对话记录"""

    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField("models.User", related_name="chat_messages")
    session_id = fields.CharField(max_length=64, description="会话ID")
    role = fields.CharField(max_length=16, description="角色: user/assistant/system")
    content = fields.TextField(description="消息内容")
    agent_type = fields.CharField(
        max_length=32, default="dispatch",
        description="处理智能体: dispatch/learning/teaching/system"
    )
    tokens_used = fields.IntField(default=0)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "chat_messages"
