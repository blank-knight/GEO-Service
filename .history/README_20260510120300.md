# GEO Service

GEO Service 是一个面向 AI 搜索时代的品牌曝光监控与内容优化服务。它用于追踪品牌在 Perplexity、ChatGPT Search、豆包、Kimi、Gemini 等 AI 搜索/回答平台中的提及情况，分析竞品曝光与内容缺口，并生成面向 GEO（Generative Engine Optimization）的内容建议。

传统 SEO 关注网页在搜索引擎中的排名；GEO 更关注品牌是否出现在 AI 回答里、以什么语境出现、是否被竞品替代、哪些问题下缺少可引用内容。这个项目把“品牌管理 -> 查询生成 -> AI 搜索扫描 -> 回答分析 -> 内容缺口 -> 内容生成”串成了一个最小可用闭环。

## 功能特性

- **品牌管理**：维护品牌名称、别名、官网、行业和竞品列表。
- **监控查询管理**：支持手动创建查询，也可以基于品牌信息自动生成监控问题。
- **多平台 AI 搜索扫描**：直接调用 Perplexity、OpenAI、豆包、Moonshot、Gemini 等平台 API，获取真实 AI 回答。
- **品牌曝光分析**：分析回答中是否提及品牌、出现位置、情绪倾向、竞品提及和引用来源。
- **内容缺口识别**：根据扫描结果发现品牌未覆盖、回答不充分或被竞品占位的问题类型。
- **内容生成**：针对内容缺口生成博客、FAQ、落地页、社媒内容等草稿。
- **Dashboard 与报表页**：提供品牌列表、近期扫描、曝光趋势、内容缺口和生成内容的基础可视化。
- **定时扫描**：使用 APScheduler 每日自动扫描已启用查询。

## 技术栈

- **后端框架**：FastAPI
- **异步运行**：asyncio、httpx、aiosqlite
- **数据层**：SQLAlchemy Async ORM、SQLite
- **配置管理**：pydantic-settings、python-dotenv
- **页面渲染**：Jinja2 Templates
- **定时任务**：APScheduler
- **AI / 搜索平台**：OpenAI-compatible LLM、Perplexity、OpenAI Web Search、豆包、Moonshot、Gemini
- **包管理**：uv

## 项目结构

```text
geo-service/
├── app/
│   ├── api/                 # REST API 路由
│   │   ├── brands.py        # 品牌 CRUD
│   │   ├── queries.py       # 查询 CRUD 与 AI 生成查询
│   │   ├── scans.py         # 扫描触发与结果查询
│   │   └── content.py       # 内容缺口与内容生成
│   ├── services/            # 业务服务层
│   │   ├── brand.py         # 品牌服务
│   │   ├── query.py         # 查询服务
│   │   ├── scanner.py       # 扫描编排
│   │   ├── engines.py       # AI 搜索平台适配器
│   │   ├── analyzer.py      # 回答分析
│   │   ├── gap.py           # 内容缺口分析
│   │   ├── content.py       # 内容生成
│   │   └── llm.py           # 通用 LLM 封装
│   ├── templates/           # Dashboard 页面模板
│   ├── config.py            # 环境变量配置
│   ├── database.py          # 数据库初始化与 Session
│   ├── main.py              # FastAPI 入口与定时任务
│   ├── models.py            # SQLAlchemy 模型
│   └── schemas.py           # Pydantic Schema
├── data/                    # SQLite 数据目录，本地生成
├── memory-bank/             # 项目设计与进度文档
├── main.py                  # 本地入口
├── pyproject.toml
└── uv.lock
```

## 快速开始

### 1. 安装依赖

项目使用 Python 3.11+ 和 uv。

```bash
uv sync
```

如果没有 uv，也可以使用 pip 安装 `pyproject.toml` 中的依赖。

### 2. 配置环境变量

复制示例配置：

```bash
cp .env.example .env
```

至少需要配置一个内部分析用 LLM Key，以及至少一个 AI 搜索平台 Key。

```env
# 通用 LLM，用于查询生成、回答分析、内容缺口分析和内容生成
LLM_API_KEY=your_llm_api_key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini

# AI 搜索平台，至少配置一个
PERPLEXITY_API_KEY=
OPENAI_API_KEY=
DOUBAO_API_KEY=
MOONSHOT_API_KEY=
GEMINI_API_KEY=

# 只扫描已配置 key 的平台
ENABLED_ENGINES=perplexity,openai,doubao,moonshot,gemini
SCAN_CONCURRENCY=3

# 本地数据库与定时任务
GEO_DB_PATH=./data/geo.db
SCAN_SCHEDULE_HOUR=8
SCAN_SCHEDULE_MINUTE=0
```

说明：

- `LLM_API_KEY` 用于内部分析和内容生成。
- `PERPLEXITY_API_KEY`、`OPENAI_API_KEY`、`DOUBAO_API_KEY`、`MOONSHOT_API_KEY`、`GEMINI_API_KEY` 用于真实 AI 搜索扫描。
- `ENABLED_ENGINES` 可以只保留已配置的平台，例如 `perplexity,openai`。
- `TAVILY_API_KEY` 保留为辅助数据源配置，当前主扫描逻辑以真实 AI 搜索平台为主。

### 3. 启动服务

```bash
uv run uvicorn app.main:app --reload
```

启动后访问：

- Dashboard: http://127.0.0.1:8000/
- 品牌管理页: http://127.0.0.1:8000/brands
- 报表页: http://127.0.0.1:8000/report
- 健康检查: http://127.0.0.1:8000/health
- OpenAPI 文档: http://127.0.0.1:8000/docs

## API 示例

### 创建品牌

```bash
curl -X POST http://127.0.0.1:8000/api/brands \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme AI",
    "aliases": ["Acme"],
    "competitors": ["Competitor A", "Competitor B"],
    "industry": "AI SaaS",
    "website": "https://example.com"
  }'
```

### 自动生成监控查询

```bash
curl -X POST http://127.0.0.1:8000/api/queries/generate \
  -H "Content-Type: application/json" \
  -d '{
    "brand_id": "<brand_id>",
    "count_per_category": 3,
    "language": "zh"
  }'
```

### 触发扫描并分析

```bash
curl -X POST http://127.0.0.1:8000/api/scans/trigger \
  -H "Content-Type: application/json" \
  -d '{
    "brand_id": "<brand_id>",
    "analyze": true
  }'
```

### 分析内容缺口

```bash
curl -X POST "http://127.0.0.1:8000/api/content/gaps/analyze?brand_id=<brand_id>"
```

### 生成内容草稿

```bash
curl -X POST http://127.0.0.1:8000/api/content/generate \
  -H "Content-Type: application/json" \
  -d '{
    "gap_id": "<gap_id>",
    "target_platform": "blog"
  }'
```

## 核心工作流

1. 创建品牌，录入品牌别名、官网、行业和竞品。
2. 创建或自动生成一批用户可能会问 AI 的问题。
3. 对已启用查询发起扫描，调用多个 AI 搜索平台获取真实回答。
4. 分析回答中的品牌提及、竞品提及、情绪、排名位置和引用链接。
5. 根据结果识别内容缺口，例如品牌未被提及、回答不准确、竞品占位、缺少高质量引用页。
6. 针对缺口生成内容草稿，用于博客、FAQ、落地页或社媒内容。
7. 通过 Dashboard 和报表页查看趋势与近期结果。

## 数据模型

项目当前包含 5 张核心表：

- `brands`：品牌信息、别名、竞品、行业、官网。
- `queries`：监控查询、分类、语言、启用状态。
- `scan_results`：AI 搜索平台返回的回答、引用、品牌提及、竞品提及、情绪和位置。
- `content_gaps`：内容缺口类型、优先级、建议和关联查询。
- `generated_contents`：生成内容标题、正文、目标平台和状态。

SQLite 数据库默认保存在 `./data/geo.db`，首次启动时会自动创建表。

## 当前状态

MVP 代码已完成，核心链路已经打通：品牌管理、查询生成、真实 AI 搜索扫描、回答分析、内容缺口分析、内容生成、Dashboard 和定时扫描。

仍需完善：

- 统一异常格式和重试机制。
- CSV / Markdown 导出功能。
- 更完整的测试覆盖。
- 生产部署配置和鉴权机制。
- 针对不同 AI 搜索平台的更细粒度引用解析与成本控制。

## 适合写进简历的项目描述

**GEO Service — AI 搜索品牌曝光监控与内容优化系统**

基于 FastAPI 构建的 GEO（Generative Engine Optimization）服务，用于监控品牌在 Perplexity、ChatGPT Search、豆包、Kimi、Gemini 等 AI 搜索平台中的曝光表现，并自动分析竞品提及、内容缺口和生成优化内容。

- 设计“品牌管理 -> 查询生成 -> 多平台 AI 搜索扫描 -> 回答分析 -> 内容缺口 -> 内容生成”的完整业务闭环。
- 接入多类 AI 搜索/LLM API，通过异步扫描获取真实回答，并分析品牌提及、竞品提及、情绪倾向、引用来源等指标。
- 使用 FastAPI、SQLAlchemy Async、SQLite、APScheduler 和 Jinja2 实现后端 API、定时任务、Dashboard 与报表页。
- 基于 Structured Prompt 和 LLM JSON 输出完成查询生成、GEO 分析、内容缺口识别和内容草稿生成。

## Roadmap

- [ ] 增加 CSV / Markdown / PDF 报告导出。
- [ ] 增加统一错误响应、限流、重试和失败队列。
- [ ] 增加用户登录、项目空间和多租户隔离。
- [ ] 增加关键词聚类、竞品趋势和引用域名统计。
- [ ] 增加 Dockerfile / Docker Compose 生产部署方案。
- [ ] 增加更完整的单元测试和集成测试。

## License

MIT
