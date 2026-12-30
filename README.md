# Animation Studio

面向动画导演的 Windows 制作工作台。主要在 Codex 里用自然语言推进制作，也可与其他 Agent 协作。工作台按 22 个制作阶段切换视图，供导演对照版本、观看样片、决定采用或退回。

## V4.1 选图与修改

在工作台选中一张图片后，底栏给出保存回执。支持「锁定修改」，浏览其他内容不会切换本次目标。多选可指定主图和参考图。在同项目的 Codex 中描述修改要求，登记完成后工作台自动打开 A 原图与 B 新版。原图和导演审核记录均保留。详见[选图与修改](local-tools/选图与修改.md)。

## 建模与路线

1. **建模前先核对设计清单。** 按场景、人物、生物、服装和道具列出必需参考图。例如，场景要交代空间平面和尺度，人物要交代三视图和比例。
2. **由导演逐版审核，决定是否采用。** 可先用空间草模试机位。必需参考图通过后再做设计灰模，灰模通过后再做生产模型。在工作台可从参考图查关联模型与镜头，也可从渲染回图追溯模型和原始参考版本。
3. **按项目、场景或镜头选路线。** A 用灰模回图辅助 AI 生成，B 用生产模型在本机渲染，C 分层合成三维渲染与 AI 生成内容。也可保留纯 AI 流程。选定路线后，先关联样片，等导演正式通过再投产。

检查 Blender 工程与本机渲染需另装 Blender 5.3。若安装在自定义目录，请将环境变量 `BLENDER_EXE` 设为本机 `blender.exe` 的绝对路径。纯 AI 流程无需安装 Blender。详见[建模与路线](local-tools/建模与路线.md)。

## Windows 安装包

[下载 Animation Studio 4.1.0 · Windows x64](https://github.com/Miyazak1/Animation-Studio/releases/download/v4.1.0/Animation-Studio-4.1.0-win-x64.exe) · [版本说明](https://github.com/Miyazak1/Animation-Studio/releases/tag/v4.1.0) · [SHA-256 校验文件](https://github.com/Miyazak1/Animation-Studio/releases/download/v4.1.0/SHA256SUMS.txt)

安装包内置 Python 和 Pillow，需系统提供 .NET Framework 4.8 和 WebView2 Runtime。更新前请关闭工作台并备份项目。安装包未签名，Windows 可能提示未知发布者。详见[安装说明](packaging/release.md)。

## 从源码启动

准备 Windows x64、.NET Framework 4.8、WebView2 Runtime、PowerShell 7、Git 和 Python 3.11 或更高版本。在 PowerShell 中执行以下命令。

```powershell
git clone https://github.com/Miyazak1/Animation-Studio.git
cd Animation-Studio
pwsh -NoProfile -File ./setup.ps1
.\AnimationStudio.exe
```

安装脚本创建 Python 虚拟环境，安装 Pillow，下载并校验 WebView2 SDK，然后编译桌面程序。首次安装需要联网。请在普通用户桌面启动程序。

## 试用「轨道站」

首次安装时，若没有项目数据库，脚本会生成[示例项目](examples/init_demo.py)。打开资产拆解工作区，选择素材，再切换到相邻阶段查看工作区变化。切换视图不会代替人工审核。

- [工作台操作](local-tools/操作.md)介绍阶段导航、资产选择与审核。
- [Agent 协作](local-tools/Agent协作.md)介绍窗口并排和上下文交接。支持 MCP 的客户端可参考安装后生成的 `local-tools/animation-studio.mcp.json` 配置本地服务。窗口并排不会自动发送聊天消息。
- [视频与联动](local-tools/视频与联动.md)介绍提示词和参考图导出、外部视频 API、样片审核与返工。本地推理接口预留。云端任务可能产生费用，提交前确认供应商、素材和预算。
- [制作总控 Skill](animation-production-control/SKILL.md)包含制作顺序与审核规则，可直接阅读。

## 数据与测试

请单独备份项目数据库、原始素材和任务包。仓库采用文件白名单，默认忽略本地项目数据、生成的配置和编译产物。API 密钥请在工作台本机填写。

安装后可在示例副本中运行以下检查。云端测试使用模拟服务。

```powershell
.\.venv\Scripts\python.exe local-tools/test_editing.py
.\.venv\Scripts\python.exe local-tools/test_spatial.py
.\.venv\Scripts\python.exe local-tools/test_routes.py
.\.venv\Scripts\python.exe local-tools/test_stage.py
.\.venv\Scripts\python.exe local-tools/test_agent_mcp.py
.\.venv\Scripts\python.exe local-tools/test_cloud.py
```

[MIT License](LICENSE)
