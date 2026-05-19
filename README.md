# Chat2Chart AI

> 用自然语言生成数学可视化 — 输入数学描述，AI 自动生成 Plotly 3D 交互图表

## 工程结构

```
Chat2ChartAI/
├── run.py                  # 一键启动
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量模板
├── app/
│   ├── main.py             # FastAPI 入口 + API 路由
│   ├── ai_service.py       # AI 服务层（Anthropic 兼容协议）
│   ├── sandbox.py           # 安全代码执行引擎
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── math_3d.py      # 静态 3D 可视化 System Prompt
│   │   └── wave_anim.py    # 波动动画 System Prompt
│   └── renderers/
│       └── __init__.py     # 渲染器扩展槽位
└── static/
    ├── index.html          # VS Code 风格双栏布局前端
    ├── style.css           # 深色主题样式
    ├── app.js              # 面板切换 + 图表生成 + 动画播放
    └── plotly.min.js       # Plotly.js 本地化
```

## 数据流

```
用户输入自然语言
  → POST /api/generate
    → AI 服务层生成 Python 绘图代码
      → 沙箱安全执行
        → Plotly Figure 序列化
          → 前端 Plotly.js 交互式 3D 渲染
```

## 使用方式

### 1. 配置

```bash
cp .env.example .env
# 编辑 .env，配置 API Key / Base URL / Model
```

`.env` 需填写三项：

| 变量 | 说明 |
|---|---|
| `****_API_KEY` | 大模型 API Key，从服务商获取 |
| `****_BASE_URL` | API 端点地址 |
| `****_MODEL` | 模型名称 |

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动

```bash
python run.py
# 浏览器打开 http://127.0.0.1:****
```

### 4. 使用

在输入框中用自然语言描述数学函数，点击「生成图表」或 `Ctrl+Enter`：

```
z = sin(sqrt(x^2 + y^2))，范围 -8 到 8
```

## 端到端测试

| 环节 | 结果 |
|---|---|
| 健康检查 | ✓ |
| AI 代码生成 | ✓ 正确生成绘图代码 |
| 沙箱代码执行 | ✓ 安全执行，输出 Figure JSON |
| 前端渲染 | ✓ 交互式 3D 图表 |
| 全链路 | ✓ 通过 |

## 快捷示例

| 示例 | 输入 |
|---|---|
| 马鞍面 | `画出马鞍面 z = x^2 - y^2，范围 -3 到 3` |
| 涟漪面 | `z = sin(sqrt(x^2 + y^2))，x和y从-8到8` |
| 螺旋线 | `画一条3D螺旋线，从0到4π` |
| 环面 | `画一个参数化的3D环面` |

## 安全机制

- **模块白名单**：仅允许 `numpy`、`math`、`plotly`、`pandas`
- **内置函数过滤**：移除 `exec`、`eval`、`open`、`__import__`
- **超时控制**：代码执行超时自动终止
- **异常捕获**：所有异常友好化返回中文描述

## 后续扩展

架构支持快速添加新图表类型：

1. 在 `app/prompts/` 下新增 prompt 文件（如 `chart_2d.py`）
2. 在 `app/ai_service.py` 的 `PROMPT_MAP` 中注册

```
PROMPT_MAP = {
    "math_3d": MATH_3D_SYSTEM_PROMPT,      # 静态 3D 图表
    "wave_anim": WAVE_ANIM_SYSTEM_PROMPT,  # 波动动画
}
```

## 技术栈

| 层 | 选型 |
|---|---|
| 后端框架 | FastAPI |
| AI 引擎 | 大语言模型（Anthropic 兼容协议） |
| 图表引擎 | Plotly.py → Plotly.js |
| 前端 | 原生 HTML/CSS/JS + Plotly.js CDN |
| 代码执行 | 受限 exec 沙箱 |

## License

MIT
