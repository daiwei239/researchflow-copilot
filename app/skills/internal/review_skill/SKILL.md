name: review_skill
description: Reuse the current document reviewer sub-agent prompt and logic to perform consistency review across summary, method, strengths, limitations, and conclusion results.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - paper_review
  - consistency_review

## 输入说明

- `user_query`: 当前用户问题，会直接传入现有 ReviewerAgent。
- `summary_result`: 摘要结果。
- `method_result`: 核心方法结果。
- `strengths_result`: 创新点与优点结果。
- `limitations_result`: 局限总结结果。
- `conclusion_result`: 对当前问题的直接回答结果。
- `document_path`: 可选。用于保持与 document workflow 状态结构兼容。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 一致性复核结果，对应当前工作流里的 `review_result`。
- `meta`: 元信息，包含 `skill_name`、`result_field`、以及 sub-agent 返回的 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 先让上游五个分析结果尽量完整，再调用本 skill 做一致性复核，效果会更稳定。
- 本 skill 聚焦复核与对齐，不负责重新定义 summary、method、strengths、limitations、conclusion 的职责边界。
- 保持字段名与当前 workflow 一致，避免 reviewer 脱离现有状态结构。
- 如果上游结果为空，允许沿用当前 ReviewerAgent 的兜底输出，不强行生成审查内容。
