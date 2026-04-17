name: compare_conclusion_skill
description: Generate the final comparison conclusion from the user query and multiple documents' analysis results.
version: 0.1.0
skill_type: internal
supported_tasks:
  - compare_analysis

## 输入说明

- `user_query`: 当前用户的对比问题，是输出最终对比结论的核心问题输入。
- `document_results`: 多篇文档分析结果列表。每项建议包含：
  - `title` / `name` / `document_name`
  - `summary_result` / `summary`
  - `method_result` / `method`
  - `strengths_result` / `strengths`
  - `limitations_result` / `limitations`
  - `conclusion_result` / `conclusion`
- `document_analysis_results`: 与 `document_results` 等价的别名输入。
- `documents`: 与 `document_results` 等价的兜底别名输入。
- `compare_summary_result`: 上游整体对比摘要结果。
- `compare_dimensions_result`: 上游维度化对比分析结果。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 最终对比结论文本，用于回答用户在 compare_analysis 中的核心问题。
- `meta`: 元信息，包含 `documents_count` 和 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 尽量在 `compare_summary_result` 和 `compare_dimensions_result` 已经产出的前提下调用本 skill，这样最终结论会更稳定。
- 如果需要面向用户给出“推荐先读哪篇”或“哪篇更适合什么场景”，建议同时传入单篇 strengths / limitations / conclusion 结果。
- 该 skill 适合生成面向决策的最终结论，不建议承担完整维度分析的职责。
- 当上游 compare 输入还不完整时，允许先输出保守型结论，保持 compare_analysis 主链路可持续扩展。
