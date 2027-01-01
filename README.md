# ORBIT AI Office · v1.0-rc6

独立的 Windows 本机三维办公室。提供明显区分的演示、真实工具与本地模型入口。候选版尚未通过全部真实模型验收。

**已有环境双击 Start-Office.cmd。新解压的副本请先运行 Install-Office.cmd，需要本机 AI 时再运行 Install-AI.cmd。** Windows 建议 Python 3.15 x64。正常使用不需要 Node.js，也不需要安装浏览器驱动。默认 http://127.0.0.1:8927/ 。启动器会拉起项目内的 Ollama，固定绑定本机回环端口 11435 或另选空闲端口。无模型时可继续使用工具。

计算中的歧义可在原任务内选项补充。复核以本轮输入、完成的工具步骤和交付版本为准。使用生成文案、日程和代码前请核对原始依据。

[中文快速启动](docs/QUICKSTART.md) · [验收和复测](docs/ACCEPTANCE.md) · [已知限制](docs/KNOWN-ISSUES.md) · [进度](docs/PROGRESS.md)

| 文件 | 用途 |
| --- | --- |
| contracts.py、quantities.py、amounts.py、verification.py | 任务交付、数字归属、单位、澄清与复核 |
| office.py | 仅本地 HTTP 服务、静态白名单与 Ollama 适配 |
| ai_install.py、local_ai.py、inference.py | 固定摘要安装、进程隔离、内存调度与真实生成指标 |
| structured.py、assist.py | 角色输出结构、AI 幻灯片与源码 ZIP 静态检查 |
| runtime.py、flow.py | SQLite 顺序队列、步骤约束、版本、交接、复核和下载 |
| workers.py、roles.py | 角色规则、模型结构校验和工具入口 |
| sources.py、lookup.py、calendar_tool.py | 已选资料读取、公开百科正文及本地待办 |
| artifacts.py | 可编辑文档生成和回读 |
| web/ | 三维场景、Canvas 回退、界面和静态演示 |
| acceptance/、tests/ | 虚构输入及验收程序，正常运行不自动读取 |

Three.js 0.160.1 随附 MIT 许可，见 web/vendor/THREE-LICENSE.txt。第三方 Python 依赖在安装时按 requirements.txt 获取。未来只读映射的设计见 INTEGRATION.md。本项目没有接入任何宿主系统。
