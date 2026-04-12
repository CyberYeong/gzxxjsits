"""
作业与考试模型
"""
from tortoise import fields
from tortoise.models import Model


class Assignment(Model):
    """作业/考试"""

    id = fields.IntField(pk=True)
    title = fields.CharField(max_length=256)
    assign_type = fields.CharField(
        max_length=16, default="homework",
        description="类型: homework/exam/quiz"
    )
    classroom = fields.ForeignKeyField("models.ClassRoom", null=True)
    teacher = fields.ForeignKeyField("models.User", related_name="created_assignments")
    knowledge_points = fields.JSONField(default=list)
    question_ids = fields.JSONField(default=list, description="题目ID列表")
    total_score = fields.FloatField(default=100.0)
    time_limit_minutes = fields.IntField(default=0)
    start_time = fields.DatetimeField(null=True)
    end_time = fields.DatetimeField(null=True)
    description = fields.TextField(default="")
    is_published = fields.BooleanField(default=False)
    auto_grade = fields.BooleanField(default=True, description="AI自动批改")
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    submissions: fields.ReverseRelation["AssignmentSubmission"]

    class Meta:
        table = "assignments"


class AssignmentSubmission(Model):
    """作业提交"""

    id = fields.IntField(pk=True)
    assignment = fields.ForeignKeyField("models.Assignment", related_name="submissions")
    student = fields.ForeignKeyField("models.User", related_name="submissions")
    answers = fields.JSONField(default=dict, description="题目ID->答案 映射")
    score = fields.FloatField(null=True)
    ai_feedback = fields.TextField(default="")
    teacher_comment = fields.TextField(default="")
    status = fields.CharField(
        max_length=16, default="submitted",
        description="状态: submitted/graded/returned"
    )
    submitted_at = fields.DatetimeField(auto_now_add=True)
    graded_at = fields.DatetimeField(null=True)

    class Meta:
        table = "assignment_submissions"
        unique_together = (("assignment", "student"),)
