# ORBIT 独立版候选验收 · 2026-12-31

环境为 Windows、Python 3.15.2 x64 项目 .venv、Node 26.13.1、桌面 Chrome 无头隔离配置和 PowerPoint。运行目录为 Orbit-Office。下述证据路径相对源码的 docs/evidence。压缩包只包含代码、依赖清单、许可、文档、验收脚本和合成测试输入，不附测试数据库、运行日志、用户项目或模型。

## v1.0-rc2 · 本机模型已接通，正式发布未通过

本轮独立服务和模型执行 PASS，严格内容验收 FAIL。80 道新题包括每名员工各 10 道与另外 10 道四步协作。两种模型都做了相同的 80 道题，合计 160 个任务、220 次生成。反复调试用的是同一题集，成绩不能代表未见任务。原有 01、02 轮记录未删除。仅 03 轮为本次最终同条件对照。

| 负责人 | 2B 通过 / 10 | 4B 通过 / 10 | 内容检查和局限 |
| --- | ---: | ---: | --- |
| Orion | 8 | 9 | 原始步骤与依赖。4B 第 1 题把排印放到校对前 |
| Nova | 5 | 9 | 表达式及错误修正。4B 第 20 题零分母分支用显式比较，功能近似但 AST 不同，未追改分数 |
| Atlas | 7 | 10 | 提取资料中的原值、单位、编号，排除干扰资料。尚未覆盖任意长文献 |
| Luna | 1 | 5 | 日期、开始与结束全匹配才通过。两组独立工具复算均为 10/10，禁止写入的任务只作预览 |
| Nexus | 5 | 8 | 数值与单位。4B 第 49 题算式得到 80，结果字段却给 50。另有 5 项支持统计工具，均复算正确 |
| Vision | 9 | 9 | 三个不同页标题、必需原词、实践活动。第 60 题漏了指定词。真实生成 PPTX 另测 |
| Echo | 4 | 7 | 错误值、正确值及方向。第 66 题把草稿和原值颠倒 |
| 协作 | 6 | 9 | Orion 分工、Nexus 计算、Echo 复核、Orion 汇总。4B 第 79 题平均访客 40 人，过程及结论一致。第 74 题虽然最终给 67 个，分工没说清，扣分 |
| 合计 | 45/80 | 66/80 | 56.25% 与 82.50%。脚本业务退出码 2，PowerShell 外层记录 1 |

原始问题、参考值、评分、模型 JSON、分步输出、排队时间与实测指标保存在工作区 docs/evidence/live/small03.jsonl 和 big03.jsonl。相邻的 -samples.jsonl 保存硬件采样，small03-big03-summary.json 保存每人失败编号与中位数。01 轮 26/80 和 38/80，提示约束不同。02 轮 44/80 和 65/80。工具和模型的得分分别计算。

### RTX 3050 Laptop 实测

Windows 11 Pro，i5-12500H，16 逻辑核，RAM 16004 MiB，独显 4096 MiB。官方 [Windows 独立版 Ollama 0.40.26](https://github.com/ollama/ollama/releases/tag/v0.40.26) 及 [Qwen 3.5 2B](https://ollama.com/library/qwen3.5:2b-q4_K_M) 和 [4B](https://ollama.com/library/qwen3.5:4b-q4_K_M) 的 Q4_K_M 权重在项目 .orbit-ai。下载包与模型层均校验过，模型层共 5269943871 字节。启动器只改子进程环境，禁用云端，仅允许固定名称及清单摘要。无权重时不会自动下载。

| 03 轮 | 首次请求首片段 | 暖机首片段中位 | 暖机 tokens/s 中位 | 模型显存 | 整卡采样峰值 | GPU 峰值 | 最低可用 RAM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2B | 4964 ms | 129 ms | 93.27 | 1507 MiB | 2376 MiB | 81% | 4428 MiB |
| 4B | 4961 ms | 214 ms | 41.22 | 2598 MiB | 2828 MiB | 76% | 958 MiB |

首片段从后端发出推理请求计到首个非空流片段，可能只是 JSON 符号。界面等完整响应通过结构检查才显示。暖机为加载耗时小于 1 秒，各 109 次。显存来自独立 Ollama 的驻留数据，整卡峰值来自 nvidia-smi，2B 采样 60 次、4B 95 次。系统可用内存包括其他应用影响，未单独测每个进程的内存。两者最多驻留一个模型。4B 由 28 层调至 32 层后，暖机速度从 24.88 增至 41.22 tokens/s。32 层仅在实测 4 GiB 显卡且可用与本进程可释放显存之和超过 3600 MiB 时请求，否则由运行时调度。共享 4096 上下文、批量 128、90 秒驻留。自动调度在可用 RAM 低于 3600 MiB 时优先 2B，已在用的 4B 低于 1200 MiB 才降级。手选不自动切换模型。

### 界面和交付实测

- PASS。63 个 unittest、Node 引擎、五个自有脚本语法、pip check、office.py --help 退出 0。含故障注入、结构模拟与真实工具测试。模型响应模拟仅用于离线测试。
- PASS。tests/browser.py full 退出 0。rc2/1798702921040 中有七人正常与缺资料用例、课表沙箱切换、ICS、原文件及四分钟讲稿。三次下载回读分别得到季度 4020 / 41.02% / 629 词，4020 / 41.02% / 504 词，3920 / 40% / 504 词。仅改时长时表格、幻灯片未变。layout 退出 0，rc2/1798703011920 保存四个指定窗口截图和特写，逐一点击每人并检查控件命中，草稿刷新恢复。
- PASS。tests/auto_models.py 连续提交三项任务，验证 2B → 4B → 复用 4B。第一轮 rc2/1798702812868 估算回收不足，切换后约 13 tokens/s。改为先卸载本项目驻留权重，再测显存。复测 rc2/1798702932096 三次排队 3、6573、14467 ms。释放 2B 用时 2262 ms，4B 两次生成速度 41.39、42.43 tokens/s。工具复算给出 RM410.00 和均值 20.00，Nova 给出 max(nums)。第三步模型草稿误答 20.67，此项仅判路由、队列及工具结果。该测试实际关闭自己的独立进程后，模型步骤报错，工具仍算对结余。重连后重试原任务成功。设置页可手动重启服务，未通过 UI 注入断线。

- PASS。tests/launcher.py 实际调用 Start-Office.cmd，拉起两项服务，校验 HTTP 和空队列。默认端口 11435，模拟占用后使用 65259，均读回两份本地模型。见 rc2/1798702502294。以命令行启动同一脚本，未实测资源管理器鼠标双击及默认浏览器自动弹窗。
- PASS。Chrome 的 ai 模式从设置页选模型，Nexus 复算 872 − 254 = 618。2B 加载阶段 23.8 FPS，Vision 已开始返回内容后切换相机 3145 ms，WebGL 23.8 FPS，真实生成 289 个 token，86.38 tokens/s，首片段 201 ms，排队 2 ms。采样 GPU 最高 76%，空闲显存 1726 MiB，系统可用 RAM 最低 6733 MiB。证据 rc2/1798702186244/live 下 settings.png、task.png、camera.json、warm.json。回读雨水收集 3 页 slides.pptx，含备注。Nova 的 python.zip 中 square_area 使用 side * side，含断言。源码只做结构与静态审阅，未在宿主机执行。再次实测见 rc2/1798702977376/live，生成期间仍为 23.8 FPS。
- PARTIAL。首次 Chrome liveflow 在 rc2/1798702218911 留下真实 4B 协作文件和输出。Excel、5 页演示、629 词讲稿及复核记录已回读。早期模型意见出现职责、年份和审核矛盾，错误记录保存在 rc2 下不同时间目录，已增加人员表、本地日期信息和未核实标注。真实执行记录与可下载文件是分开检查的。模型意见不代替工具复核。

- PASS。首次 tests/release.py --check 将 69 个白名单文件打包，在新的中文带空格路径解压，使用本地 wheel 缓存新建 .venv、启动器诊断、临时 HTTP 与队列、离线回归和 Node 均退出 0。按项目要求，新解压的发行包不内置权重或 Ollama，纯工具启动诊断如实显示模型未安装。独立环境启动由原项目的 launcher 实测覆盖。
- PARTIAL。rc2/1798702852314 中 Orion 单人任务已正确分配 Nexus 和 Vision，Luna 模型与工具均给出 2027-01-01 09:00–09:30。检查 Echo 原文后追加草稿标识、原文行号及逐条输出字段。rc2/1798703019363 中模型找到原文 L3、L4、L5 的问题，却错误建议 RM3890。已把修正金额加入自动验收，增加独立的原始数据复算步骤，前置结果明确标注为工具。直接模型测试分数保持不变。

- PASS。最终 tests/browser.py liveflow 返回 0，证据 rc2/1798703155753。先由 Echo 的工具直接从 budget.csv 复算并记录，再由 4B 对照原文与草稿，最后用规则核对。模型指出 L3 应由 RM4200 改为 RM4020、L4 改为月度口径、L5 删除无证据的手机购买原因。仍为「部分完成」以便用户改稿。Atlas 定位 brief.md，Luna 正确预览跨年时段，Orion 为 Excel/PPT 指定 Nexus、Vision。全队带资料流程在同次实测中下载六份文件并回读。模型意见中的额外分工、页内来源等判断仍需人工检查，不能推断全部语义已通过。
- NOT RUN。手机真机、长时间满载、系统睡眠或断电、无 Python 的电脑自动回退、从全新解压路径再次下载整套模型。历史截图、日志和模型回答留在本机工作区，不放入发行 ZIP。

## 历史记录 · rc1 的分层结论

下表及其后预算、单人记录保留首版测试结果。11434 的历史阻塞已由本版独立环境消除，不需要启动或连接旧服务。

| 项目 | 状态 | 输入与实测 |
| --- | --- | --- |
| 基线 | PASS | py -3 受限退出 101。python 3.15 原版 6 项、帮助、引擎和语法均 0。demo.png 记录点名 Nexus 后只返回预设数据检查表 |
| 离线自动化 | PASS | unittest 34 项退出 0。含模拟 Ollama 过滤与结构校验、长输入、模型掉线、撤权、损坏、注入写失败、两个项目、单目录互斥、取消迟到结果、重启及两轮返工上限。混合模型步骤仅做模拟测试 |
| 真实工具与下载 | PASS | Chrome full 退出 0。选择 budget.csv、brief.md，任务见快速启动。重新读取 XLSX、PPTX、DOCX、复核、计划和证据 MD。截图 team.png。另测 ZIP 和 ICS |
| 本机模型 | BLOCKED | 已授权检查 127.0.0.1:11434，检测命令退出 1。连接拒绝或超时，未取得权重列表。七人直接生成、跨人质量、模型耗时、模型生成时显存与相机测量均 NOT RUN |
| 界面 | PASS | Chrome layout 退出 0。1366×768、1920×1080、393×852、375×667，各点七个标签，检查输入、分派、加号命中和刷新恢复。见 view-宽度.png、focus-宽度.png。legacy 退出 0，检查旧记录去重、导出、回退、偏好隔离和 file 演示 |
| 中断 | PASS | reconnect 退出 0，双标签看到同一任务，关闭一页在另一页继续，网络离线后重新连接成功。执行结果不明时服务重启进入暂停，单元测试覆盖 |
| 设备 | PARTIAL | profile 退出 0。真实文件生成与切镜，WebGL 为 Intel UHD D3D11，约 24 FPS，JS 堆 10.7 MiB，排队 1 ms，任务 1417 ms。Canvas 约 14.3 FPS，JS 堆 27.3 MiB，排队 4 ms，任务 287 ms。不同冷暖启动，不作横向速度结论。RTX 3050 Laptop 4096 MiB，采样使用 0 MiB。见 performance.json、WebGL.png、Canvas.png。没有推断模型 GPU 加速或进程总内存 |
| Windows 安装与解压 | PASS | tests/release.py --check 退出 0。含空格中文路径安装、诊断、本地 HTTP 和解压后的离线回归通过。未验证鼠标双击弹窗。详见 PROGRESS.md。 |
| 发布 | PARTIAL | 限候选版。真机手机、无 Python 整机、长时间运行、实际断电未测 |

## 预算交付逐项比对

| 指标 | 预期 | 实际 |
| --- | --- | --- |
| 月结余 RM | 1420 / 1390 / 1210 | 1420.00 / 1390.00 / 1210.00 |
| 月储蓄率 | 44.38% / 39.71% / 39.03% | 一致，十进制 HALF_UP 显示 |
| 季度 | 收入 9800、支出 5780、余额 4020 | 一致。缓存比率 0.41020408163265304，按总收入，显示 41.02% |
| 演示 | 5 页，16:9，英文 | 5 页。PowerPoint 只读打开 UI 下载的 briefing.pptx，渲染 slide-1.png 至 slide-5.png，修正柱图截断轴后重看。备注和图表结构回读 |
| 讲稿 | 625 词 ±10%，再改 500 词 ±10% | 629、504 词。4 分钟版本表格和 PPT 字节相同，旧稿保留，复核重新绑定 |
| 改一月支出 | 1880，依赖更新 | 一月 1320.00 / 41.25%，季度 3920.00 / 40%。未创建日历事件 |

## 单人实测

七人均在真实 UI 点名分派，并逐个提交缺资料请求，均返回失败和可见原因。成功任务截图为角色英文名.png。全队用例另见 team.png。当时每个角色的真实模型均 BLOCKED。

| 角色 | 真实工具输入和结果 | 人工复核重点 |
| --- | --- | --- |
| Orion | 规划 Excel 与 PPT，给出含 Vision 的分工。两份同名资料进入等待 | 复杂约束和歧义 |
| Nova | weekly.csv 生成源码 ZIP。下载后在独立 Chrome 离线上下文禁网测试切换 1、2、3、4、1 周，条数 2、1、1、0、2 | 通用需求超出课表范围 |
| Atlas | brief.md 命中 [1] L 行号。联网词条 Budget 请求首次沙箱 WinError 10013，明确允许后真实 Wikipedia 导言 1313 字符，退出 0。离线中断另做模拟，未补引用 | 来源语义和完整性 |
| Luna | 固定时钟 2026-12-31 20:00，明早九点半小时。确认前无待办，确认重放仅一条。读回 2027-01-01 09:00–09:30、Asia/Kuala_Lumpur。另测修改、取消及冲突 | 日期与时区，无外部提醒 |
| Nexus | UI 原输入及变体分别得 1420.00 / 44.38% 和 1320.00 / 41.25%，刷新后仍可读。随机数、负支出、千位、缺列、零收入、币种不一致另测 | 原数据口径 |
| Vision | 5 页预算幻灯，PowerPoint 渲染。长标题混排只做结构与备注测试 | 非样例版式 |
| Echo | review-draft.md 标草稿，对照两份资料，L3 季度额、L4 年度单位、L5 无依据因果均被指出，状态部分完成。另测无来源引文 | 文义与未覆盖引文 |

## PowerShell 复测

在项目根执行。除获得独立服务授权的模型命令及公开检索外，测试不请求外部内容。浏览器用系统已安装的 Chrome，设置 ORBIT_BROWSER 为 msedge 可尝试 Edge。首次安装依赖需要网络或本地缓存。

~~~powershell
.\Install-Office.cmd
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements-dev.txt
& $python -X utf8 -B -m unittest discover -s tests -v
node tests/engine.cjs
foreach ($name in "engine","office","app","workspace","ai") { node --check "web/$name.js" }
.\Start-Office.cmd --diagnose
.\Start-Office.cmd --smoke-test --no-browser --port 0
foreach ($mode in "baseline","nexus","full","layout","legacy","reconnect","profile") { & $python -X utf8 -B tests/browser.py $mode }
& $python -X utf8 -B tests/release.py --check
~~~

请先退出当前项目的办公室进程。下列命令在各自的进程中启动项目专用 Ollama。新机器需先运行 Install-AI.cmd，原项目已装好。80 题命令会复用同名进度，新一轮比较请使用新的批次名。以下命令只使用虚构题目和所选验收输入。

~~~powershell
& $python -X utf8 -B tests/launcher.py
& $python -X utf8 -B tests/auto_models.py
& $python -X utf8 -B tests/browser.py ai
& $python -X utf8 -B tests/browser.py liveflow
& $python -X utf8 -B tests/live_suite.py 2b trial2
& $python -X utf8 -B tests/live_suite.py 4b trial4
& $python -X utf8 -B tests/report_live.py trial2 trial4
& $python -X utf8 -B tests/models.py --model "qwen3.5:4b-q4_K_M"
~~~

新题在 tests/ai_cases.py。角色执行代码不导入答案或测试文件。live_suite 每轮每模型 70 个个人任务、10 个四步骤协作任务，共 110 次模型生成。原始模型 JSON 和实测指标见 docs/evidence/live/批次名.jsonl。每题均要求实际返回指定模型的 token 数与任务完成状态。评分只读取模型输出主字段，对照原始步骤名顺序、Python 表达式 AST、来源原值与引用号、两端时刻、数值、三页标题关键词、纠正方向，或四个角色步骤的分工、算式、复核结论和最终数字。工具可另行计算日期与统计，单列 tool_passed，不提高模型分数。等价但 AST 不同的写法可能被判错，自动检查也不能排除文字中其他谬误。每组未全过，live_suite 返回 2。report_live 退出 0 仅表示汇总有效。tests/models.py 保留为早期人工抽查入口，不计算通过率。

验收模型时检查 Orion 的依赖、Nova 的防零测试、Atlas 的引用与未知信息、Luna 的日期时区、Nexus 的 375 与 75%、Vision 的三页受众和 Echo 对差额的纠正。最后核对跨角色交接与各步骤耗时。完成全部关键验证后再重新判断正式版资格。
