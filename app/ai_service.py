"""
AI 服务 — 调用 DeepSeek API (Anthropic 兼容协议) 将自然语言转为 Python 可视化代码。

数据流:
    用户 prompt + chart_type → generate_code() → 纯 Python 代码字符串
    → sandbox.execute() → Figure JSON
"""

import os
import re
import functools
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from .prompts import MATH_3D_SYSTEM_PROMPT, WAVE_ANIM_SYSTEM_PROMPT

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
    "wave_anim": WAVE_ANIM_SYSTEM_PROMPT,
}

# ============================================================
# 全局复用的 API 客户端（模块加载时创建一次，避免每次请求都建连）
# ============================================================
_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is not None:
        return _client

    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL")
    if not api_key or not base_url:
        raise ValueError(
            "缺少 DEEPSEEK_API_KEY 或 DEEPSEEK_BASE_URL 环境变量。"
            "请在 .env 文件中配置。"
        )

    _client = anthropic.Anthropic(
        api_key=api_key,
        base_url=base_url,
        timeout=180.0,          # 波动动画生成可能需要 60 秒以上，设宽裕一点
        max_retries=1,           # 失败重试 1 次
    )
    return _client


# ============================================================
# 公共接口
# ============================================================

@functools.lru_cache(maxsize=128)
def generate_code(prompt: str, chart_type: str = "math_3d") -> str:
    """
    调用 DeepSeek API，将用户的自然语言描述转为 Plotly Python 代码。

    参数:
        prompt: 用户的自然语言描述，如 "画一个马鞍面"
        chart_type: 图表类型标识，当前仅支持 "math_3d"

    返回:
        str: 纯 Python 代码字符串（不含 markdown 代码块标记）

    结果会按 (prompt, chart_type) 缓存，重复请求直接命中缓存。
    """
    # --- 校验 chart_type ---
    if chart_type not in PROMPT_MAP:
        supported = ", ".join(PROMPT_MAP.keys())
        raise ValueError(
            f"不支持的图表类型: '{chart_type}'。当前仅支持以下类型: {supported}"
        )

    system_prompt = PROMPT_MAP[chart_type]

    client = _get_client()
    model = os.getenv("DEEPSEEK_MODEL", "***")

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
            f"无法连接到 DeepSeek API，请检查网络连接。\n详情: {e}"
        ) from e
    except anthropic.APITimeoutError as e:
        raise RuntimeError(
            f"DeepSeek API 请求超时（30秒），请稍后重试。\n详情: {e}"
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
    从 DeepSeek 返回文本中提取 Python 代码。

    优先匹配 ```python ... ``` 格式的代码块。
    如果没有代码块标记，直接返回原始文本（去首尾空白）。
    """
    match = re.search(r"```python\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()

    match = re.search(r"```\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        code = match.group(1).strip()
        if _looks_like_python(code):
            return code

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


# ============================================================
# 缓存管理（调试用）
# ============================================================

def cache_clear() -> int:
    """清空代码生成缓存，返回清空前的缓存条目数。"""
    info = generate_code.cache_info()
    generate_code.cache_clear()
    info = info.hits + info.misses  # approximate
    return info


def cache_info() -> dict:
    """获取缓存统计信息。"""
    info = generate_code.cache_info()
    return {
        "hits": info.hits,
        "misses": info.misses,
        "currsize": info.currsize,
        "maxsize": info.maxsize,
    }
