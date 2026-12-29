# Animation Studio

面向动画导演的 Windows 制作工作台。用 Codex 或其他 Agent 整理脚本与资产，在工作台里比较版本、观看样片、记录审核意见。V3.5 按 22 个制作阶段切换工作区，导演保留最终审核权。

## Windows 安装包

在 [GitHub Releases](https://github.com/Miyazak1/Animation-Studio/releases/latest) 下载 Windows x64 的 .exe 安装包，按向导安装。内置 Python 和 Pillow，需系统提供 .NET Framework 4.8 和 WebView2 Runtime。详见[安装说明](packaging/release.md)。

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
.\.venv\Scripts\python.exe local-tools/test_stage.py
.\.venv\Scripts\python.exe local-tools/test_agent_mcp.py
.\.venv\Scripts\python.exe local-tools/test_cloud.py
```

[MIT License](LICENSE)
