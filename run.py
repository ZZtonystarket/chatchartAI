import sys
import os

# 将项目根目录加入 sys.path（基于本文件位置）
_project_root = os.path.dirname(os.path.abspath(__file__))

# --------------- 自动激活 venv ---------------
# 如果当前 Python 不在项目 venv 中，自动切换到 venv 的 Python 并重新执行。
# 这样无论是否手动激活 venv，python run.py 都能正常工作。
_venv_python = os.path.join(_project_root, "venv", "Scripts", "python.exe")
if os.path.exists(_venv_python) and sys.executable.lower() != _venv_python.lower():
    os.execv(_venv_python, [_venv_python] + sys.argv)

sys.path.insert(0, _project_root)

import uvicorn
from dotenv import load_dotenv

# 加载项目根目录的 .env
load_dotenv(os.path.join(_project_root, ".env"))

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8201, reload=True)
