# ============================================================
# qjnxits Docker 部署后初始化脚本 (Windows PowerShell)
# ============================================================

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  qjnxits Docker 部署后初始化" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan

# 等待后端健康
Write-Host ""
Write-Host "[1/3] 等待后端服务就绪..." -ForegroundColor Yellow

$maxRetries = 60
$ready = $false
for ($i = 1; $i -le $maxRetries; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8888/api/health" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-Host "后端服务已就绪" -ForegroundColor Green
            $ready = $true
            break
        }
    }
    catch {
        Write-Host "   等待中... ($i/$maxRetries)" -ForegroundColor DarkGray
        Start-Sleep -Seconds 2
    }
}

if (-not $ready) {
    Write-Host "后端服务启动超时（120s），请检查日志：docker logs qjnxits-backend" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "[2/3] 数据库表已由后端自动创建" -ForegroundColor Green
Write-Host "[3/3] 创建测试账号..." -ForegroundColor Yellow

docker exec qjnxits-backend python -c @"
import asyncio, sys
sys.path.insert(0, '/app')

async def main():
    from app.core.security import get_password_hash
    from app.models.user import User

    admin_exists = await User.filter(username='admin').exists()
    if not admin_exists:
        await User.create(
            username='admin', email='admin@qjnxits.com',
            password_hash=get_password_hash('admin123456'),
            role='admin', display_name='系统管理员', is_active=True
        )
        print('管理员账号已创建 (admin / admin123456)')
    else:
        print('管理员账号已存在，跳过')

    for uname, email, display in [
        ('teacher01', 'teacher01@qjnxits.com', '张老师'),
        ('teacher02', 'teacher02@qjnxits.com', '李老师'),
        ('teacher03', 'teacher03@qjnxits.com', '王老师'),
    ]:
        exists = await User.filter(username=uname).exists()
        if not exists:
            await User.create(
                username=uname, email=email,
                password_hash=get_password_hash('teacher123'),
                role='teacher', display_name=display, is_active=True
            )
            print(f'教师账号已创建 ({uname} / teacher123)')

    for i in range(1, 4):
        uname = f'student0{i}'
        exists = await User.filter(username=uname).exists()
        if not exists:
            await User.create(
                username=uname, email=f'{uname}@qjnxits.com',
                password_hash=get_password_hash('student123'),
                role='student', display_name=f'测试学生{i}', is_active=True
            )
            print(f'学生账号已创建 ({uname} / student123)')

asyncio.run(main())
"@ 2>&1

Write-Host ""
Write-Host "=========================================" -ForegroundColor Green
Write-Host "  初始化完成！" -ForegroundColor Green
Write-Host ""
Write-Host "  访问地址: http://localhost:8080" -ForegroundColor Cyan
Write-Host ""
Write-Host "  测试账号:" -ForegroundColor White
Write-Host "    管理员: admin / admin123456"
Write-Host "    教师:   teacher01 / teacher123"
Write-Host "    学生:   student01 / student123"
Write-Host ""
Write-Host "  导入真题题库:" -ForegroundColor Yellow
Write-Host "    docker exec qjnxits-backend python -c \"
Write-Host '      import sys; sys.path.insert(0, "/app"); exec(open("/app/scripts/import_exams.py").read())'
Write-Host '    "'
Write-Host "=========================================" -ForegroundColor Green
