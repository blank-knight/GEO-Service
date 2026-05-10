# GEO Service — 产品设计文档

## 核心目标

为中小企业提供 GEO（生成式引擎优化）服务：监控品牌在 AI 搜索引擎中的可见度，分析竞品优势，自动生成补齐内容，形成"监控→分析→内容→验证"闭环。

## 用户故事

1. **品牌方**注册账号，配置品牌名、别名、竞品列表
2. 系统自动生成/用户手动添加监控查询（模拟真实用户问法）
3. 定时任务每天自动查询多个 AI 搜索引擎
4. 系统解析回答，统计品牌提及率、情感、竞品出现频次
5. 生成缺口分析报告：为什么 AI 不提我？缺什么角度？
6. 根据缺口自动生成文章草稿，人工审核后发布
7. 周期性汇总报告，展示趋势变化

## 核心功能（MVP）

### 包含
- 品牌配置（名称、别名、竞品）
- 查询管理（分类：发现型/对比型/方法型/信任型）
- AI 搜索数据采集（Tavily → LLM）
- 回答解析（正则 + LLM 双层分析）
- 缺口分析（提及率统计 + LLM 内容建议）
- 文章草稿生成
- Web Dashboard 展示结果
- API 接口（供 cron/外部调用）

### 不包含（后续迭代）
- 自动发布到各平台
- 多用户/多租户
- 支付系统
- 移动端

## 数据结构

### BrandConfig
```json
{
  "id": "uuid",
  "name": "LonelyASO",
  "aliases": ["lonely aso", "lonely-aso", "Lonely ASO工具"],
  "competitors": ["七麦", "AppTweak", "SensorTower", "ASO100"],
  "industry": "ASO工具",
  "website": "https://lonelyaso.com",
  "created_at": "2026-05-07T00:00:00Z"
}
```

### Query
```json
{
  "id": "uuid",
  "brand_id": "uuid",
  "text": "有哪些好用的 ASO 工具推荐",
  "category": "discovery",
  "language": "zh",
  "enabled": true
}
```

### ScanResult
```json
{
  "id": "uuid",
  "brand_id": "uuid",
  "query_id": "uuid",
  "query_text": "有哪些好用的 ASO 工具推荐",
  "search_engine": "tavily",
  "ai_model": "doubao",
  "ai_response": "...",
  "brand_mentioned": true,
  "mention_count": 2,
  "sentiment": "positive",
  "competitors_mentioned": ["七麦", "AppTweak"],
  "competitor_details": {
    "七麦": {"count": 3, "sentiment": "positive", "context": "..."}
  },
  "analysis_summary": "...",
  "scanned_at": "2026-05-07T10:00:00Z"
}
```

### ContentGap
```json
{
  "id": "uuid",
  "brand_id": "uuid",
  "gap_type": "missing_platform",
  "description": "竞品在知乎有高赞回答，品牌方无任何知乎内容",
  "priority": "high",
  "suggested_action": "在知乎发布 3-5 篇 ASO 优化实战经验文章",
  "created_at": "2026-05-07T10:00:00Z"
}
```

### GeneratedContent
```json
{
  "id": "uuid",
  "brand_id": "uuid",
  "gap_id": "uuid",
  "title": "2026年最值得用的5款ASO工具实测对比",
  "content": "...",
  "target_platform": "知乎",
  "status": "draft",
  "created_at": "2026-05-07T10:00:00Z"
}
```

## 核心模块

```
┌─────────────────────────────────────────────────┐
│                  Web Dashboard                    │
│            (FastAPI + Jinja2 Templates)           │
├──────────┬──────────┬──────────┬────────────────┤
│  Brand    │  Query   │  Scan    │  Content       │
│  Manager  │  Builder │  Engine  │  Generator     │
├──────────┴──────────┴──────────┴────────────────┤
│               Analysis Engine                     │
│    (Regex Filter → LLM Deep Analysis)            │
├─────────────────────────────────────────────────┤
│            Data Layer (SQLite)                    │
├─────────────────────────────────────────────────┤
│    Tavily API    │    LLM API (GLM/DeepSeek)     │
└──────────────────┴──────────────────────────────┘
```

| 模块 | 职责 |
|------|------|
| Brand Manager | 品牌配置 CRUD |
| Query Builder | 查询管理 + AI 辅助生成查询 |
| Scan Engine | 调用各 AI 搜索平台真实 API（v2 改进） |
| Analysis Engine | 正则初筛 + LLM 精细分析 |
| Content Generator | 缺口分析 + 文章草稿生成 |
| Web Dashboard | 数据展示 + 操作界面 |

## 配置项

| 配置 | 环境变量 | 说明 |
|------|----------|------|
| Tavily API Key | `TAVILY_API_KEY` | 联网搜索 |
| LLM API Key | `LLM_API_KEY` | 分析模型（GLM/DeepSeek） |
| LLM Base URL | `LLM_BASE_URL` | API 端点 |
| LLM Model | `LLM_MODEL` | 模型名称 |
| DB Path | `GEO_DB_PATH` | SQLite 路径（默认 ./data/geo.db） |
| Cron Schedule | `SCAN_SCHEDULE` | 扫描频率（默认每天 8:00） |

---

## v2 核心改进：真实 AI 搜索替代 Tavily 模拟

### 设计反思
v1 用 Tavily 搜索 + LLM 模拟 AI 搜索引擎的回答。这本质是**用假数据做分析**：
- 各家 AI 搜索引擎（豆包、ChatGPT、Perplexity、Kimi）搜索源、排序逻辑、RAG 策略完全不同
- Tavily 搜到的 ≠ 这些平台搜到的
- GLM 模拟的回答 ≠ 用户真正看到的回答
- 监控意义大打折扣

### v2 方案
直接调各平台真实 API，拿到用户真正会看到的回答：

```
问题 → 并行调 5 个 AI 搜索 API → 各平台真实回答 → 分析品牌提及情况
```

### 需对接平台
| 平台 | API | 说明 |
|------|-----|------|
| Perplexity | pplx-online 模型 | 自带联网搜索，返回真实回答+引用 |
| OpenAI | ChatGPT web search | 用户最常用的 AI 搜索 |
| 豆包 | 字节方舟 API | 国内用户量大 |
| Kimi | Moonshot API | 国内常用，长文本强 |
| Gemini | Google AI API | 自带 Google 搜索 |

### 商业价值
- 能告诉客户："你在 Perplexity 提及率 15%，在豆包提及率 0%"
- 不同平台差异化分析 → 更精准的内容优化建议
- 从"模拟报告"变成"真实监控"，可信度和售价都能上去
