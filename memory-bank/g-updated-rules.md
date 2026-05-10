# Generator Rules

## R1: 锚定 Memory Bank
每个提示词开头必须：
- 读取 memory-bank/ 下所有文档了解项目上下文
- 引用具体的文件路径和设计文档

## R2: 明确输入/输出/不碰
每个 Step 明确列出：
- Input: 读取哪些文件
- Output: 创建/修改哪些文件
- Do NOT touch: 不修改哪些文件

## R3: Python 规范
- 使用 Python 3.11+ 特性（type hints, f-strings, match-case）
- 异步优先（async/await）
- 类型注解所有公开函数
- Google 风格 docstring

## R4: FastAPI 约定
- 路由函数用 async def
- 使用 APIRouter 分组
- Pydantic v2 风格（model_config 替代 Config 类）

## R5: 数据库约定
- SQLAlchemy 2.0 风格（Mapped, mapped_column）
- 异步引擎（aiosqlite）
- UUID 用 String(36) + uuid.uuid4()（SQLite 不支持原生 UUID 类型）

## R6: 验证标准
每个 Step 必须有明确的验证方式：
- 可运行的命令
- 预期输出

## R7: 进度更新
每完成一个 Step，更新 progress.md 和 architecture.md。

## R8: LLM 调用统一封装
所有 LLM 调用收敛到一个 llm.py 模块。不要在各 service 中直接调 httpx/OpenAI。
好处：换模型只改一处，错误处理/重试逻辑集中管理。

## R9: SQLite 兼容性
SQLite 不支持原生 UUID、JSON 操作符、RETURNING 等高级特性。
- UUID → String(36) + lambda defaults
- JSON 字段可用 SQLAlchemy JSON type，但避免 JSON 查询
- 无 RETURNING → 用 flush + refresh 替代

## R10: Form 处理需要 python-multipart
FastAPI Form() 依赖 python-multipart 包，必须在 pyproject.toml 中显式声明。
否则运行时报 422 或 import 错误。

## R11: APScheduler 时区
AsyncIOScheduler 默认 UTC。中国项目必须显式传 timezone="Asia/Shanghai"。
否则定时任务执行时间与预期差 8 小时。

## R12: Tavily API Defensive Parsing
Tavily 返回格式不稳定（字段可能缺失、类型可能变化）。
解析时用 .get() + 默认值，不要直接索引。搜索结果可能为空列表。

## R13: 小项目 Dashboard 路由放 main.py
当页面路由 < 5 个时，直接放 main.py，不必拆 templates.py。
API 路由才需要按资源拆文件。
