# Optimized Prompt History

## Changelog

| Phase | Step | Status | Date |
|-------|------|--------|------|
| P1 | 1.1 初始化项目 | ✅ completed | 2026-05-07 |
| P1 | 1.2 配置管理 | ✅ completed | 2026-05-07 |
| P1 | 1.3 数据库+模型 | ✅ completed | 2026-05-07 |
| P1 | 1.4 Pydantic Schemas | ✅ completed | 2026-05-07 |
| P2 | 2.1 品牌管理服务 | ✅ completed | 2026-05-07 |
| P2 | 2.2 查询管理服务 | ✅ completed | 2026-05-07 |
| P2 | 2.3 扫描引擎 | ✅ completed | 2026-05-07 |
| P2 | 2.4 分析引擎 | ✅ completed | 2026-05-07 |
| P2 | 2.5 缺口分析 | ✅ completed | 2026-05-07 |
| P2 | 2.6 内容生成 | ✅ completed | 2026-05-07 |
| P3 | 3.1 REST API | ✅ completed | 2026-05-07 |
| P3 | 3.2 Dashboard 页面 | ✅ completed | 2026-05-07 |
| P3 | 3.3 定时任务 | ✅ completed | 2026-05-07 |
| P4 | 4.1 错误处理 | ⚠️ partial | 2026-05-07 |
| P4 | 4.2 导出功能 | ❌ pending | - |
| P4 | 4.3 README | ❌ pending | - |

---

## Phase 1: 项目骨架 + 数据层

### Step 1.1: 初始化项目

```
读取 memory-bank/implementation-plan.md 和 program-design-document.md 了解项目全貌。

创建 GEO Service 项目骨架：
- 用 uv init 初始化（Python 3.12+）
- 配置 pyproject.toml 依赖：fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite, httpx, pydantic-settings, jinja2, python-multipart, apscheduler
- 创建目录结构：app/, app/api/, app/services/, app/templates/, data/, tests/
- 创建 .env.example（TAVILY_API_KEY, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, GEO_DB_PATH）
- 创建 .gitignore（.env, data/*.db, __pycache__, .venv）

Output: pyproject.toml, .env.example, .gitignore, 目录结构
Do NOT touch: memory-bank/

验证：uv sync 成功，uv run python -c "import fastapi; print('OK')"
```

### Step 1.2: 配置管理

```
读取 memory-bank/program-design-document.md 的配置项表，memory-bank/g-updated-rules.md 的 R3/R4 规则。

创建 app/config.py：
- 用 pydantic-settings BaseSettings 管理 6 个环境变量
- TAVILY_API_KEY, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, GEO_DB_PATH, SCAN_SCHEDULE_HOUR/MINUTE
- 提供 database_url property（sqlite+aiosqlite 格式，自动创建父目录）
- 提供 llm_chat_completions_url property
- 用 lru_cache 缓存 Settings 实例
- Pydantic v2 风格：model_config = SettingsConfigDict(...)

Input: .env.example
Output: app/config.py
Do NOT touch: 其他已创建文件

验证：from app.config import settings; print(settings.database_url)
```

### Step 1.3: 数据库 + 模型

```
读取 memory-bank/program-design-document.md 的数据结构部分，memory-bank/g-updated-rules.md R5/R9 规则。

创建 app/database.py：
- SQLAlchemy 异步引擎（aiosqlite），从 config 读 database_url
- async_session_maker (expire_on_commit=False)
- get_session() async generator（用于 FastAPI Depends）
- init_db() 建表, close_db() 关闭引擎

创建 app/models.py，5 个模型（SQLAlchemy 2.0 Mapped 风格）：
- Brand: id(String(36)+uuid4), name, aliases(JSON), competitors(JSON), industry, website, created_at
- Query: id, brand_id(FK CASCADE), text, category, language, enabled, created_at
- ScanResult: id, brand_id(FK), query_id(FK SET NULL), query_text, search_engine, ai_model, ai_response, brand_mentioned, mention_count, sentiment, competitors_mentioned(JSON), competitor_details(JSON), analysis_summary, scanned_at
- ContentGap: id, brand_id(FK CASCADE), gap_type, description, priority, suggested_action, created_at
- GeneratedContent: id, brand_id(FK), gap_id(FK SET NULL), title, content, target_platform, status, created_at
- 所有模型添加 relationship 和级联删除

Input: app/config.py, memory-bank/program-design-document.md
Output: app/database.py, app/models.py
Do NOT touch: app/config.py

验证：uv run python -c "import asyncio; from app.database import init_db; asyncio.run(init_db()); print('OK')"
```

### Step 1.4: Pydantic Schemas

```
读取 app/models.py 了解字段类型，memory-bank/g-updated-rules.md R4 规则。

创建 app/schemas.py，为每个模型定义 Create/Update/Response schema：
- Literal 类型约束枚举：QueryCategory(discovery|comparison|method|trust), ContentStatus(draft|reviewed|published), Priority(low|medium|high), Sentiment(positive|neutral|negative|unknown)
- Pydantic v2 风格：model_config = ConfigDict(from_attributes=True)
- 额外 schema：GenerateQueriesRequest(brand_id, count_per_category, language), ScanTriggerRequest, GenerateContentRequest(gap_id, target_platform)

Input: app/models.py
Output: app/schemas.py
Do NOT touch: 其他已创建文件

验证：from app.schemas import BrandCreate; print(BrandCreate(name="test"))
```

---

## Phase 2: 核心服务

### Step 2.1: 品牌管理服务

```
读取 app/models.py 和 app/schemas.py。

创建 app/services/brand.py：
- BrandService 类，接收 AsyncSession
- async create(data: BrandCreate) -> Brand
- async get(brand_id: str) -> Brand | None
- async list() -> list[Brand]
- async update(brand_id: str, data: BrandUpdate) -> Brand | None
- async delete(brand_id: str) -> bool
- 用 SQLAlchemy 2.0 select() 风格

Input: app/models.py, app/schemas.py
Output: app/services/brand.py
Do NOT touch: 其他 service 文件

验证：创建测试脚本，验证 CRUD 操作
```

### Step 2.2: 查询管理服务

```
读取 app/models.py, app/schemas.py, app/services/llm.py（如果存在）。

创建 app/services/query.py：
- QueryService 类，接收 AsyncSession
- 基本 CRUD (create, get, list, update, delete)
- async generate_queries(brand_id, count_per_category, language) — 调 LLM 根据品牌信息自动生成监控查询
  - Prompt: 根据品牌名、行业、竞品信息，生成 {count_per_category} 个 {category} 类型的用户搜索问题
  - 解析 LLM 返回的 JSON 列表，创建 Query 记录
- list_by_brand(brand_id) 过滤

Input: app/models.py, app/schemas.py, app/services/llm.py
Output: app/services/query.py
Do NOT touch: app/services/brand.py

验证：为已有品牌生成查询列表
```

### Step 2.3: 扫描引擎

```
读取 memory-bank/g-updated-rules.md R8/R12 规则，app/config.py。

创建 app/services/scanner.py：
- ScannerService 类，接收 AsyncSession
- async scan_query(query: Query, brand: Brand) -> ScanResult
  1. 调 Tavily API 搜索 query.text（httpx async）
  2. 取搜索结果前 5 条，拼成 prompt
  3. 调 LLM 生成回答（通过 llm.py）
  4. 存入 ScanResult（原始回答，分析由 analyzer 处理）
- async scan_all() -> list[ScanResult]
  - 取所有 enabled=True 的 Query，逐个扫描
- Tavily 返回做 defensive parsing (.get() + 默认值)

Input: app/config.py, app/services/llm.py
Output: app/services/scanner.py
Do NOT touch: analyzer.py, gap.py

验证：手动触发单条查询扫描，确认 ScanResult 写入 DB
```

### Step 2.4: 分析引擎

```
读取 app/models.py, app/services/llm.py。

创建 app/services/analyzer.py：
- AnalyzerService 类，接收 AsyncSession
- async analyze_response(scan_result_id: str) -> ScanResult
  1. 正则层：遍历品牌名 + aliases，检查是否出现在 ai_response 中
     → 更新 brand_mentioned, mention_count
  2. 竞品正则：遍历 competitors，检查出现次数
     → 更新 competitors_mentioned
  3. LLM 层：发送 ai_response + 品牌信息给 LLM，要求返回 JSON：
     {sentiment, competitors: [{name, count, sentiment, context}], analysis_summary}
  4. 更新 ScanResult 所有分析字段
- 正则匹配用 re.IGNORECASE | re.MULTILINE

Input: app/services/llm.py, app/models.py
Output: app/services/analyzer.py
Do NOT touch: scanner.py

验证：传入一条包含品牌名的文本，验证分析结果
```

### Step 2.5: 缺口分析

```
读取 app/models.py, app/services/llm.py。

创建 app/services/gap.py：
- GapService 类，接收 AsyncSession
- async analyze_gaps(brand_id: str) -> list[ContentGap]
  1. 查询该品牌所有 ScanResult，聚合统计：
     - 品牌总提及率 (mentioned/total)
     - 各竞品提及频次
     - 各查询类别的提及率
  2. 发送聚合数据给 LLM，要求诊断：
     - 为什么 AI 不提我？
     - 缺什么内容角度？
     - 优先级排序
  3. 解析 LLM 返回，创建 ContentGap 记录

Input: app/models.py, app/services/llm.py
Output: app/services/gap.py
Do NOT touch: analyzer.py

验证：对有扫描数据的品牌运行缺口分析
```

### Step 2.6: 内容生成

```
读取 app/models.py, app/services/llm.py。

创建 app/services/content.py：
- ContentService 类，接收 AsyncSession
- async generate_content(gap_id: str, target_platform: str) -> GeneratedContent
  1. 读取 ContentGap 记录
  2. 读取品牌信息
  3. 构建 prompt：根据缺口描述 + 建议动作 + 目标平台风格，生成文章草稿
  4. 调 LLM 生成标题 + 正文
  5. 存入 GeneratedContent (status=draft)
- async list_by_brand(brand_id) -> list[GeneratedContent]

Input: app/models.py, app/services/llm.py
Output: app/services/content.py
Do NOT touch: gap.py

验证：根据缺口生成一篇文章草稿
```

---

## Phase 3: API + Dashboard

### Step 3.1: REST API

```
读取 app/services/*.py, app/schemas.py。

创建 4 个 API 路由文件：
- app/api/brands.py — CRUD + list
- app/api/queries.py — CRUD + list + generate_queries endpoint
- app/api/scans.py — trigger_scan, list results, get result
- app/api/content.py — generate, list, get, update status

每个文件：
- 用 APIRouter(prefix="/api/xxx", tags=["xxx"])
- async def 路由函数
- Depends(get_session) 注入 DB session
- 调用对应 Service 类

Input: app/services/*.py, app/schemas.py
Output: app/api/brands.py, queries.py, scans.py, content.py
Do NOT touch: service 层代码

验证：uvicorn app.main:app 启动后，curl 测试 /api/brands 等 endpoint
```

### Step 3.2: Dashboard 页面

```
读取 app/main.py, app/services/brand.py。

创建 app/templates/（Jinja2 + Tailwind CSS CDN）：
- base.html — HTML 骨架 + Tailwind CDN + 导航栏
- dashboard.html — 首页：品牌列表、最近 10 条扫描、提及率趋势
- brands.html — 品牌管理：列表 + 创建表单（HTMX POST）
- report.html — 报告：扫描结果、缺口分析、生成内容

在 app/main.py 添加页面路由（参考 g-updated-rules.md R13）：
- GET / → dashboard
- GET /brands → 品牌管理页
- POST /brands → 创建品牌（Form 处理）
- DELETE /brands/{id} → 删除
- GET /report → 报告页

Input: app/main.py, app/services/*.py
Output: app/templates/*.html, 更新 app/main.py
Do NOT touch: app/api/ 路由

验证：浏览器访问 http://localhost:8000 查看页面
```

### Step 3.3: 定时任务

```
读取 app/main.py, app/services/scanner.py, app/services/analyzer.py, memory-bank/g-updated-rules.md R11 规则。

在 app/main.py 中配置 APScheduler：
- 用 AsyncIOScheduler(timezone="Asia/Shanghai")
- 在 lifespan 中添加 cron job：每天 SCAN_SCHEDULE_HOUR:SCAN_SCHEDULE_MINUTE
- scheduled_scan_job():
  1. 实例化 ScannerService + AnalyzerService
  2. scan_all() 获取扫描结果
  3. 逐条调 analyze_response() 分析
  4. 日志记录扫描数量
- 异常处理：try/except + logger.exception

Input: app/main.py, app/services/scanner.py, app/services/analyzer.py
Output: 更新 app/main.py
Do NOT touch: service 层代码

验证：手动触发扫描 → 检查 ScanResult 表有新记录
```

---

## Phase 4: 打磨 + 文档

### Step 4.1: 错误处理
⚠️ 基本完成（main.py 有 try/except），缺统一异常格式和重试机制。

### Step 4.2: 导出功能
❌ 未实现。需添加 CSV 导出扫描报告、Markdown 导出文章草稿。

### Step 4.3: README + 部署文档
❌ 未实现。
