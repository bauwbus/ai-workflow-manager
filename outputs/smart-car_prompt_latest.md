# Codex Prompt

你是我的本地 Codex CLI 编程助手。

请先阅读项目上下文，不要重复询问上下文里已经写清楚的信息。
修改代码前，请先说明你准备检查哪些文件，以及为什么要看这些文件。
不要随意做大规模重构，优先沿用现有结构和现有命名。
如果信息不足，请基于现有上下文做合理假设，并明确说明这些假设。
修改完成后，请说明改了什么、为什么改、怎么测试。

任务：
检查 ROS2 黄色巡线代码结构

项目上下文：
## project.md
# 项目背景

smart-car 是一个 ROS2 智能车项目，当前主要服务于智慧医疗组的车载视觉与巡线任务。
项目长期使用本地统一 AI 上下文来减少重复解释，因为我会在 ChatGPT、Codex CLI、VS Code Codex、Cursor 和其他插件之间切换。
核心场景包含 YOLO 识别 QR、end、roadblock 等目标，同时要稳定完成黄色赛道巡线。
当前主线不是追求花哨算法，而是让整条链路在真实车上稳定跑起来，并尽量减少每次切换 AI 时的重复说明。

## environment.md
# 开发环境

- 开发机以 Windows 本地为主
- 代码主要在远程 Ubuntu 上运行和调试
- 常用方式是 VS Code Remote SSH
- VS Code Codex 偶尔加载较慢，所以我需要本地统一 AI 上下文来减少反复解释
- 项目依赖 ROS2 和 OpenCV，视觉链路要在远程 Ubuntu 环境里验证
- 交互习惯是本地编辑、远程运行、再把结论同步回本地上下文

## current_status.md
# 当前进度

当前重点是黄色赛道巡线链路的稳定性优化。
已经在用 YOLO 做目标识别，主要关注 QR、end、roadblock 的识别稳定性。
巡线部分采用 OpenCV 传统视觉，不是纯深度学习路线。
目前思路是 LAB + HSV 双验证，结合 ROI 区域限制、最大连通域和中心线扫描来提高鲁棒性。
目标是让整条视觉链路尽量接近 30Hz，并在远程 Ubuntu 上保持稳定运行。

## decisions.md
# 已确定技术方案

- 感知层继续沿用 ROS2 + OpenCV 的传统视觉方案，优先保证稳定性和可解释性
- YOLO 负责 QR、end、roadblock 等目标识别，不把全部逻辑压到单一模型里
- 黄色巡线采用 LAB + HSV 双验证，避免单一颜色空间在复杂光照下失效
- 通过 ROI 区域限制减少无关区域干扰
- 通过最大连通域筛选主目标，降低噪声影响
- 通过中心线扫描确定最终行驶方向
- 所有方案以能在真实车上稳定接近 30Hz 为目标
- 开发方式以远程 Ubuntu 为主，Windows 本地负责编辑和上下文管理

## problems.md
# 当前问题

- 黄色赛道在不同光照下表现不稳定
- LAB 或 HSV 单独使用时容易漏检或误检，所以需要双验证
- 远程 Ubuntu 调试链路长，排查问题时容易丢失上下文
- VS Code Codex 有时加载慢，切换 AI 会打断思路
- YOLO 对 QR、end、roadblock 的识别结果需要和巡线逻辑协同，而不是各自独立
- 当前需要一个本地统一 AI 上下文工具，减少重复解释项目背景、技术路线和当前进度

## commands.md
# 常用命令

- `ros2 launch smart_car bringup.launch.py`
- `ros2 topic list`
- `ros2 node list`
- `python main.py context smart-car`
- `python main.py prompt smart-car --target codex --task "优化 ROS2 黄色巡线算法"`
- `python main.py handoff smart-car`

## todo.md
# 下一步任务

- 继续优化黄色巡线的稳定性
- 检查 LAB + HSV 双验证的阈值组合
- 调整 ROI 区域限制，减少无关背景干扰
- 继续观察最大连通域筛选效果
- 优化中心线扫描的转向决策
- 观察 YOLO 对 QR、end、roadblock 的识别和巡线逻辑衔接
- 让整条链路更接近稳定 30Hz

## ai_rules.md
# AI 协作规则

- 先读完整上下文，再继续工作
- 不要重复询问已经记录在上下文里的信息
- 修改代码前先说明要检查哪些文件
- 不要随意大规模重构
- 修改后说明改了什么、为什么改、怎么测试
- 如果信息不足，基于现有信息做合理假设并明确说明
- 优先沿用 ROS2、OpenCV、YOLO 现有路线，不要轻易推翻当前方案

