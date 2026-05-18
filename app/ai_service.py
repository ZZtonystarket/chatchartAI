"""
AI 服务 — 调用 DeepSeek API (Anthropic 兼容协议) 将自然语言转为 Python 可视化代码。

数据流:
    用户 prompt + chart_type → generate_code() → 纯 Python 代码字符串
    → sandbox.execute() → Figure JSON
"""

import os
import re
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from .prompts import MATH_3D_SYSTEM_PROMPT

# ============================================================
# 加载环境变量
# ============================================================
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

# ============================================================
# chart_type → system_prompt 路由表
# ============================================================
PROMPT_MAP: dict[str, str] = {
    "math_3d": MATH_3D_SYSTEM_PROMPT,
    # 后续扩展:
    # "chart_2d": CHART_2D_SYSTEM_PROMPT,
    # "finance": FINANCE_SYSTEM_PROMPT,
    # "geo": GEO_SYSTEM_PROMPT,
}


# ============================================================
# 公共接口
# ============================================================

def generate_code(prompt: str, chart_type: str = "math_3d") -> str:
    """
    调用 DeepSeek API，将用户的自然语言描述转为 Plotly Python 代码。

    参数:
        prompt: 用户的自然语言描述，如 "画一个马鞍面"
        chart_type: 图表类型标识，当前仅支持 "math_3d"

    返回:
        str: 纯 Python 代码字符串（不含 markdown 代码块标记）

    异常:
        ValueError: chart_type 不支持或缺少必要的环境变量配置
        RuntimeError: API 调用失败或响应中无有效内容
    """
    # --- 校验 chart_type ---
    if chart_type not in PROMPT_MAP:
        supported = ", ".join(PROMPT_MAP.keys())
        raise ValueError(
            f"不支持的图表类型: '{chart_type}'。当前仅支持以下类型: {supported}"
        )

    system_prompt = PROMPT_MAP[chart_type]

    # --- 读取环境变量 ---
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL")
    model = os.getenv("DEEPSEEK_MODEL")

    if not api_key:
        raise ValueError(
            "缺少 DEEPSEEK_API_KEY 环境变量。请在 D:/Chat2ChartAI/.env 文件中配置。"
        )
    if not base_url:
        raise ValueError(
            "缺少 DEEPSEEK_BASE_URL 环境变量。请在 D:/Chat2ChartAI/.env 文件中配置。"
        )
    if not model:
        raise ValueError(
            "缺少 DEEPSEEK_MODEL 环境变量。请在 D:/Chat2ChartAI/.env 文件中配置。"
        )

    # --- 创建客户端 ---
    client = anthropic.Anthropic(
        api_key=api_key,
        base_url=base_url,
    )

    # --- 调用 API ---
    try:
        response = client.messages.create(
            model=model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": prompt}
            ],
        )
    except anthropic.APIStatusError as e:
        raise RuntimeError(
            f"DeepSeek API 返回错误 (HTTP {e.status_code}): {e.message}"
        ) from e
    except anthropic.APIConnectionError as e:
        raise RuntimeError(
            f"无法连接到 DeepSeek API ({base_url})，请检查网络连接或 DEEPSEEK_BASE_URL 配置。\n详情: {e}"
        ) from e
    except anthropic.APITimeoutError as e:
        raise RuntimeError(
            f"DeepSeek API 请求超时，请稍后重试。\n详情: {e}"
        ) from e
    except anthropic.APIError as e:
        raise RuntimeError(
            f"DeepSeek API 调用失败: {e}"
        ) from e

    # --- 提取响应文本（DeepSeek V4 返回 ThinkingBlock + TextBlock） ---
    try:
        raw_text = None
        for block in response.content:
            if getattr(block, 'type', None) == 'text':
                raw_text = block.text
                break
        if raw_text is None:
            raise ValueError("未找到 text 类型的 content block")
    except (IndexError, AttributeError) as e:
        raise RuntimeError(
            f"API 响应格式异常：未获取到有效文本内容。\n原始响应: {response.content}"
        ) from e

    if not raw_text or not raw_text.strip():
        raise RuntimeError("API 返回了空内容，请重试。")

    # --- 提取 Python 代码块 ---
    return _extract_code(raw_text)


# ============================================================
# 内部辅助函数
# ============================================================

def _extract_code(text: str) -> str:
    """
    从 LLM 返回文本中提取 Python 代码。

    优先匹配 ```python ... ``` 格式的代码块。
    如果没有代码块标记，直接返回原始文本（去首尾空白）。
    """
    # 尝试匹配 ```python ... ``` 格式
    match = re.search(r"```python\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()

    # 尝试匹配 ``` ... ``` 格式（无语言标记）
    match = re.search(r"```\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        code = match.group(1).strip()
        # 如果内容看起来像 Python 代码就返回，否则返回整个文本
        if _looks_like_python(code):
            return code

    # 兜底：直接返回去除首尾空白的原始文本
    return text.strip()


def _looks_like_python(text: str) -> bool:
    """简单启发：检查文本是否包含典型的 Python 特征。"""
    indicators = [
        "import ",
        "from ",
        "def ",
        "fig =",
        "go.",
        "np.",
        "math.",
        "=",
    ]
    return any(indicator in text for indicator in indicators)
