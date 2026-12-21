# 原始题面目录迁移记录

迁移日期：2026-09-11

## 目录调整

| 原目录 | 新目录 | 处理方式 |
|---|---|---|
| `A题/` | `data/raw/problem_A/` | 作为当前 A 题生产所需的原始题面、附件和 Excel 模板 |
| `B题/` | `archive/problem_statements/problem_B/` | 归档，不参与当前 A 题构建 |
| `C题/` | `archive/problem_statements/problem_C/` | 归档，不参与当前 A 题构建 |

原目录已清空并移除；文件内容未改写。迁移前后按文件逐项核对 SHA-256，哈希一致。

## 代码与验证

- `config.toml` 新增 `paths.problem_a_raw = "data/raw/problem_A"`。
- `validation.a_data_audit` 和 `validation.a_export_checks` 改为从该配置路径读取 A 题原始附件与模板。
- 输入审计通过：241 条环境记录、145 条半径记录、4 份模板。
- Excel 全单元格回读检查通过（`outputs/results/a_export_checks.json` 的 `passed=true`）。
- 未运行主模型、未修改正式结果、未生成或重绘图片。
