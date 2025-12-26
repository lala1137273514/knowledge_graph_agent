@echo off
chcp 65001 > nul
echo ============================================
echo    商机知识图谱 - Neo4j 版本启动脚本
echo ============================================
echo.

cd /d "%~dp0"

echo [1/5] 检查 Docker 是否运行...
docker info > nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker 未运行，请先启动 Docker Desktop
    pause
    exit /b 1
)
echo ✅ Docker 正在运行

echo.
echo [2/5] 启动 Neo4j 容器...
docker-compose up -d
if %errorlevel% neq 0 (
    echo ❌ Neo4j 启动失败
    pause
    exit /b 1
)
echo ✅ Neo4j 容器已启动

echo.
echo [3/5] 等待 Neo4j 就绪...
set MAX_RETRIES=30
set RETRY_COUNT=0

:CHECK_LOOP
set /a RETRY_COUNT+=1
echo    尝试连接 Neo4j (%RETRY_COUNT%/%MAX_RETRIES%)...
curl -s -o nul -w "%%{http_code}" http://localhost:7474 | findstr /r "200" > nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Neo4j 已就绪
    goto :NEO4J_READY
)
if %RETRY_COUNT% geq %MAX_RETRIES% (
    echo ⚠ Neo4j 可能未完全就绪，但继续执行...
    goto :NEO4J_READY
)
timeout /t 2 /nobreak > nul
goto :CHECK_LOOP

:NEO4J_READY
echo.
echo [4/5] 安装 Python 依赖...
pip install neo4j pandas fastapi uvicorn -q
echo ✅ 依赖安装完成

echo.
echo [5/5] 检查数据是否已导入...
python -c "from neo4j_graph_tools import get_dashboard_stats; stats = get_dashboard_stats(); print(f'公司数: {stats.get(\"total_companies\", 0)}')" 2>nul
if %errorlevel% neq 0 (
    echo ⚠ 数据检查失败，可能需要运行 neo4j_builder.py 导入数据
)

echo.
echo ============================================
echo    ✅ 启动完成!
echo ============================================
echo.
echo Neo4j 浏览器:  http://localhost:7474
echo 用户名:        neo4j
echo 密码:          password123
echo.
echo API 服务启动命令:
echo   python -m uvicorn server_api_neo4j:app --port 8001 --reload
echo.
echo 快捷操作:
echo   [1] 导入数据:  python neo4j_builder.py
echo   [2] 启动API:   python -m uvicorn server_api_neo4j:app --port 8001
echo   [3] 测试工具:  python neo4j_graph_tools.py
echo.

set /p CHOICE=是否立即启动 API 服务? (Y/N): 
if /i "%CHOICE%"=="Y" (
    echo.
    echo 🚀 启动 API 服务 (端口 8001)...
    python -m uvicorn server_api_neo4j:app --port 8001 --reload
) else (
    echo.
    echo 稍后可手动启动: python -m uvicorn server_api_neo4j:app --port 8001
    pause
)
