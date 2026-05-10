# GEO Service — 架构文档

## 文件职责

### app/main.py
FastAPI 应用入口。职责：
- 挂载 4 个 API router (brands, queries, scans, content)
- Dashboard 页面路由：`/` (首页概览), `/brands` (品牌管理), `/report` (报告)
- Form 表单处理（品牌创建/删除）
- APScheduler 定时扫描（AsyncIOScheduler, Asia/Shanghai）
- Lifespan 管理（启动建表 + 启动调度器）

### app/config.py
pydantic-settings 配置管理。6 个配置项：
- `TAVILY_API_KEY` — 联网搜索
- `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` — LLM 调用
- `GEO_DB_PATH` — SQLite 路径 (默认 ./data/geo.db)
- `SCAN_SCHEDULE_HOUR` + `SCAN_SCHEDULE_MINUTE` — 定时扫描时间

### app/database.py
SQLAlchemy 异步引擎 (aiosqlite) + session 管理。提供 `init_db()` 建表、`get_session()` 依赖注入。

### app/models.py
5 个 ORM 模型，SQLAlchemy 2.0 风格 (Mapped, mapped_column)：
- **Brand** — 品牌 (name, aliases JSON, competitors JSON, industry, website)
- **Query** — 监控查询 (text, category, language, enabled)
- **ScanResult** — 扫描结果 (ai_response, brand_mentioned, sentiment, competitors)
- **ContentGap** — 内容缺口 (gap_type, priority, suggested_action)
- **GeneratedContent** — 生成内容 (title, content, target_platform, status)

主键均为 UUID String(36)。Brand 有级联删除。

### app/schemas.py
Pydantic v2 请求/响应模型。使用 Literal 类型约束枚举：
- `QueryCategory`: discovery | comparison | method | trust
- `ContentStatus`: draft | reviewed | published
- `Priority`: low | medium | high
- `Sentiment`: positive | neutral | negative | unknown

### app/services/llm.py
LLM 调用统一封装。httpx async 客户端，OpenAI chat/completions 兼容格式。
其他 service 统一通过此模块调用 LLM，避免重复代码。

### app/services/scanner.py
核心扫描引擎。流程：
1. 取出所有 enabled 的 Query
2. 调 Tavily API 搜索 query text
3. 将搜索结果拼成 prompt，调 LLM 生成回答
4. 存入 ScanResult

### app/services/analyzer.py
双层分析引擎：
1. 正则层：检查品牌名/别名是否出现在回答中
2. LLM 层：分析提及次数、语境、情感、竞品分布

### app/services/gap.py
缺口分析。聚合 ScanResult 统计：
- 品牌总提及率
- 各竞品提及频次
- LLM 诊断"为什么 AI 不提我"
- 输出 ContentGap 列表

### app/services/content.py
内容生成。根据 ContentGap，调 LLM 生成文章草稿。

### app/services/brand.py
品牌 CRUD。

### app/services/query.py
查询 CRUD + AI 辅助生成查询。

### app/api/*.py
REST API 路由。4 个文件对应 4 个资源。

### app/templates/*.html
Dashboard 页面。4 个模板：
- `base.html` — 布局骨架 (Tailwind CDN)
- `dashboard.html` — 首页 (品牌概览、最近扫描、提及率趋势)
- `brands.html` — 品牌管理 (列表 + 创建表单)
- `report.html` — 报告页 (扫描结果 + 缺口 + 生成内容)

## 数据流

```
[Cron / 手动触发 / Dashboard]
       │
       ▼
[scanner.py]
  ├── Tavily 搜索 ──→ search_results
  ├── LLM 回答   ──→ ai_response
  └── 存入 ScanResult
       │
       ▼
[analyzer.py]
  ├── 正则匹配 brand_mentioned
  ├── LLM 分析 sentiment/competitors
  └── 更新 ScanResult 分析字段
       │
       ▼
[gap.py]
  ├── 聚合统计 mention_rate
  ├── LLM 诊断 content gaps
  └── 创建 ContentGap 记录
       │
       ▼
[content.py]
  ├── 按 gap 生成文章草稿
  └── 创建 GeneratedContent 记录
       │
       ▼
[Dashboard 展示]
```

## 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI |
| 模板 | Jinja2 + Tailwind CSS (CDN) |
| ORM | SQLAlchemy 2.0 (async) |
| 数据库 | SQLite (aiosqlite) |
| HTTP 客户端 | httpx (async) |
| 定时任务 | APScheduler (AsyncIOScheduler) |
| 配置 | pydantic-settings |
| 包管理 | uv |
