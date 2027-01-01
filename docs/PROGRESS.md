# ORBIT 独立版开发日志

## 2027-01-01 · v1.0-rc6，保留候选版

从 RC4 的未提交检查点继续。RC5 将数值双路径从 16/32 修复到 32/32，并在真实界面验证原任务澄清。RC6 修订模型分工、收支复核、日程语义、上传权限、撤权、修订依赖及版本下载。通过 UTAR 六步和 Office 原生回读。详细日志见 [RC-PROGRESS.md](RC-PROGRESS.md) 最新章节。

在相同源码、合成时钟与独立模型下首次运行 80 道内部新题。2B 27/80、4B 46/80、自动 54/80。自动模式含真实工具。后续改动的定向回归单独计分，不能用于发布。参见 [验收](ACCEPTANCE.md) 和 [限制](KNOWN-ISSUES.md)。开发指令、原始证据、私有模型和用户库不随包分发。

工作区恢复时先核对 Git、进程和 docs/evidence/rc6/20270101-1703/commands.txt。原题日志可在根目录用 PowerShell 只读重判。下列命令不加载模型，不覆盖首答。

~~~powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 -c "import sys;sys.path.insert(0,'tests');from fresh_report import report;report('rc6-20270101-1709')"
& $py -B -X utf8 -m unittest discover -s tests -v
node tests/engine.cjs
~~~

## 2026-12-31 · v1.0-rc4，正式发布未通过

基于 RC2 延续开发。RC3 修复样本选择错误、团队漏交附件和仅用文字复核，RC4 增加分步结果核对、日程改口、来源警告、明确权限、历史隔离、失败恢复及真实双模型评测。UTAR 三版文件、跨项目撤权、独立主题后续请求已在 Chrome 下载验证。模型首轮成绩未达到原有门槛。

[阶段记录及恢复位置](RC-PROGRESS.md) · [各版本证据和首答评分](ACCEPTANCE.md) · [使用范围](KNOWN-ISSUES.md)

续跑完成错题分批复测和证据核对，新增年单利、算式与结论冲突检查、代码表达式静态验证、原文指令隔离、审核方向核对与时钟兼容。六项 Chrome 新任务通过，f02 共 58 项原题与实际生成记录匹配，严格内容仍有失败。详见验收记录顶部和 RC-PROGRESS 的末尾。

以下为此前的进度。

## 2026-12-31 · v0.1 基线

- 实际根目录为工作区下的 Orbit-Office，无 Git，无 AGENTS.md，原版没有进度文件。已读完整执行说明、项目文档、自有源码、测试与四份合成资料。Three.js 原样保留。
- Windows，py -3 注册 3.12，启动被拒绝（101），改用 python 3.15.2。python -B -m unittest discover -s tests -v（6 项）、python -B office.py --help、node tests/engine.cjs 和 node --check web/{engine,app,office}.js 均 0，详见 evidence/baseline*.log。Node 26.13.1。
- nvidia-smi 显示 NVIDIA GeForce RTX 3050 Laptop GPU 总 4096 MiB，初查可用 3962 MiB。未找到 Ollama CLI 或 11434 TCP 监听，未访问任何模型目录。无自动下载。pip 首次连接 PyPI 被沙箱拦截。
- 下一步在 .venv 下运行 python -B tests/browser.py baseline 复现 Nexus，再增加真实计算和历史恢复用例。

## v0.2 · 工具 PASS，模型 BLOCKED

- 空白 Chrome 真实分派复现演示模板，见 evidence/demo.png。新 tests/test_runtime.py 与 tests/browser.py 先因缺模块和启动参数失败。
- 新增 runtime.py、workers.py、web/workspace.js，修改 office.py 和前端接入 SQLite、版本轮询、单线程工具与模型记录、历史只读导入、暂停与重试。requirements*.txt 来自 .venv 冻结。
- .venv\Scripts\python -B -m unittest discover -s tests -v 9/9，node tests/engine.cjs 0。tests/browser.py nexus 首轮结果通过但退出时 Windows 文件锁报 32，改为直接启动基础解释器并保留环境包路径后退出 0，两次刷新分别有 1420.00 / 44.38% 和 1320.00 / 41.25%，见 evidence/nexus-{0,1}.png。随机变体、零收入、重复提交、空模型已测。
- 127.0.0.1:11434 TCP 10061。没有本机模型实测，保留阻塞。下一条命令 .venv\Scripts\python -B -m unittest discover -s tests -p test_roles.py -v。

## v0.3 · 单人工具 PARTIAL

- 新增 sources.py、roles.py、calendar_tool.py、lookup.py、tests/test_roles.py；接入资料预览、草稿标注、成员偏好、项目切换、撤权和本地待办。明确公开词条后才允许选择 Wikipedia。
- 新用例初跑 2 FAIL / 2 ERROR。修复后 unittest discover 13/13 通过。预算来自 CSV，错误稿定位 L3–L5；时钟 2026-12-31 20:00，中文、英文、马来语跨年预览和确认去重通过。模型仍阻塞，公开检索和各人 UI 待测。
- 下一条命令 .venv\Scripts\python -B -m unittest discover -s tests -p test_artifacts.py -v。

## v0.4 · 文件回读 PASS，整体验收 PARTIAL

- 新增 artifacts.py、tests/test_artifacts.py，修改 runtime.py、office.py、workers.py 和下载面板。创建任务独立目录，清单随任务持久化，保存后比对字节和下载摘要。文件可编辑。
- 新测先报 StopIteration 与 IndexError，再跑 15/15 通过。核对公式及缓存、图表、页数、备注、段落、讲稿长度、ICS 时区和 ZIP 内容。损坏文件转部分完成，跨项目下载拒绝。公开词条首次请求 10013，未获取资料。
- 下一条命令 .venv\Scripts\python -B -m unittest discover -s tests -p test_flow.py -v。待核对团队交付和真实界面。

## v0.5 · 协作回归 PASS，开放任务 PARTIAL

- 新增 flow.py、tests/test_flow.py。首测全队误走单一 Nexus，返工未触发。修正后 20/20 通过。预算路径按依赖排序，Echo 独立从资料和本轮文件回读，返工上限两轮。切换 4 分钟仅重建讲稿和复核，修改一月支出重建计算。取消迟到回包和写失败已注入测试。Wikipedia Budget 明确启用后获得 1313 字符。
- 改派限具备对应能力的角色，AI 全队为文字协作。界面、设备、解压和真实模型待独立验收。下一条命令 .venv\Scripts\python -B tests/browser.py full。

## v1.0 候选验收 · 进行中

- 新增 Install-Office.cmd、Diagnose-Office.cmd、tests/{accept_ui,profile_ui,models,test_boundaries}.py，修复暂停、目录占用、完整性与证据缺失。Chrome 自带沙箱在受限进程中卡住，终止本次测试实例，改在获准环境使用隔离配置。首次单人 Orion 缺资料误判已修；Nova 内嵌测试页关闭，改用独立离线、拦截网络和 CSP 限制的浏览器页。双标签需独立 context，修正后通过。
- tests/browser.py full 退出 0。七人正常与缺资料均通过，课表 1→2→3→4→1 周切换成功。实测季度 4020 / 41.02%，讲稿 629 → 504 词，仅改稿时表和 PPT 字节不变。改支出后季度 3920 / 40%。PowerPoint 只读渲染全部 5 页，已修正截断纵轴和网格线，复测见 evidence/slide-*.png。
- tests/browser.py layout 首次草稿刷新丢失，修正后四档尺寸和 28 次点选通过。新增 9 项边界回归初跑 3 FAIL，修复后 29/29。获明确授权检测独立 Ollama，沙箱内外均未取得模型列表，仍 BLOCKED。下一条命令 .venv\Scripts\python -B tests/browser.py profile，然后复查本地服务及解压测试。

## v1.0-rc1 · 交付检查（未授予正式版）

- tests/browser.py profile、legacy、reconnect 均 0。WebGL 实际为 Intel UHD，真实文件生成加相机切换 24 FPS，Canvas 14.3 FPS。证据见 evidence/performance.json。未实测模型负载与独显推理。
- 新增 tests/test_modes.py。首测模型模式漏交文件，已改成带附件的全队多步流程先执行工具，再附模型意见。该环节只用结构测试替身，真实模型仍待验。34 个 unittest 通过，pip check、Node 引擎与四个脚本语法均退出 0。Chrome full 再次通过，保留样本在 evidence/deliverables、evidence/weekly.zip、evidence/local-event.ics。样本按用途简化文件名，复核中保留下载原名和摘要。
- 新增 tests/release.py 白名单打包。首次中文带空格路径安装脚本查找失败，明确 .\ 前缀后 tests/release.py --check 退出 0。在独立路径以本地 wheel 缓存新建 .venv，Install-Office.cmd、Start-Office.cmd --diagnose、动态端口 --smoke-test 实际 HTTP 白名单和队列、解压后 34 项测试及 Node 全通过。压缩包 dist/Orbit-Office-v1.0-rc1.zip。未测双击自动弹出浏览器。
- 2026-12-31 14:45 马来西亚时间再次检查，未发现 11434 监听，已获独立服务使用授权，未接入其他项目。当前为候选版。恢复命令 .venv\Scripts\python -X utf8 -B -c "import office;print(office.list_models())"。可用时按 ACCEPTANCE.md 指引跑 tests/models.py --model 已安装模型名，并检查全部回答、真实模型配合镜头的设备占用和其余限制后再判定。

## 新一轮 · 独立 AI 环境（2026-12-31 15:05）

用户明确仅授权官方 Ollama Windows 便携包及 qwen3.5:2b-q4_K_M、qwen3.5:4b-q4_K_M。保留 rc1 压缩包及旧证据。原 34 测试通过。Win11 Pro 64 位，i5-12500H 16 逻辑核，物理内存 16004 MiB，启动前约 5248 MiB 可用，C 盘可用约 50.5 GiB，RTX 3050 Laptop 4096 MiB 空闲 3962 MiB。11435 可用。
官方 GitHub 发布 0.40.26，ZIP SHA-256 29af00634c3e9122d0c48bc4973b96b5a1fd62ce359b0a25043c36c522bfc891 校验一致。ai_install.py 按固定清单校验每层，.orbit-ai 仅在项目内。2B 已下载，正在下载 4B。tests/test_local_ai.py 先缺模块失败，接入 local_ai.py 后 4 项通过。下一条命令 .venv\Scripts\python -X utf8 -B ai_install.py 可断点续传及复验。

## 15:22 · 实际推理已接通，质量未通过

两个官方 qwen3.5 权重逐层校验通过。新服务绑定 127.0.0.1:11435，版本 0.40.26，运行日志显示 cloud disabled: true。tests/probe_ai.py 初测 4B 默认混合 16/33 层，冷首响应 147574ms、5.33 tokens/s；2B 25/25 层，7352ms、76.9 tokens/s。4B 调至 28 层、批量 128 后实测约 25 tokens/s。原始问题、回答、判分参考、分步耗时和采样见 docs/evidence/live。
tests/live_suite.py 2b small01 26/80，4b big01 38/80（先 15 项再断点续跑）。含每人 10 项及 10 项四步协作。各有失败，退出非零，未冒充通过。发现格式、引用、时间和计算问题。两个模型首轮提示约束不同，待同条件复测。新界面显示连接与硬件。模型文档交付 tests/test_assist.py 首跑 2 FAIL 1 ERROR，修复后全部 41 测试通过。下一命令 .venv\Scripts\python -X utf8 -B tests/browser.py ai。

## 15:27 · 同条件复测与界面回读

small02 80 项均有实际模型指标，44/80 过原评分，Luna 0/10。big02 正在跑。原始 JSON、输出和实际生成时长均已分开保留。tests/test_dates.py 首次导入失败，已新增 parse_local 并修复日期、中文数字、时长及跨午夜，47 项 unittest 通过。Chrome AI 已回读三页雨水收集幻灯片，Nova 初次缺少 assert 被拒绝。已将模型函数源码和断言分为两字段，待重跑。续跑命令 .\.venv\Scripts\python -X utf8 -B tests/live_suite.py 4b big02。

## 15:30 · 两组 80 题完成，仍不放行

tests/report_live.py small02 big02 退出 0。两模型各 110 次有指标的真实生成，每人 10 项，协作 10 项每题 4 次调用。2B 44/80，4B 65/80。原评分均退出非零（脚本 2），汇总在 docs/evidence/live/small02-big02-summary.json。4B 暖机首响应中位 260ms、24.88 tokens/s，系统可用内存最低 124 MiB，需优化。test_switch 初始 2 ERROR，修复回收显存估算后 3/3。已隔离后续 Chrome 证据至 docs/evidence/rc2/时间戳/，保留旧版证据。tests/browser.py ai 与 liveflow 运行中。

## 15:33 · 浏览器与交叉核对

tests/browser.py ai 退出 0。rc2/1798702186244/live 记录 Nexus、Vision、Nova 的真实 2B 调用和下载。雨水 PPTX 可回读，Python ZIP 函数及断言静态检查通过。生成中切镜 WebGL 23.8 FPS。tests/browser.py liveflow 首轮退出 1，rc2/1798702218911 记录 4B 协作文件回读通过，发现 Orion 编造成员、Luna 模型草稿年份错误（独立工具预览正确），复核意见也有职责混淆。新增 test_crosscheck 初始 5 FAIL，后加时钟与花名册 2 FAIL，修复后 7/7。补回多语言日程和统计工具、同名资料检查、单步团队交付。tests/tune_gpu.py 首次第三题超出 250 token，保留已完成两项约 40 tokens/s。正复测 32 层与 90 秒驻留、低内存调度和 Chrome liveflow。

## 15:37 · Windows 启动与第二次质量防护

tests/launcher.py 初始 --require-ai 参数缺失退出 1，新增真实启动检查后退出 0。rc2/1798702502294 两轮 CMD 分别使用 11435 与 65259，HTTP 读回两个模型并验证云关闭。tests/tune_gpu.py 七个真实生成成功，32 层约 40 tokens/s，见 rc2/1798702432495/gpu.jsonl。此项测速度，不计入 80 题。调度低内存与分层测试先失败后修复，58 项自动化及 Node、pip 检查通过。
Chrome 再次验证模型与工具分开后，Luna 模型给出当天，独立工具预览才正确。rc2/1798702533208 保留记录。新增测试拦住混淆审核意见和文件实测结论的问题，已分开展示。为没有显式日期的日程补充本地日历对照，交叉核对共 8 个测试通过。正在按原题和标准复测 big03、small03。统计模型时只计模型步骤，不将工具校正计为模型命中。中断后运行 .\.venv\Scripts\python -X utf8 -B tests/live_suite.py 4b big03 和 2b small03，再运行 tests/browser.py liveflow。

## 15:39 · 32 层复测与掉线恢复入口

big03 4B 66/80（82.5%），独立日期与数值复算 15/15。110 次生成，暖机中位 41.22 tokens/s，首响应 214ms，整卡最高 2828 MiB，系统可用内存最低 958 MiB。手选 4B 按请求保留，自动选择时按余量降级。small03 已进入协作题。新增 tests/auto_models.py 准备实测切换、排队、掉线和重试。tests/test_office.py 先失败，修复后 7/7。设置仅在用户手动点击时可重新启动项目本身的独立服务，--no-ai 禁止。下一条命令 .\.venv\Scripts\python -X utf8 -B tests/auto_models.py。

## 15:43 · 真实设备切换、并发提交及浏览器复测

03 轮记录已汇总 small03-big03-summary.json。2B 45/80、4B 66/80，各有 15 项工具独立复算通过，未加到模型分数。两轮 tests/auto_models.py 均退出 0，真实队列顺序 2B → 4B → 复用 4B。首次切换仅约 13 tokens/s，新增显式释放本进程旧模型，test_switch 初始 ERROR 后 4/4。复测 rc2/1798702932096 释放耗时 2262 ms，切到 32 层后为 41.39、42.43 tokens/s，三项排队为 3、6573、14467 ms。两次测试均只停止本测试启动的私有进程，工具仍可用，重新启动并重试成功。
tests/browser.py full 退出 0，rc2/1798702921040 记录 3 个版本、七人正反用例及下载。ai 再跑退出 0，rc2/1798702977376/live 记录 23.8 FPS 与 ZIP、PPTX。liveflow 在 rc2/1798702852314 退出 0，修正后的 Luna 跨年时段与 Orion 实名通过。手工复读 Echo 发现一次空泛的格式提示，补充草稿/原文身份和行号、逐条结构及原文金额断言，测试先 FAIL 后修复至 9/9。下一命令 tests/browser.py liveflow、tests/release.py --check。

## 15:46 · 发行包首次验收与 Echo 二次修复

tests/browser.py layout 退出 0，rc2/1798703011920 四个尺寸，已复看 375×667 总览和 393×852 近景。tests/release.py --check 首轮 69 文件打包、中文路径安装和首次回归 0。此前 62 个 unittest 通过。liveflow 记录 rc2/1798703019363 中 Echo 三个问题均定位，但模型建议金额错误。新增非验收数据 test_draft_recompute 首次失败，已在模型前增加明确标注的复算步骤并将立场与依据结构化。test_crosscheck 10/10。最终需要运行 tests/browser.py liveflow、全套 unittest、tests/release.py --check，失败题继续保留，禁止标记 v1.0。

## 15:47 · 候选版 rc2 交付检查

63 个 unittest、node tests/engine.cjs、五份脚本语法、pip check 与帮助均 0。最终 tests/browser.py liveflow 退出 0，rc2/1798703155753 留下包含 4B 任务、三项草稿审查、跨年日程和下载回读的完整证据。工具独立复算后，Echo 模型正确指出 RM4200 应改成 RM4020，而年度单位和无依据原因同样需改。所有版本测试资料与 rc1 ZIP 保留。重新封装命令 .\.venv\Scripts\python -X utf8 -B tests/release.py --check。当前候选 dist/Orbit-Office-v1.0-rc2.zip，正式版未通过。后续重点是本地模型的日程换算、复核一致性、依赖规划及未覆盖的通用任务。独立环境已经安装，重启项目无需重新下载。
