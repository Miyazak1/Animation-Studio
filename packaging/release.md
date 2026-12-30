## 在工作台选图，在 Codex 里说修改要求

1. 在工作台打开图片。底部显示“已记录”时，当前项目的 Codex 可以按需读取选择。选图不会自动发送图片或消息。
2. 点击“锁定修改”，即可继续浏览其他画面。多选时可以指定一张主图和多张参考图。然后在 Codex 中描述要改的地方。
3. 新版登记后，工作台自动打开 **A 原图与 B 新版**，等待导演审核。正在填写审核意见时会延后切换。工作台关闭期间完成的修改会在下次启动时展示。

安装包包含制作总控 Skill V4.1。详见[选图与修改](https://github.com/Miyazak1/Animation-Studio/blob/v4.1.0/local-tools/选图与修改.md)。

## Windows x64 安装说明

请下载下方的 `Animation-Studio-4.1.0-win-x64.exe`。双击安装后，从桌面或开始菜单打开 Animation Studio。安装包内置 Python、Pillow 和「轨道站」示例，无需 Git 或开发环境。

支持 Windows 10/11 x64，依赖 .NET Framework 4.8 和 [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。安装包未签名，Windows 可能提示未知发布者。可以用 PowerShell 的 `Get-FileHash` 对照 SHA256SUMS.txt 校验下载文件。

默认安装目录为 `%LOCALAPPDATA%\Programs\Animation Studio`。请勿安装到已有的源码工作区。从 3.5 或 4.0 更新时，先退出工作台并备份项目，再安装到原程序目录。首次读取项目时会升级数据库。卸载保留生成的项目数据。

### 可选组件

- 检查工程或本机渲染时需要另装 Blender 5.3。纯 AI 路线无需安装 Blender。详见[建模与路线](https://github.com/Miyazak1/Animation-Studio/blob/v4.1.0/local-tools/建模与路线.md)。
- 使用外部视频服务需自行配置 API，可能产生费用。可继续手动导出提示词与参考图。
