# 原始数据

从[竞赛官网的 2026 年赛题页面](https://www.mcm.edu.cn/html_cn/node/27b6e148f8113f09b0269f64a02629fb.html)获取赛题。解压后将 `A题/附件/` 目录复制到 `data/raw/problem_A/` 下。公开仓库提供放置说明，官方文件在本地保留原样。

```text
data/raw/problem_A/附件/
├── 附件1.xlsx
├── 附件2.xlsx
└── 附件3/
    ├── result1.xlsx
    ├── result2.xlsx
    ├── result3.xlsx
    └── result4.xlsx
```

规则：

- 尽可能保留原始文件名。
- 不要直接修改原始文件。
- 在 `CONTEXT_INDEX.md` 中记录资料来源、下载时间、文件哈希、工作表名称、单位和编码。
- 清洗或转换后的数据写入 `data/processed/`。
- 当前生产题目原始资料位于 `data/raw/problem_A/`；其他题面原件归档在 `archive/problem_statements/`，不参与 A 题构建。
