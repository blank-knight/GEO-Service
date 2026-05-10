# GEO Service — 技术栈

## 运行时

| 类别 | 选择 | 理由 |
|------|------|------|
| 语言 | Python 3.11+ | AI 生态成熟，开发快 |
| Web 框架 | FastAPI | 异步、自动文档、轻量 |
| 模板引擎 | Jinja2 | Dashboard 页面渲染 |
| 前端 | HTMX + Tailwind CSS | 无需 JS 构建，服务端渲染交互 |
| 数据库 | SQLite | 单机部署够用，零配置 |
| ORM | SQLAlchemy 2.0 | 类型安全，异步支持 |
| 任务调度 | APScheduler | 进程内定时任务 |
| HTTP 客户端 | httpx | 异步 HTTP |

## AI 能力

| 用途 | API | 说明 |
|------|-----|------|
| 联网搜索 | Tavily API | 搜索结果返回结构化，有免费额度 |
| 回答生成 | GLM (zai relay) 或 DeepSeek | 主力分析模型 |
| 正则匹配 | Python re | 品牌名初筛 |

## 存储

| 类型 | 位置 | 说明 |
|------|------|------|
| 数据库 | `./data/geo.db` | 所有业务数据 |
| 报告导出 | `./data/exports/` | CSV/PDF 报告 |
| 文章草稿 | `./data/drafts/` | Markdown 草稿 |

## 开发工具

| 工具 | 用途 |
|------|------|
| uv | 包管理（替代 pip） |
| pytest | 测试 |
| ruff | 代码格式化 + lint |

## 项目目录结构

```
geo-service/
├── memory-bank/          # Vibe coding 记忆库
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI 入口 + APScheduler
│   ├── config.py         # 配置管理
│   ├── database.py       # SQLite 连接 + 表定义
│   ├── models.py         # SQLAlchemy 模型
│   ├── schemas.py        # Pydantic schemas
│   ├── services/
│   │   ├── __init__.py
│   │   ├── brand.py      # 品牌管理
│   │   ├── query.py      # 查询管理
│   │   ├── scanner.py    # 扫描引擎（Tavily + LLM）
│   │   ├── analyzer.py   # 分析引擎（正则 + LLM）
│   │   ├── gap.py        # 缺口分析
│   │   └── content.py    # 内容生成
│   ├── api/
│   │   ├── __init__.py
│   │   ├── brands.py     # 品牌 API
│   │   ├── queries.py    # 查询 API
│   │   ├── scans.py      # 扫描 API
│   │   └── content.py    # 内容 API
│   └── templates/        # Jinja2 模板
│       ├── base.html
│       ├── dashboard.html
│       ├── brands.html
│       └── report.html
├── data/                 # 运行时数据（gitignore）
├── tests/
├── .env
├── .env.example
├── pyproject.toml
└── README.md
```
