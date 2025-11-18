@echo off
echo 正在启动 File-Find 应用程序...

REM 激活虚拟环境
call venv\Scripts\activate

REM 运行应用程序
python "File-Find.py"

pause