# uv 环境迁移说明

本项目已经为 uv 做好非侵入式准备，但当前整理阶段不修改论文、生产代码、验证程序、脚本和输出结果。uv 只负责 Python 解释器、虚拟环境和依赖安装，不改变模型运行逻辑。

## 当前状态

- `pyproject.toml` 已声明项目依赖和 Python 下限（`>=3.11`）。
- `.python-version` 固定为 `3.11`，便于 uv、pyenv 和本地编辑器识别。
- `.venv/` 仍是推荐的项目环境目录；uv 默认也使用该目录。
- 已安装 uv 0.12.13，并使用 Python 3.11.16 创建项目环境；`uv.lock` 已生成，后续应纳入版本控制。

## 推荐命令

在仓库根目录执行：

```powershell
uv venv --python 3.11
uv sync --locked
uv run python scripts\run_models.py
uv run powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1
```

`uv sync` 会根据 `pyproject.toml` 安装项目及其依赖；`uv run` 会自动使用项目环境，不需要手动激活 `.venv`。

## 没有 uv 时的兼容方式

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`requirements.txt` 暂时保留作为兼容入口。它与 `pyproject.toml` 的顶层依赖保持一致；锁文件用于 uv 用户获得更稳定的解析结果。

## 锁文件发布规则

`uv.lock` 是环境复现文件，应提交到 GitHub；`.venv/` 是本机生成目录，必须保持忽略。锁文件只记录依赖解析结果，不包含个人路径、模型结果或论文内容。
