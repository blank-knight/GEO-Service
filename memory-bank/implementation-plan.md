# GEO Service — 实现计划

## Phase 1: 项目骨架 + 数据层

### Step 1.1: 初始化项目
- 创建 pyproject.toml（uv init）
- 配置依赖：fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite, httpx, pydantic-settings, jinja2, python-multipart, apscheduler
- 创建 .env.example
- 创建目录结构

### Step 1.2: 配置管理
- 创建 app/config.py
- 使用 pydantic-settings 读取环境变量
- 验证配置能正确加载

### Step 1.3: 数据库 + 模型
- 创建 app/database.py（异步引擎、session）
- 创建 app/models.py（Brand, Query, ScanResult, ContentGap, GeneratedContent）
- 验证：启动时自动建表

### Step 1.4: Pydantic Schemas
- 创建 app/schemas.py
- 为每个模型定义 Create/Update/Response schema

---

## Phase 2: 核心服务

### Step 2.1: 品牌管理服务
- 创建 app/services/brand.py
- CRUD 操作
- 验证：创建/查询/更新/删除品牌

### Step 2.2: 查询管理服务
- 创建 app/services/query.py
- CRUD + AI 辅助生成查询（调 LLM 根据品牌信息生成问题）
- 验证：为品牌自动生成查询列表

### Step 2.3: 扫描引擎
- 创建 app/services/scanner.py
- 实现 Tavily API 调用（异步 httpx）
- 实现搜索结果 → LLM prompt 构建
- 调 LLM 生成回答
- 存入 ScanResult
- 验证：输入查询，拿到 AI 回答并存入 DB

### Step 2.4: 分析引擎
- 创建 app/services/analyzer.py
- 正则层：品牌名/别名匹配
- LLM 层：结构化分析（提及次数、情感、竞品分布）
- 更新 ScanResult 分析字段
- 验证：输入回答文本，输出分析结果

### Step 2.5: 缺口分析
- 创建 app/services/gap.py
- 聚合 ScanResult 统计数据
- LLM 诊断内容缺口
- 创建 ContentGap 记录
- 验证：运行分析，生成缺口建议

### Step 2.6: 内容生成
- 创建 app/services/content.py
- 根据 ContentGap 生成文章草稿
- 存入 GeneratedContent
- 验证：根据缺口生成文章

---

## Phase 3: API + Dashboard

### Step 3.1: REST API
- 创建 app/api/ 路由文件
- 品牌、查询、扫描、内容 CRUD API
- 验证：curl 测试所有端点

### Step 3.2: Dashboard 页面
- 创建 app/templates/ 模板
- 首页 Dashboard（品牌概览、最新扫描结果）
- 品牌详情页（提及率趋势、竞品对比）
- 扫描报告页
- HTMX 局部刷新
- 验证：浏览器访问查看

### Step 3.3: 定时任务
- 在 app/main.py 中配置 APScheduler
- 默认每天 8:00 自动扫描
- 验证：触发手动扫描 → 查看结果

---

## Phase 4: 打磨 + 文档

### Step 4.1: 错误处理
- 全局异常处理
- API 错误响应统一格式
- 重试机制（API 调用失败）

### Step 4.2: 导出功能
- 扫描报告导出 CSV
- 文章草稿导出 Markdown

### Step 4.3: README + 部署文档
- 项目 README
- .env 配置说明
- 启动命令

---

## 里程碑总结

| Phase | 内容 | 交付物 |
|-------|------|--------|
| Phase 1 | 项目骨架 + 数据层 | 可启动的空壳 + DB 表 |
| Phase 2 | 核心服务 | 完整的扫描→分析→内容流水线 |
| Phase 3 | API + Dashboard | Web 界面可用 |
| Phase 4 | 打磨 + 文档 | 可交付的 MVP |
