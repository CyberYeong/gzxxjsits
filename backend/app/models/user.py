"""
用户模型
"""
from tortoise import fields
from tortoise.models import Model


class User(Model):
    """用户表：学生 / 教师 / 管理员"""

    id = fields.IntField(pk=True)
    username = fields.CharField(max_length=64, unique=True, description="登录用户名")
    email = fields.CharField(max_length=128, unique=True, description="邮箱")
    hashed_password = fields.CharField(max_length=256, description="加密密码")
    real_name = fields.CharField(max_length=64, default="", description="真实姓名")
    role = fields.CharField(
        max_length=16,
        default="student",
        description="角色: student/teacher/admin",
    )
    avatar = fields.CharField(max_length=512, default="", description="头像URL")
    is_active = fields.BooleanField(default=True, description="是否启用")
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    # 反向关联
    student_profile: fields.ReverseRelation["StudentProfile"]
    teacher_profile: fields.ReverseRelation["TeacherProfile"]
    class_memberships: fields.ReverseRelation["ClassMember"]

    class Meta:
        table = "users"

    def __str__(self) -> str:
        return f"{self.real_name}({self.role})"


class StudentProfile(Model):
    """学生画像扩展信息"""

    id = fields.IntField(pk=True)
    user = fields.OneToOneField("models.User", related_name="student_profile")
    grade = fields.CharField(max_length=16, default="", description="年级")
    cognitive_style = fields.CharField(
        max_length=32, default="balanced", description="认知风格: visual/verbal/balanced"
    )
    difficulty_preference = fields.SmallIntField(default=2, description="难度偏好 1-5")
    total_study_time = fields.IntField(default=0, description="累计学习时长(分钟)")
    overall_score = fields.FloatField(default=0.0, description="综合得分(0-100)")
    weak_points = fields.JSONField(default=list, description="薄弱知识点ID列表")
    mastered_points = fields.JSONField(default=list, description="已掌握知识点ID列表")
    learning_path = fields.JSONField(default=list, description="当前学习路径")
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "student_profiles"


class TeacherProfile(Model):
    """教师扩展信息"""

    id = fields.IntField(pk=True)
    user = fields.OneToOneField("models.User", related_name="teacher_profile")
    subject = fields.CharField(max_length=64, default="信息技术", description="任课科目")
    title = fields.CharField(max_length=32, default="", description="职称")
    bio = fields.TextField(default="", description="简介")
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "teacher_profiles"


class ClassRoom(Model):
    """班级"""

    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=64, description="班级名称")
    teacher = fields.ForeignKeyField("models.User", related_name="teaching_classes")
    description = fields.TextField(default="")
    is_active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    members: fields.ReverseRelation["ClassMember"]

    class Meta:
        table = "classrooms"


class ClassMember(Model):
    """班级成员关联"""

    id = fields.IntField(pk=True)
    classroom = fields.ForeignKeyField("models.ClassRoom", related_name="members")
    user = fields.ForeignKeyField("models.User", related_name="class_memberships")
    joined_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "class_members"
        unique_together = (("classroom", "user"),)
