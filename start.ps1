# ==============================================================
# 高中信息技术智能辅导系统 - 一键启动脚本
# 使用方法: PowerShell -ExecutionPolicy Bypass -File .\start.ps1
# ==============================================================

param(
    [string]$Mode = "all",   # all | frontend | backend
    [switch]$Init             # 是否初始化数据库
)

$VENV_PYTHON = "I:\TXClaw\gzxxjsits\.venv\Scripts\python.exe"
$BACKEND_DIR = "I:\TXClaw\gzxxjsits\backend"
$FRONTEND_DIR = "I:\TXClaw\gzxxjsits\frontend"

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  高中信息技术智能辅导系统 启动脚本" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Python 虚拟环境
if (-not (Test-Path $VENV_PYTHON)) {
    Write-Host "[1/5] 创建 Python 虚拟环境..." -ForegroundColor Yellow
    $PY311 = "C:\Users\admin\.workbuddy\binaries\python\versions\3.11.9\python.exe"
    if (Test-Path $PY311) {
        & $PY311 -m venv "I:\TXClaw\gzxxjsits\.venv"
    } else {
        Write-Host "  [ERR] 未找到 Python 3.11.9，请手动创建虚拟环境" -ForegroundColor Red
        exit 1
    }
}
Write-Host "[1/5] Python 环境: OK ($VENV_PYTHON)" -ForegroundColor Green

# 检查后端依赖
Write-Host "[2/5] 检查后端依赖..." -ForegroundColor Yellow
$deps = & $VENV_PYTHON -c "import fastapi, tortoise, langchain; print('ok')" 2>&1
if ($deps -notmatch "ok") {
    Write-Host "  安装后端依赖..." -ForegroundColor Yellow
    Set-Location $BACKEND_DIR
    & $VENV_PYTHON -m pip install -r requirements.txt -q
}
Write-Host "[2/5] 后端依赖: OK" -ForegroundColor Green

# 检查 MySQL
Write-Host "[3/5] 检查 MySQL 状态..." -ForegroundColor Yellow
$mysqlSvc = Get-Service -Name "MySQL80" -ErrorAction SilentlyContinue
if ($mysqlSvc -and $mysqlSvc.Status -eq "Running") {
    Write-Host "[3/5] MySQL80: Running" -ForegroundColor Green
} else {
    Write-Host "  [WARN] MySQL80 服务未运行，尝试启动..." -ForegroundColor Yellow
    Start-Service MySQL80 -ErrorAction SilentlyContinue
    Start-Sleep 3
    $mysqlSvc = Get-Service -Name "MySQL80" -ErrorAction SilentlyContinue
    if ($mysqlSvc -and $mysqlSvc.Status -eq "Running") {
        Write-Host "[3/5] MySQL80: Started" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] MySQL80 启动失败，后端将以降级模式运行" -ForegroundColor Yellow
    }
}

# 检查 Redis
Write-Host "[4/5] 检查 Redis 状态..." -ForegroundColor Yellow
$redisPort = netstat -ano | findstr ":6379"
if ($redisPort) {
    Write-Host "[4/5] Redis: Running (port 6379)" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Redis 未运行，缓存功能将不可用" -ForegroundColor Yellow
    Write-Host "  提示：可运行 docker-compose up -d redis 启动 Redis" -ForegroundColor Gray
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  启动服务" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

if ($Init) {
    Write-Host "初始化数据库..." -ForegroundColor Yellow
    Set-Location $BACKEND_DIR
    & $VENV_PYTHON scripts/init_data.py
    Write-Host ""
}

# 启动后端
if ($Mode -eq "all" -or $Mode -eq "backend") {
    Write-Host "启动后端服务 (http://localhost:8000)..." -ForegroundColor Cyan
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$BACKEND_DIR'; & '$VENV_PYTHON' -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" -WindowStyle Normal
    Write-Host "  [OK] 后端进程已启动，等待3秒..." -ForegroundColor Green
    Start-Sleep 3
}

# 启动前端
if ($Mode -eq "all" -or $Mode -eq "frontend") {
    Write-Host "启动前端服务 (http://localhost:5173)..." -ForegroundColor Cyan
    $npmPort = netstat -ano | findstr ":5173"
    if ($npmPort) {
        Write-Host "  [INFO] 前端已在运行" -ForegroundColor Yellow
    } else {
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$FRONTEND_DIR'; npm run dev" -WindowStyle Normal
        Write-Host "  [OK] 前端进程已启动" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  系统启动完成！" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "  前端地址: http://localhost:5173" -ForegroundColor White
Write-Host "  后端API:  http://localhost:8000/api/docs" -ForegroundColor White
Write-Host "  健康检查: http://localhost:8000/api/health" -ForegroundColor White
Write-Host ""
Write-Host "  测试账号:" -ForegroundColor Gray
Write-Host "    学生: student01 / student123" -ForegroundColor Gray
Write-Host "    教师: teacher01 / teacher123" -ForegroundColor Gray
Write-Host "    管理: admin / admin123456" -ForegroundColor Gray
Write-Host ""
