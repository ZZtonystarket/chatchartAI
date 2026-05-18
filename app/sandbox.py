"""
沙箱执行器 — 在受限环境中执行 LLM 生成的 Python 代码，返回 Plotly Figure JSON。

安全策略:
- 白名单模块导入（仅允许 numpy, math, plotly, pandas）
- 移除危险内置函数（exec, eval, compile, open, input, __import__）
- 5 秒超时限制（concurrent.futures）
"""

import builtins
import concurrent.futures
import re
from typing import Any

# ============================================================
# 模块白名单
# ============================================================
ALLOWED_MODULES: set[str] = {
    "plotly.graph_objects",
    "plotly",
    "numpy",
    "math",
    "pandas",
}

# 危险内置函数，从沙箱中移除
DANGEROUS_BUILTINS: set[str] = {
    "exec",
    "eval",
    "compile",
    "open",
    "input",
    "__import__",
}

_original_import = builtins.__import__


def _safe_import(name: str, *args: Any, **kwargs: Any) -> Any:
    """白名单导入拦截器：仅允许导入白名单中的模块。"""
    # 提取顶层包名（如 "plotly.graph_objects" → "plotly"）
    top_level = name.split(".")[0]
    if name not in ALLOWED_MODULES and top_level not in ALLOWED_MODULES:
        raise ImportError(f"安全限制：不允许导入模块 '{name}'，仅允许使用 numpy, math, plotly, pandas")
    return _original_import(name, *args, **kwargs)


# ============================================================
# 受限执行环境构建
# ============================================================

def _build_restricted_builtins() -> dict[str, Any]:
    """构建受限的 __builtins__ 字典，移除危险函数并替换 __import__。"""
    restricted: dict[str, Any] = {}
    for key, value in vars(builtins).items():
        if key not in DANGEROUS_BUILTINS:
            restricted[key] = value
    restricted["__import__"] = _safe_import
    return restricted


def _build_restricted_globals() -> dict[str, Any]:
    """构建 exec 使用的受限全局命名空间。"""
    return {"__builtins__": _build_restricted_builtins()}


def _extract_figure_json(local_vars: dict[str, Any]) -> str:
    """从 exec 局部变量中提取 Figure 对象并序列化为 JSON。"""
    fig = local_vars.get("fig")
    if fig is None:
        raise ValueError(
            "未找到 'fig' 对象。请确保代码中创建了 plotly.graph_objects.Figure 实例，"
            "并赋值给变量名 'fig'。例如: fig = go.Figure(...)"
        )
    # 类型检查
    if not hasattr(fig, "to_json"):
        raise TypeError(
            f"变量 'fig' 不是 plotly Figure 对象（类型为 {type(fig).__name__}），"
            "无法调用 to_json() 方法。请检查代码是否正确创建了 go.Figure 实例。"
        )
    return fig.to_json()


def _sanitize_code(code: str) -> str:
    """
    预处理代码：移除可能的 markdown 代码块标记，确保拿到纯 Python 代码。

    这是兜底逻辑：正常情况下 ai_service 已经提取了纯代码，
    但如果有人直接调用 sandbox.execute 传入了 markdown，这里做兼容处理。
    """
    # 尝试匹配 ```python ... ``` 代码块
    match = re.search(r"```python\s*\n(.*?)\n\s*```", code, re.DOTALL)
    if match:
        return match.group(1)
    # 尝试匹配 ``` ... ```（无语言标记）
    match = re.search(r"```\s*\n(.*?)\n\s*```", code, re.DOTALL)
    if match:
        return match.group(1)
    return code


def _do_exec(code: str) -> dict[str, Any]:
    """在受限命名空间中执行代码，返回 Figure JSON。"""
    sanitized = _sanitize_code(code)

    # 预注入模块到局部变量（这些变量在 exec 前就存在）
    import plotly.graph_objects as go
    import numpy as np
    import math

    # 预置局部变量 —— AI 生成的代码可以直接使用 go, np, math
    local_vars: dict[str, Any] = {
        "go": go,
        "np": np,
        "math": math,
    }

    restricted_globals = _build_restricted_globals()

    # 在受限环境中执行代码
    exec(sanitized, restricted_globals, local_vars)

    # 提取 Figure JSON
    figure_json = _extract_figure_json(local_vars)
    return {"success": True, "figure_json": figure_json, "error": None}


# ============================================================
# 公共接口
# ============================================================

def execute(code: str) -> dict[str, Any]:
    """
    在沙箱中执行 Python 代码，返回 Plotly Figure JSON。

    参数:
        code: 要执行的 Python 代码字符串（由 AI 生成）

    返回:
        dict:
            - 成功: {"success": True, "figure_json": "<JSON 字符串>", "error": None}
            - 失败: {"success": False, "figure_json": None, "error": "<中文错误描述>"}

    安全特性:
        - 白名单模块导入（numpy, math, plotly, pandas）
        - 危险内置函数被移除
        - 5 秒超时
        - 所有异常被捕获并返回中文描述
    """
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(_do_exec, code)
        try:
            return future.result(timeout=5)
        except concurrent.futures.TimeoutError:
            return {
                "success": False,
                "figure_json": None,
                "error": "代码执行超时（超过 5 秒限制），请简化数学表达式或减少采样点数。",
            }
        except ImportError as e:
            return {
                "success": False,
                "figure_json": None,
                "error": f"模块导入被拒绝: {e}",
            }
        except SyntaxError as e:
            return {
                "success": False,
                "figure_json": None,
                "error": f"代码语法错误（第 {e.lineno} 行）: {e.msg}",
            }
        except ValueError as e:
            return {
                "success": False,
                "figure_json": None,
                "error": str(e),
            }
        except TypeError as e:
            return {
                "success": False,
                "figure_json": None,
                "error": str(e),
            }
        except NameError as e:
            return {
                "success": False,
                "figure_json": None,
                "error": f"变量未定义: {e}。请检查是否拼写错误或缺少必要的变量声明。",
            }
        except ZeroDivisionError:
            return {
                "success": False,
                "figure_json": None,
                "error": "数学错误：除零异常，请检查函数定义域是否包含使分母为零的值。",
            }
        except Exception as e:
            return {
                "success": False,
                "figure_json": None,
                "error": f"代码执行异常: {type(e).__name__}: {e}",
            }
