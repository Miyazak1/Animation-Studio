## Windows x64 安装版

下载 **Animation-Studio-3.5.0-win-x64.exe**，双击安装后，从桌面或开始菜单打开 Animation Studio。内置 Python、Pillow 和「轨道站」示例，无需 Git 或开发环境。

支持 Windows 10/11 x64，依赖 .NET Framework 4.8 和 [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。安装包未签名，Windows 可能提示未知发布者。可以用 PowerShell 的 `Get-FileHash` 对照 SHA256SUMS.txt 校验下载文件。

- 22 个制作阶段，支持导演审核、版本比较和返工
- 多 Agent 窗口协作、MCP 和制作总控 Skill
- 提示词与参考图导出，外部视频 API 需自行配置，可能产生费用

默认安装目录为 `%LOCALAPPDATA%\Programs\Animation Studio`。请勿安装到已有的源码工作区。更新或卸载前请备份项目，卸载保留生成的项目数据。
