# GEO Service - 项目记忆

> 每次开工前读这个文件。

## 项目概况
- **路径**: ~/clawd/geo-service
- **功能**: 帮企业做 GEO 优化（品牌在 AI 搜索可见度）
- **定价**: 3k-20k/月

## 当前状态
- MVP 代码 23 个文件
- v2 核心改动(2026-05-08): 扫描引擎从 Tavily 模拟改为直接调真实 AI 搜索 API
- 支持引擎: Perplexity / OpenAI / 豆包 / Kimi / Gemini
- 插件式架构，engines.py 注册引擎，config 自动发现有 key 的平台
- 下一步: 配 .env API key + 真实品牌测试

## 技术架构
- 插件式引擎注册（engines.py）
- config 自动发现有 key 的平台
- 基于 ClawX + OpenClaw
