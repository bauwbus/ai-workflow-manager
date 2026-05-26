# 开发环境

- 开发机以 Windows 本地为主
- 代码主要在远程 Ubuntu 上运行和调试
- 常用方式是 VS Code Remote SSH
- VS Code Codex 偶尔加载较慢，所以我需要本地统一 AI 上下文来减少反复解释
- 项目依赖 ROS2 和 OpenCV，视觉链路要在远程 Ubuntu 环境里验证
- 交互习惯是本地编辑、远程运行、再把结论同步回本地上下文

