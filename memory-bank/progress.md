# GEO Service — 当前进度

## 状态
MVP 代码已全部实现（22 个文件），Phase 4 部分完成。待配 .env + 真实品牌测试。

## Phase 1: 项目骨架 + 数据层
- [x] ✅ Step 1.1: 初始化项目 → `pyproject.toml`, `.env.example`, `.gitignore`, `.python-version`
- [x] ✅ Step 1.2: 配置管理 → `app/config.py` (pydantic-settings, 6 配置项)
- [x] ✅ Step 1.3: 数据库 + 模型 → `app/database.py` (aiosqlite), `app/models.py` (5 张表, UUID String(36))
- [x] ✅ Step 1.4: Pydantic Schemas → `app/schemas.py` (Literal 类型, v2 ConfigDict)

## Phase 2: 核心服务
- [x] ✅ Step 2.1: 品牌管理服务 → `app/services/brand.py` (CRUD)
- [x] ✅ Step 2.2: 查询管理服务 → `app/services/query.py` (CRUD + AI 生成查询)
- [x] ✅ Step 2.3: 扫描引擎 → `app/services/scanner.py` (Tavily + LLM)
- [x] ✅ Step 2.4: 分析引擎 → `app/services/analyzer.py` (正则 + LLM 双层)
- [x] ✅ Step 2.5: 缺口分析 → `app/services/gap.py`
- [x] ✅ Step 2.6: 内容生成 → `app/services/content.py`
- [x] ✅ 额外: LLM 封装 → `app/services/llm.py` (httpx async, OpenAI compatible)

## Phase 3: API + Dashboard
- [x] ✅ Step 3.1: REST API → `app/api/brands.py`, `queries.py`, `scans.py`, `content.py`
- [x] ✅ Step 3.2: Dashboard 页面 → `app/templates/` (base, dashboard, brands, report)
- [x] ✅ Step 3.3: 定时任务 → `app/main.py` APScheduler (AsyncIOScheduler, Asia/Shanghai)

## Phase 4: 打磨 + 文档
- [ ] ⚠️ Step 4.1: 错误处理 — 基本有 try/except，缺统一异常格式和重试机制
- [ ] ❌ Step 4.2: 导出功能 — 无 CSV/Markdown 导出
- [ ] ❌ Step 4.3: README + 部署文档

## ⚡ 重大设计改进：扫描引擎 v2（真实 AI 搜索替代 Tavily 模拟）

### 问题
当前方案用 Tavily 搜索 + LLM **模拟** AI 搜索引擎的回答。这是假数据：
- Tavily 的搜索结果 ≠ 豆包/Perplexity/ChatGPT 真实搜到的内容
- 用 GLM 生成的回答 ≠ 用户真正看到的回答
- 排序逻辑、RAG 策略各平台完全不同
- 用假数据做分析，结论可能不准

### 改进方案
直接调各家 AI 搜索引擎的真实 API，拿到用户真正会看到的回答：

```
旧：问题 → Tavily搜索 → LLM模拟回答 → 分析（假数据）
新：问题 → 直接问 Perplexity/ChatGPT/豆包/Kimi API → 真实回答 → 分析（真数据）
```

### 需要对接的 API
- **Perplexity** — `pplx-70b-online` 等模型，自带联网搜索，返回真实回答
- **OpenAI** — ChatGPT web search 功能
- **豆包/字节** — 字节方舟 API
- **Kimi/Moonshot** — Moonshot API
- **Google Gemini** — 自带 Google 搜索

### 代码改动范围
- `app/services/scanner.py` — 重写扫描逻辑，从"Tavily+LLM模拟"改为"直接调各AI搜索API"
- `app/config.py` — 新增各平台 API key 配置
- `app/models.py` — ScanResult.search_engine 字段从 "tavily" 改为记录真实平台名
- `app/services/llm.py` — 新增多平台 API 适配器
- Tavily 可保留作为 fallback 或辅助数据源，但不再作为主扫描方式

### 优先级
**P0 — 比补 Phase 4 更重要。** 这是产品核心逻辑，假数据到真数据是质的飞跃。

## 下一步
1. **改写扫描引擎** — 接入真实 AI 搜索 API（v2，最高优先级）
2. 配置 `.env` + 真实品牌测试
3. 补 Phase 4
