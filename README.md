# Icepak Frontend Workbench

这是一个从零开始搭建的独立前端工作台骨架，目标是做一个 Icepak 风格的桌面界面，但后台仍然通过外部 Icepak 进程执行实际任务。

当前版本提供：

- 主工作台框架：菜单栏、工具栏、停靠面板、中央视口、底部日志。
- 模型树面板：展示项目结构和对象节点。
- 属性面板：展示当前节点的属性和值。
- 任务面板：展示后端任务状态和命令预览。
- 后端适配骨架：预留 Classic Icepak 命令构建和进程调度接口。

## 目录结构

```text
icepak_frontend/
  main.py
  run_icepak_frontend.sh
  run_icepak_frontend.bat
  README.md
  icepak_frontend/
    __init__.py
    app.py
    backend.py
    models.py
    shell.py
    theme.py
    workbench_state.py
    panels/
      __init__.py
      model_tree.py
      property_panel.py
      task_panel.py
      viewport_panel.py
```

## 启动方式

Linux:

```bash
cd icepak_frontend
python main.py
```

Windows:

```bat
cd icepak_frontend
python main.py
```

如果你沿用当前仓库的开发环境，Linux 下先执行：

```bash
source ~/miniconda3/bin/activate
conda activate pyside
```

## 架构说明

这个骨架刻意与现有工具启动器解耦，不复用现有 UI 代码，也不修改现有工程入口。后续可以按下面顺序逐步接入真实能力：

1. 在 `backend.py` 中补齐 Icepak 环境脚本、可执行文件和批处理命令构建。
2. 在 `workbench_state.py` 中接入真实项目扫描结果、模型树和属性映射。
3. 在各个 `panels/` 组件中接入真实对象编辑、网格规则、求解配置和结果视图。
4. 再决定是否把已有工具的执行链路迁移或桥接到这个新工作台。

## 当前定位

它现在是一个可运行的工作台骨架，不是完整的 Icepak 克隆。重点是先把桌面软件骨架、状态组织和后台接口边界搭出来，便于后续演进。