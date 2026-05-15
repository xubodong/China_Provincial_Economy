# Python 环境检查

检查日期：2026-05-14

## 课程讲义要求

课程讲义建议安装 Anaconda 和 VS Code。VS Code 插件至少包括：

- Python
- Jupyter
- Pylance

## 本机环境

- Anaconda：已安装，`conda 25.11.1`
- VS Code：已安装
- Jupyter：已安装
- 已注册 kernel：`Python (Anaconda base - ds2026)`

## 已确认 VS Code 插件

- `ms-python.python`
- `ms-toolsai.jupyter`
- `ms-python.vscode-pylance`
- `ms-python.debugpy`

## 运行命令

```powershell
conda run -n base python codes/01_data_clean.py
conda run -n base python codes/02_visualization.py
```

## 说明

系统默认 `python` 指向 Python 3.14，但课程数据分析环境已配置为 Anaconda base。为避免破坏系统环境，本项目通过 `conda run -n base` 和 Jupyter kernel `Python (Anaconda base - ds2026)` 运行。

