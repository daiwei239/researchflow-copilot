name: compare_summary_skill
description: Build an overall comparison summary from multiple documents' single-document summary and method outputs.
version: 0.1.0
skill_type: internal
supported_tasks:
  - compare_analysis

## 输入说明

- `document_results`: 多篇文档的分析结果列表。每项建议包含：
  - `title` / `name` / `document_name`
  - `summary_result` / `summary`
  - `method_result` / `method`
- `document_analysis_results`: 与 `document_results` 等价的别名输入。
- `documents`: 与 `document_results` 等价的兜底别名输入。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 整体对比摘要文本，用于概括多篇文档的共同点与差异起点。
- `meta`: 元信息，包含 `documents_count` 和 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 优先传入已经完成单篇分析的 `summary_result` 和 `method_result`，不要在本 skill 内重复做单篇文档解析。
- 建议为每篇文档提供稳定的标题字段，便于后续 compare report 或 UI 直接展示。
- 该 skill 适合做整体总览，不要把维度化细节分析全部塞到这里。
- 若上游文档结果为空，允许返回空字符串和说明性 `messages`，保持 compare workflow 的最小可运行性。
