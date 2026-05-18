# Chat2Chart AI

> 用自然语言生成数学可视化 — 输入数学描述，AI 自动生成 Plotly 3D 交互图表

## 工程结构

```
Chat2ChartAI/
├── run.py                  # 一键启动（端口 8201）
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量模板
├── app/
│   ├── main.py             # FastAPI 入口 + API 路由
│   ├── ai_service.py       # DeepSeek V4 AI 服务（Anthropic SDK）
│   ├── sandbox.py           # 安全代码执行引擎（白名单 + 5s 超时）
│   ├── prompts/
│   │   ├── __init__.py
│   │   └── math_3d.py      # 数学 3D 可视化 System Prompt（含少样本示例）
│   └── renderers/
│       └── __init__.py     # 渲染器扩展槽位
└── static/
    ├── index.html          # 极简深色主题前端
    ├── style.css           # 样式（CSS 变量体系）
    └── app.js              # 前端交互逻辑（原生 JS + Plotly.js）
```

## 数据流

```
用户输入自然语言
  → FastAPI POST /api/generate
    → ai_service.generate_code()    # DeepSeek V4 生成 Python 代码
      → sandbox.execute()            # 沙箱安全执行
        → fig.to_json()              # Plotly Figure 序列化
          → 前端 Plotly.js          # 交互式 3D 渲染
```

## 使用方式

### 1. 配置环境

```bash
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key
```

### 2. 安装依赖

```bash
# Python 3.11+，已有 plotly 6.7+
pip install -r requirements.txt
```

### 3. 启动

```bash
python run.py
# 浏览器打开 http://127.0.0.1:8201
```

### 4. 使用

在输入框中描述你想画的数学函数，点击「生成图表」或 `Ctrl+Enter`：

```
z = sin(sqrt(x^2 + y^2))，范围 -8 到 8
```

## 端到端测试

| 环节 | 耗时 | 结果 |
|---|---|---|
| `GET /api/health` | <1s | ✓ |
| AI 代码生成 | ~12s | ✓ 正确生成 `go.Surface` 代码 |
| 沙箱代码执行 | <1s | ✓ Figure JSON 1.5MB |
| 前端 Plotly.js 渲染 | <1s | ✓ 交互式 3D 图表 |
| `POST /api/generate` 全链路 | ~12s | ✓ `success: True` |

## 快捷示例

| 示例 | 输入 |
|---|---|
| 马鞍面 | `画出马鞍面 z = x^2 - y^2，范围 -3 到 3` |
| 涟漪面 | `z = sin(sqrt(x^2 + y^2))，x和y从-8到8` |
| 螺旋线 | `画一条3D螺旋线，从0到4π` |
| 环面 | `画一个参数化的3D环面` |

## 安全机制

- **模块白名单**：仅允许 `numpy`、`math`、`plotly`、`pandas`
- **内置函数过滤**：移除 `exec`、`eval`、`open`、`__import__` 等危险函数
- **超时控制**：代码执行 5 秒超时
- **异常捕获**：所有异常友好化返回中文描述

## 后续扩展

架构支持快速添加新图表类型，只需两步：

1. 在 `app/prompts/` 下新增 prompt 文件（如 `chart_2d.py`）
2. 在 `app/ai_service.py` 的 `PROMPT_MAP` 中注册

```
PROMPT_MAP = {
    "math_3d": MATH_3D_SYSTEM_PROMPT,
    "chart_2d": CHART_2D_SYSTEM_PROMPT,   # 后续
    "finance":  FINANCE_SYSTEM_PROMPT,     # 后续
    "geo":      GEO_SYSTEM_PROMPT,         # 后续
}
```

## 技术栈

| 层 | 选型 |
|---|---|
| 后端框架 | FastAPI |
| AI 引擎 | DeepSeek V4（Anthropic 兼容协议） |
| 图表引擎 | Plotly.py → Plotly.js |
| 前端 | 原生 HTML/CSS/JS + Plotly.js CDN |
| 代码执行 | 受限 `exec()` 沙箱 |

## License

MIT
