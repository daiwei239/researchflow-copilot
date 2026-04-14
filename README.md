# ResearchFlow Copilot

一个基于 **LangGraph** 的多任务研究与项目分析助理，面向 **技术文档分析** 与 **岗位 JD 分析** 两类典型场景，支持任务路由、内容分析与结构化报告生成。

## 项目简介

ResearchFlow Copilot 不是一个通用聊天机器人，而是一个围绕 **“任务识别 → 内容分析 → 报告生成”** 构建的小型 Agent 工作流系统。

当前版本支持两类任务：

- **Document Analysis**：输入 PDF 文档，自动完成解析、检索、分析与报告生成
- **JD Analysis**：输入岗位 JD 文本，自动提取核心要求、加分项与准备建议

系统通过 **Dispatcher → 对应分析链路 → Report** 的方式运行，并使用 **LangGraph** 进行工作流编排。

## 当前已实现能力

- 基于 **LangGraph** 的工作流编排
- `DispatcherAgent` 任务识别与分支路由
- `document_analysis` 文档分析链路
- `jd_analysis` 岗位分析链路
- 结构化中间结果设计（JSON）
- 统一 Markdown 报告生成
- 自动保存最终报告到本地 `outputs/` 目录

## 工作流概览

### 文档分析
`Dispatcher -> Retrieval -> Analysis -> Report`

### 岗位 JD 分析
`Dispatcher -> JDAnalysis -> Report`

## 技术栈

- Python
- LangGraph
- OpenAI Compatible API
- PyPDF
- python-dotenv
- FastAPI（已完成基础接入准备）

## 项目定位

这个项目的重点不是“把大模型接起来”，而是把一个 Agent 应用拆成清晰的节点与状态流：

- **任务路由**
- **文档处理**
- **分析生成**
- **统一报告输出**
- **可扩展的工作流结构**

```mermaid
graph TD;
        __start__([<p>__start__</p>]):::first
        dispatcher(dispatcher)
        retrieval(retrieval)
        analysis(analysis)
        jd_analysis(jd_analysis)
        report(report)
        unsupported(unsupported)
        __end__([<p>__end__</p>]):::last
        __start__ --> dispatcher;
        analysis --> report;
        dispatcher -.-> jd_analysis;
        dispatcher -.-> retrieval;
        dispatcher -.-> unsupported;
        jd_analysis --> report;
        retrieval --> analysis;
        report --> __end__;
        unsupported --> __end__;
        classDef default fill:#f2f0ff,line-height:1.2
        classDef first fill-opacity:0
        classDef last fill:#bfb6fc
```