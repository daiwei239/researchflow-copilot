# ResearchFlow Copilot

ResearchFlow Copilot 是一个基于 **LangGraph** 构建的多任务分析助手，面向论文 / 文档分析、岗位 JD 分析和 GitHub 仓库分析等场景，目标是把“输入内容 → 检索/解析 → 多阶段分析 → 最终报告 → 历史持久化”串成一个可扩展的 Agent 工作流系统。

当前项目重点不只是“调用大模型生成一段结果”，而是围绕 **多分支任务路由、结构化分析、可追踪执行过程、历史持久化** 来构建一个更接近真实 Agent 系统的原型。

---

## 项目目标

这个项目主要解决三个问题：

1. **不同类型输入的统一分析**
   - PDF / 文档
   - 岗位描述（JD）
   - GitHub 仓库

2. **把分析过程做成可编排的工作流**
   - Dispatcher 做任务识别
   - 不同任务走不同分析链路
   - 文档分析支持多 Agent 拆解
   - GitHub 分析支持仓库结构级分析，而不只是 README 摘要

3. **把结果和过程沉淀下来**
   - 保存最终报告
   - 保存中间分析结果
   - 保存 GitHub 抓取到的 artifact
   - 支持通过历史接口回看分析记录

---

## 当前已完成功能

### 1. 多任务分析入口
当前支持三类任务：

- **document_analysis**
  - 面向 PDF / 论文 / 技术文档
- **jd_analysis**
  - 面向岗位描述、招聘文本
- **github_analysis**
  - 面向 GitHub 仓库链接

通过 Dispatcher 节点自动识别任务类型，并分流到对应工作流。

---

### 2. LangGraph 工作流编排
项目当前使用 LangGraph 搭建分析图，核心链路包括：

- `dispatcher`
- `retrieval`
- `analysis`
- `jd_analysis`
- `github_analysis`
- `report`

其中文档分析分支已经升级为更细粒度的多 Agent 结构。

---

### 3. 文档分析多 Agent 拆解
`document_analysis` 分支目前不是单一分析节点，而是拆成了多个子阶段：

- `planner`
- `summary`
- `method`
- `strengths`
- `limitations`
- `conclusion`
- `reviewer`

整体流程大致为：

`retrieval -> planner -> 多个子分析节点 -> conclusion -> reviewer -> report`

这样做的目标是：

- 让分析结果更结构化
- 让每个子任务职责更明确
- 让后续更容易扩展并行执行 / fan-out fan-in
- 让最终报告更接近正式论文分析格式

---

### 4. 文档解析与检索增强
文档分析部分已经具备以下能力：

- PDF 上传支持
- 文档文本提取
- 向量检索
- 轻量 rerank
- 面向分析任务的上下文整合

当前这部分已经完成了从“输入文档”到“结构化分析报告”的基本闭环。

---

### 5. GitHub 仓库增强分析
`github_analysis` 分支已经从早期“只读 README”升级为“面向完整仓库结构的分析”。

当前 GitHub 分析支持抓取并使用以下信息：

- `repo_readme`
- `repo_tree`
- `repo_dependency_text`
- `repo_config_text`

也就是说，分析模型看到的不再只是 README，还包括：

- 仓库目录结构
- 依赖文件内容
- 配置文件内容
- 工程化信息

因此最终报告已经能够覆盖：

- 项目定位
- 技术栈
- Agent / Workflow / Memory / RAG 能力判断
- 学习价值
- 简历价值
- 局限性分析

---

### 6. GitHub artifact 持久化
GitHub 分支当前已经完成 artifact 持久化打通。

当前会被保存到 SQLite 历史记录中的 GitHub 字段包括：

- `repo_url`
- `repo_readme`
- `repo_tree`
- `repo_dependency_text`
- `repo_config_text`

这意味着 GitHub 分析不再只是“一次性调用”，而是已经具备：

- 分析结果可回查
- 仓库上下文可回查
- 后续支持多轮追问的基础

---

### 7. SQLite 历史记录持久化
项目当前已经接入 SQLite 历史存储，支持保存：

- `task_type`
- `user_query`
- `document_path`
- `source_text`
- `repo_url`

以及文档分析相关中间结果：

- `planning_result`
- `summary_result`
- `method_result`
- `strengths_result`
- `limitations_result`
- `conclusion_result`
- `review_result`

以及 GitHub 分析相关 artifact：

- `repo_readme`
- `repo_tree`
- `repo_dependency_text`
- `repo_config_text`

以及最终输出：

- `final_report`
- `messages_json`

---

### 8. FastAPI 接口
当前项目已提供 FastAPI 接口，支持：

- `/analyze`
- `/analyze-document-upload`
- `/history`
- `/history/{record_id}`

目前通过 `/history/{record_id}` 已经可以回查 GitHub 仓库分析详情，包括保存下来的 artifact。

---

### 9. CLI 调试方式
除了 FastAPI 接口外，项目也支持通过命令行直接运行单次分析，便于开发调试。

例如 GitHub 分析场景可以通过传入仓库链接和问题来测试当前工作流输出。

---

## 当前系统能力总结

从能力上看，ResearchFlow Copilot 目前已经不是一个简单的“问答脚本”，而更接近一个轻量 Agent 系统原型，具备以下特征：

- **任务路由**
- **多分支工作流**
- **多 Agent 结构化分析**
- **文档检索增强**
- **GitHub 仓库结构级分析**
- **分析过程可追踪**
- **SQLite 历史持久化**
- **FastAPI 服务化接口**

---

## 项目架构概览

当前整体架构可以概括为：

```mermaid
graph TD;
        __start__(<p>__start__</p>)
        dispatcher(dispatcher)
        retrieval(retrieval)
        analysis(analysis)
        jd_analysis(jd_analysis)
        github_analysis(github_analysis)
        report(report)
        unsupported(unsupported)
        planner(planner)
        summary(summary)
        method(method)
        strengths(strengths)
        limitations(limitations)
        conclusion(conclusion)
        reviewer(reviewer)
        __end__(<p>__end__</p>)
        __start__ --> dispatcher;
        conclusion --> reviewer;
        dispatcher -.-> github_analysis;
        dispatcher -.-> jd_analysis;
        dispatcher -.-> retrieval;
        dispatcher -.-> unsupported;
        github_analysis --> report;
        jd_analysis --> report;
        limitations --> conclusion;
        method --> conclusion;
        planner --> limitations;
        planner --> method;
        planner --> strengths;
        planner --> summary;
        retrieval --> planner;
        reviewer --> report;
        strengths --> conclusion;
        summary --> conclusion;
        report --> __end__;
        unsupported --> __end__;
        classDef default fill:#f2f0ff,line-height:1.2
        classDef first fill-opacity:0
        classDef last fill:#bfb6fc  
```
```bash
uvicorn app.server:app --reload
```