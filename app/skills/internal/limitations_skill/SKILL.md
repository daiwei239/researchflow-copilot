name: limitations_skill
description: Reuse the current document limitations sub-agent prompt and logic to summarize limitations from `user_query` and `retrieved_context`.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - paper_limitations
  - followup_document_qa

## 输入说明

- `user_query`: 当前用户问题，会直接传入现有 LimitationsAgent。
- `retrieved_context`: 文档检索上下文，是总结局限的核心依据。
- `planning_result`: 可选。若存在，则沿用当前子 agent 对 `limitations` 子任务的判断逻辑。
- `document_path`: 可选。用于保持与 document workflow 状态结构兼容。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 局限总结结果，对应当前工作流里的 `limitations_result`。
- `meta`: 元信息，包含 `skill_name`、`result_field`、以及 sub-agent 返回的 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 让 `retrieved_context` 尽量包含作者明确写出的局限、风险、适用边界或实验不足。
- 本 skill 直接复用现有 LimitationsAgent，不要额外扩展成全面批判性审稿任务。
- 如果 `planning_result` 未要求执行该子任务，应允许沿用当前 agent 的跳过行为。
- 在缺少充分证据时，优先返回谨慎总结，而不是放大未被文档支持的问题。
