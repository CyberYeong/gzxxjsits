"""
课程与知识点模型
"""
from tortoise import fields
from tortoise.models import Model


class KnowledgePoint(Model):
    """知识点（对应10大考点）"""

    id = fields.IntField(pk=True)
    code = fields.CharField(max_length=32, unique=True, description="知识点编码 e.g. KP01")
    name = fields.CharField(max_length=128, description="知识点名称")
    chapter = fields.SmallIntField(description="所属考点编号 1-10")
    chapter_name = fields.CharField(max_length=64, description="考点名称")
    description = fields.TextField(default="", description="知识点描述")
    difficulty = fields.SmallIntField(default=3, description="难度等级 1-5")
    prerequisites = fields.JSONField(default=list, description="前置知识点ID列表")
    related_points = fields.JSONField(default=list, description="相关知识点ID列表")
    vector_id = fields.CharField(max_length=128, default="", description="ChromaDB向量ID")
    content_html = fields.TextField(default="", description="HTML格式的知识点内容")
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "knowledge_points"

    def __str__(self) -> str:
        return f"[KP{self.chapter:02d}] {self.name}"


class Question(Model):
    """题库"""

    id = fields.IntField(pk=True)
    knowledge_point = fields.ForeignKeyField(
        "models.KnowledgePoint", related_name="questions", null=True
    )
    q_type = fields.CharField(
        max_length=16, description="题型: single/multiple/fill/code/essay"
    )
    difficulty = fields.SmallIntField(default=3, description="难度 1-5")
    stem = fields.TextField(description="题干")
    options = fields.JSONField(default=list, description="选项列表(选择题)")
    answer = fields.TextField(description="正确答案")
    analysis = fields.TextField(default="", description="解析")
    source = fields.CharField(max_length=64, default="system", description="来源: ai/manual")
    tags = fields.JSONField(default=list, description="标签")
    use_count = fields.IntField(default=0, description="使用次数")
    correct_rate = fields.FloatField(default=0.0, description="正确率统计")
    is_active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "questions"


class LearningResource(Model):
    """教学资源"""

    id = fields.IntField(pk=True)
    title = fields.CharField(max_length=256, description="资源标题")
    resource_type = fields.CharField(
        max_length=32, description="资源类型: html/video/pdf/code/image"
    )
    knowledge_point = fields.ForeignKeyField(
        "models.KnowledgePoint", related_name="resources", null=True
    )
    url = fields.CharField(max_length=512, default="", description="资源URL/MinIO路径")
    content = fields.TextField(default="", description="文本内容(HTML)")
    file_size = fields.IntField(default=0, description="文件大小(bytes)")
    uploader = fields.ForeignKeyField("models.User", related_name="uploaded_resources", null=True)
    review_status = fields.CharField(
        max_length=16, default="approved", description="审核状态: pending/approved/rejected"
    )
    download_count = fields.IntField(default=0)
    tags = fields.JSONField(default=list)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "learning_resources"
