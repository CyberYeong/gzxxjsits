#!/bin/bash
# ============================================================
# Docker 部署后初始化脚本
# 功能：等待 MySQL 就绪 → 自动建表 → 导入测试数据
# ============================================================

set -e

echo "========================================="
echo "  qjnxits Docker 部署后初始化"
echo "========================================="

# 等待后端健康
echo ""
echo "[1/3] 等待后端服务就绪..."
for i in $(seq 1 60); do
    if curl -sf http://localhost:8888/api/health > /dev/null 2>&1; then
        echo "✅ 后端服务已就绪"
        break
    fi
    if [ $i -eq 60 ]; then
        echo "❌ 后端服务启动超时（60s），请检查日志：docker logs qjnxits-backend"
        exit 1
    fi
    echo "   等待中... ($i/60)"
    sleep 2
done

# 后端启动时已经通过 Tortoise 自动建表（generate_schemas）
echo ""
echo "[2/3] 数据库表已由后端自动创建（Tortoise ORM generate_schemas）"
echo "✅ 跳过手动建表"

# 运行数据导入
echo ""
echo "[3/3] 导入测试数据（题库+演示数据）..."
docker exec qjnxits-backend python -c "
import asyncio
import sys
sys.path.insert(0, '/app')

async def main():
    from app.core.security import get_password_hash
    from app.models.user import User
    
    # 创建管理员
    admin_exists = await User.filter(username='admin').exists()
    if not admin_exists:
        await User.create(
            username='admin',
            email='admin@qjnxits.com',
            password_hash=get_password_hash('admin123456'),
            role='admin',
            display_name='系统管理员',
            is_active=True
        )
        print('✅ 管理员账号已创建 (admin / admin123456)')
    else:
        print('ℹ️  管理员账号已存在，跳过')

    # 创建教师
    for uname, email, display in [
        ('teacher01', 'teacher01@qjnxits.com', '张老师'),
        ('teacher02', 'teacher02@qjnxits.com', '李老师'),
        ('teacher03', 'teacher03@qjnxits.com', '王老师'),
    ]:
        exists = await User.filter(username=uname).exists()
        if not exists:
            await User.create(
                username=uname,
                email=email,
                password_hash=get_password_hash('teacher123'),
                role='teacher',
                display_name=display,
                is_active=True
            )
            print(f'✅ 教师账号已创建 ({uname} / teacher123)')
    
    # 创建学生
    for i in range(1, 4):
        uname = f'student0{i}'
        email = f'{uname}@qjnxits.com'
        display = f'测试学生{i}'
        exists = await User.filter(username=uname).exists()
        if not exists:
            await User.create(
                username=uname,
                email=email,
                password_hash=get_password_hash('student123'),
                role='student',
                display_name=display,
                is_active=True
            )
            print(f'✅ 学生账号已创建 ({uname} / student123)')

asyncio.run(main())
" 2>&1

echo ""
echo "========================================="
echo "  ✅ 初始化完成！"
echo ""
echo "  访问地址: http://localhost:8080"
echo ""
echo "  测试账号:"
echo "    管理员: admin / admin123456"
echo "    教师:   teacher01 / teacher123"
echo "    学生:   student01 / student123"
echo ""
echo "  如需导入真题题库，请在后端容器中运行："
echo "    docker exec qjnxits-backend python scripts/import_exams.py"
echo ""
echo "  如需生成演示数据，请运行："
echo "    docker exec qjnxits-backend python scripts/generate_mock_data.py"
echo "========================================="
