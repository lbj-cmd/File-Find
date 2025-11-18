Write-Host "正在启动 File-Find 应用程序..." -ForegroundColor Green

# 设置执行策略（仅在当前进程有效）
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force

# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 运行应用程序
python "File-Find.py"