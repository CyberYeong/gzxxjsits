"""
系统管理模型
"""
from tortoise import fields
from tortoise.models import Model


class SystemConfig(Model):
    """系统配置表"""

    id = fields.IntField(pk=True)
    key = fields.CharField(max_length=128, unique=True)
    value = fields.TextField()
    description = fields.CharField(max_length=256, default="")
    updated_by = fields.ForeignKeyField("models.User", null=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "system_configs"


class SystemLog(Model):
    """操作审计日志"""

    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField("models.User", null=True)
    action = fields.CharField(max_length=128, description="操作类型")
    resource = fields.CharField(max_length=128, default="", description="操作资源")
    detail = fields.JSONField(default=dict, description="操作详情")
    ip_address = fields.CharField(max_length=64, default="")
    agent_type = fields.CharField(max_length=32, default="", description="处理智能体")
    latency_ms = fields.IntField(default=0, description="耗时毫秒")
    status = fields.CharField(max_length=16, default="success")
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "system_logs"


class AgentConfig(Model):
    """智能体配置"""

    id = fields.IntField(pk=True)
    agent_name = fields.CharField(max_length=64, unique=True, description="智能体名称")
    model_name = fields.CharField(max_length=128, description="使用的模型")
    temperature = fields.FloatField(default=0.5)
    max_tokens = fields.IntField(default=2048)
    system_prompt = fields.TextField(default="", description="系统提示词")
    is_enabled = fields.BooleanField(default=True)
    extra_config = fields.JSONField(default=dict)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "agent_configs"
