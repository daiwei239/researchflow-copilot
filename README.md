# ResearchFlow Copilot

一个面向技术文档、GitHub 仓库和岗位 JD 的多 Agent 研究与项目分析助理。

## 第一阶段目标
完成文档分析最小工作流：
Dispatcher -> Retrieval -> Analysis -> Report

>LangGraph 节点统一返回状态增量，而不是原地修改整份 state。 这会让你的项目说明更像真的工程项目。
```bash
python -m app.main
```

```mermaid
graph TD;
        __start__([<p>__start__</p>]):::first
        dispatcher(dispatcher)
        retrieval(retrieval)
        analysis(analysis)
        report(report)
        unsupported(unsupported)
        __end__([<p>__end__</p>]):::last
        __start__ --> dispatcher;
        analysis --> report;
        dispatcher -.-> retrieval;
        dispatcher -.-> unsupported;
        retrieval --> analysis;
        report --> __end__;
        unsupported --> __end__;
        classDef default fill:#f2f0ff,line-height:1.2
        classDef first fill-opacity:0
        classDef last fill:#bfb6fc
```

## 第二阶段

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