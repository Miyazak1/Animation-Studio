## Animation Studio 4.0 新增功能

- **参考与建模** 按资产核对概念图、结构与尺度，支持设计图、Blender 工程、回图和镜头之间双向追溯。更换上游采用版时，受影响的版本会提示复核。
- **制作路线** 可在项目、场景或镜头级别选择灰模辅助 AI、本机渲染或混合制作，兼容纯 AI。路线样片由导演审核。
- **Blender 联动** 支持检查工程依赖、打开工作副本、按机位渲染、生成正交四视图和短帧序列。混合路线可管理分层依据与合成候选，实际合成另行完成。
- **制作总控 Skill** 已随应用更新，主要操作仍由 Codex 对话发起，工作台用于管理、对照与导演审核。

## Windows x64 安装说明

请下载下方的 `Animation-Studio-4.0.0-win-x64.exe`。双击安装后，从桌面或开始菜单打开 Animation Studio。安装包内置 Python、Pillow 和「轨道站」示例，无需 Git 或开发环境。

支持 Windows 10/11 x64，依赖 .NET Framework 4.8 和 [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。安装包未签名，Windows 可能提示未知发布者。可以用 PowerShell 的 `Get-FileHash` 对照 SHA256SUMS.txt 校验下载文件。

默认安装目录为 `%LOCALAPPDATA%\Programs\Animation Studio`。请勿安装到已有的源码工作区。从 3.5 更新时，先退出工作台并备份项目，再安装到原程序目录。首次读取项目时会升级数据库。卸载保留生成的项目数据。

### V4.0 使用提示

检查工程与本机渲染需另装 Blender 5.3。自定义路径可用 `BLENDER_EXE` 指定。纯 AI 路线无需 Blender。详见[建模与路线](https://github.com/Miyazak1/Animation-Studio/blob/v4.0.0/local-tools/建模与路线.md)。

### V3.5 已有功能

- 22 个制作阶段，支持导演审核、版本比较和返工
- 多 Agent 窗口协作、MCP 和制作总控 Skill
- 提示词与参考图导出，外部视频 API 需自行配置，可能产生费用
