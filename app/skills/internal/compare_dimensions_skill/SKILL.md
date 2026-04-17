name: compare_dimensions_skill
description: Generate dimension-based comparison analysis across multiple documents, covering research problem, core method, strengths and weaknesses, and applicable scenarios.
version: 0.1.0
skill_type: internal
supported_tasks:
  - compare_analysis

## 输入说明

- `document_results`: 多篇文档分析结果列表。每项建议包含：
  - `title` / `name` / `document_name`
  - `summary_result` / `summary`
  - `method_result` / `method`
  - `strengths_result` / `strengths`
  - `limitations_result` / `limitations`
- `document_analysis_results`: 与 `document_results` 等价的别名输入。
- `documents`: 与 `document_results` 等价的兜底别名输入。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 对比维度分析文本，至少覆盖：
  - 研究问题
  - 核心方法
  - 优缺点
  - 适用场景
- `meta`: 元信息，包含 `documents_count`、`dimensions` 和 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 优先在上游完成单篇文档的摘要、方法、优缺点提取，再调用本 skill 做结构化对比。
- 为了让“适用场景”分析更稳定，建议传入尽可能完整的 `summary_result` 与 `method_result`。
- 该 skill 更适合输出面向人阅读的维度化分析，而不是数据库级结构化 schema。
- 对于暂时缺失的单篇字段，允许保留说明性兜底文本，先保证 compare_analysis 主流程可运行。
