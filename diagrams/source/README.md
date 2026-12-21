# 流程图源文件

每张流程图使用一个独立、完整的 HTML 文件，并在 `../manifest.json` 中登记：

```json
{
  "diagrams": [
    {
      "file": "problem1-workflow.html",
      "stem": "fig01_problem1_workflow",
      "width": 2000,
      "height": 760
    }
  ]
}
```

依赖关系图使用 `workflow-dependency.css`。详细公式放在论文正文中，不要塞入拥挤的流程节点。
