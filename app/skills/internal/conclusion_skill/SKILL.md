name: conclusion_skill
description: Reuse the current document conclusion sub-agent prompt and logic to answer the current question directly from `user_query` and `retrieved_context`.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - paper_conclusion
  - followup_document_qa

## 输入说明

- `user_query`: 当前用户问题，是生成直接回答的主问题输入。
- `retrieved_context`: 文档检索上下文，是形成结论与直接回答的主要依据。
- `planning_result`: 可选。若存在，则沿用当前子 agent 对 `conclusion` 子任务的判断逻辑。
- `document_path`: 可选。用于保持 document workflow 状态兼容。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 对当前问题的直接回答，对应当前工作流里的 `conclusion_result`。
- `meta`: 元信息，包含 `skill_name`、`result_field`、以及 sub-agent 返回的 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 把该 skill 作为 document workflow 中面向用户问题的最终回答层，而不是替代 summary 或 method。
- 保持 `user_query` 原始语义，不要在 skill 内自行改写成新的问题定义。
- 上游若已经拆分出多个文档子任务，仍应继续传入一致的 `planning_result` 以复用当前逻辑。
- 若缺少 `retrieved_context`，接受现有 ConclusionAgent 的兜底行为，避免生成无依据结论。
