# Vibe Coding Core — G/O/M Framework

## 角色定义

### G (Generator) — 提示词生成器
- 从 implementation-plan.md 的步骤 + 项目上下文中，生成初始提示词 P₀
- 遵循 g-updated-rules.md 中维护的规则
- 每个 Step 生成一个完整的、可复制粘贴的提示词

### O (Optimizer) — 提示词优化器
- 对照标准 Ω 检查清单优化 P₀
- 确保提示词精确、完整、可验证、模块化

### M (Meta-generator) — 元生成器
- 每个 Phase 完成后，分析 O 的优化过程
- 更新 g-updated-rules.md 中的规则

## Ω 检查清单

| 检查项 | 问题 |
|--------|------|
| Precision | 提示词是否精确到文件路径、函数名、参数？ |
| Completeness | 是否包含所有必要上下文（读哪些文件、什么约束）？ |
| Verifiability | 是否有明确的验证标准（命令+预期输出）？ |
| Modularity | 每步是否独立，不依赖未完成的前置步骤？ |
| Context Anchoring | 是否引用了 memory-bank 中的具体文档？ |
| Anti-Regression | 是否明确了"不要修改"的范围？ |
