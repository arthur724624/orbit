# ORBIT RC2 → RC3 → RC4 · 2026-12-31（吉隆坡时间）
## 21:42 基线
main 4c7bbf7b959fbfb2f2ae31e10d2f0ad1a9a5b81c，唯一未跟踪项为新主指令。已读 15 章和项目文档，保留 RC2 证据与压缩包。Python 3.15.2，Node 26.13.1，Windows 11，i5-12500H，RAM 16004 MiB 可用 5138 MiB，RTX 3050 Laptop 4096 MiB 可用 3962 MiB。项目启动器仅测试隔离模式，禁止重放生产确认或访问真实数据。本轮证据 docs/evidence/rc4。下一步运行 tests/rc_probe.py 复现三层 N01、N02 和全队 F01、F03、金额复核。
## 21:46 RC3 首轮
基线所有退出码见 evidence/rc4/*.log，原 63 项、pip、Node 引擎与语法、帮助、诊断、smoke 均 0。Chrome 159.0.8154.59、独立 Ollama 0.40.26 在 11435 检出获准的两个摘要，未下载。probeBefore.log 和 probe1798724653563017800 保存三层错误均为 15.75 和 566.50。test_rc_numbers 初跑 11 FAIL 10 ERROR，新增 quantities.py，改 workers、roles、flow、runtime，20 项、随机种子 382091 和缺失值测试已过。test_rc_flow 注入测试初次 18 FAIL，见 contractsBefore.log。下一步实现按步骤的交付契约并复跑 tests/rc_probe.py --ai，原始基线进程仍在执行，不要同时运行。

## RC3 计算与交付修复，进入故障回归
- 修改 quantities.py、contracts.py、workers.py、roles.py、artifacts.py、assist.py、flow.py、runtime.py。引入数字归属、交付物约束和独立审核节点，补充 tests/test_rc_numbers.py、test_rc_flow.py、rc_probe.py。
- docs/evidence/rc4 下 probeBefore 与 probeAfter 保存修复前后实测。原错误 15.75 / 566.50，修复后 Chrome 与队列得 20.00 / 80.00。rc3offline 72 项通过。探针退出码仅表示执行完毕。
- guardBefore 仍暴露版本隔离、时间改口、指定列选择等问题，继续跑 test_rc_guard，之后执行真实双模型和交付验收。当前未发布。

## RC3 故障回归与 RC4 基准
- guard1 仍有指定列和中文检索两项失败，修复后 guard2 全部 83 项通过。表格行号包含表头，限制一个字段，缺失/公式/币种拒绝计算。修订日程保留原时长，过期确认无效。离线可重算的纯工具步骤保留结果，标部分完成。
- 复测 probeAfter 的 F01 生成成功，F03 返回结构无效，待复测。structured.py 只允许把模型给出的比较式包成断言。workers.py 保留错误诊断。仍不执行生成代码。
- 开始历史批次 rc4-small-01 / rc4-big-01，tests/protocol.py 使用 HEAD 与全部后端、提示、脚本和评分源码内容摘要。tests/live_suite.py 使用历史协作协议，模型四次真实作答；线上任务不为评分额外增加步骤。尚未达到正式版门槛。

## RC4 历史首轮与界面
- docs/evidence/rc4/rc4small.log、rc4big.log 各 exit 2。旧 80 题 2B 45/80、4B 66/80，各有 110 次生成，不能发布。rc4report exit 0 仅汇总。原始日志、硬件采样及指纹在 docs/evidence/live/rc4-*-01*。增加结构化标题、日期参照提示，停止从未核实的 evidence 字段补引用号。
- tests/holdout.json 是内部留出题。运行前独立核算 10 组金额及比率，修正首组参考百分比后冻结。strict.py、test_scoring.py 反例通过，heldout.py 首批 blind01 运行中。两固定模型独立作答，auto 单列生产路径。
- web/workspace.js 和 app.js 加入任务约束、缺件、计时、复算依据及补充入口。u1nexus/full/legacy/reconnect/profile/layout 真实 Chrome 全部通过，含桌面模拟四个尺寸，非手机真机。后台同步运行模型时取得的 profile 不能视作空闲。
- offline4 有一项单行工作簿回归。确认 XlsxWriter 将单行图表保存为单一地址；将在冻结批次结束后修正。tests/rc_ui.py 已添加 N、F、UTAR 多轮下载验收，接下来执行。

## 22:09 首轮内部留出与故障修复
- tests/heldout.py 的 blind01-2b / 4b / auto 均满 80 项，分别 29、39、62 通过，三个退出码均为 2。联合任务要求币种、两位小数和复算，模型独立执行常丢失精度。生产工具辅助的 10 题金额协作均通过。批次在修复前加载同一组代码，各自 manifest 固定，不可与后续调试结果合并。题集从此转为回归。
- tests/test_rc_safety.py 首轮 6 FAIL、1 ERROR。单地址图表、仅分工、调度失败降级、补数、冲突和百分点已经修复，safety2 全通过，offline5 共 95 通过。继续检查新发现的上下时段歧义与 Orion 依赖前缀。tests/rc_ui.py 的 N20 后续 Canvas 请求曾拼错 query，u2numbers 已重测通过。
- 3、5、8、12 共 28 页已通过本机 PowerPoint 导出和文字边界检查，13 页明确拒绝。见 slides1798725849804507200/overview.jpg。u2layout 四个尺寸全部通过，清理临时目录时发生 WinError 32，浏览器子进程工作目录与临时数据目录分离后待复测。live1 真实多轮 Chrome、启动器与掉线恢复进行中。

## 22:16 真实用户操作和候选包
- live1utar 前四轮下载与换项目撤权通过，第五轮输入框在隐藏时量高为零。已修正 autosize 与项目切换，增加项目草稿回归。live1rcfiles 的 F01–10 交付与修订、四种模型复算路径通过脚本；人工阅读发现 F05 标题为占位符，还发现函数断言重复、复核时 100% 乘数误报。已加独立反例并修正。live1ai / live1liveflow 均通过，见 1798726367495/live 和 1798726405924。
- auto1 三项顺序 2B、4B、4B，取消生成后的任务完成，断开项目服务时单独保留工具结余，重新连接和重试通过。launch1 用两次真实 Start-Office.cmd 自动启动，模型端口 11435 / 52000。live1profile 实际 WebGL 由 Intel UHD 渲染。offline7 99 项通过。candidate1 干净目录安装通过；这仅是预检包，还需更新文件并重新打包。check1 Windows CRLF 告警，清理多余末尾空行后对 CRLF 文件使用 cr-at-eol 检查。
- 22:16 启动 live2 系列，同一批顺序为 utar、rcfiles、numbers、layout、full、nexus、reconnect、legacy、profile、ai、liveflow。先确认各日志 exit，再安排未测项。不要重复启动。

## 22:41 断点恢复
- 重新读取 RC-PROGRESS、PROGRESS、ACCEPTANCE，核验 main 和工作树。HEAD 仍为 4c7bbf7。没有运行中的本项目测试进程。中断后找到了 endunittest 101 项、Node、pip、diff 核对均通过，live2 系列除 liveflow 外均有 exit=0。live3utar 五轮通过。nativeFiles、nativeReflow 通过，长标题重新排版见 reflow1798726877987228100。保留预检 ZIP，仍要打包最新源码。
- live2liveflow.log 没有退出码，仅到 Luna，保留原件。新运行 tests/recheck.py retry-01 仅处理自动首轮未通过的 18 题，随后定向补 Echo、Orion 的界面测试。当前 RC4。

## 22:45 修复未过项
- retry1.log 对自动 18 个错项先复测，7 项恢复，另 11 项错误。live3tail.log / 1798728143307 为上次 liveflow 中断后 Echo、Orion 的单独补测，两个岗位的真实模型、证据和输出均通过。未重复提交已完成的浏览器任务。
- tests/test_grounding.py 中未改代码前 5 类测试全失败。新增 grounding.py，修改 workers.py、inference.py，加入时间基准分离、字符串原文忠实度、表达式静态检查、可疑引文隔离、审核方向与单位检查。groundAfter 修复 4 类，groundDirective 单独补完引用隔离。tests/followup.py 仅取各独立首批错题，执行原评分。f01-auto-auto 在余下 11 项恢复 9 项；15 是合法条件等价式，18 只返回冒号被拦截，保留失败。固定 2B 和 4B 针对历史与留出失败样本串行运行，等待 fixHist2、fixHist4、fixRaw2、fixRaw4 日志。

## 22:50 数值与证据
- f01 历史错题补测 2B 11/35、4B 8/14 通过，两个套件均为 2。2B 原始留出错题 8/51 通过。评估中发现历史 48 工具列没有接受 /年 后缀。新增 tests/audit_failures.py 与 tests/test_audit_failures.py，以独立的月份、币种与乘除核验补充，原 verdict 不变。等价性仅判断数值分母条件、真分支运算及 None 返回，不运行表达式。
- numericReview1 的 2 个失败和 1 个报错已修复，numericReview2 仅复测 3 个失败项，全部通过。年单利强制要求明确本金、年利率和唯一年数。新增 equation 与 answer 两字段比对，并修正原文部分编号误匹配。tests/second_pass.py 为新实现只跑 f01 中涉及变更的失败项，不重新采样其他已通过题。待核验 audited、second1、groundedUI 日志和最新 .zip。

## 22:55 定向验收完成，核对新制品
- audited 退出 0，f01 留出 4B 在原 41 项失败中恢复 20 项。second1 退出 2。f02 仅选涉及变更的失败项，历史 2B 4/18、4B 3/5，原始留出 2B 3/21、4B 4/12，自动 1/2。tests/audit_failures.py f02 f01 核验 58 条源记录、前批摘要、任务输入、模型及 token，auditF02 退出 0。第 15 题等价式保留原判，其余失败不合并到首轮。已达本轮同类优化次数限制。
- groundedUI 退出 0，1798728726230 六个新增浏览器任务通过。grounding.py 兼容旧任务缺少 clock，missingClock 通过。已更新 ACCEPTANCE、PROGRESS、KNOWN-ISSUES、QUICKSTART，保留严格失败与补充判定。没有下载、替换模型或使用生产数据。
- 下一步 tests/release.py --check 写入 candidate2.log，同时检查 gitEnd、statusEnd。若中断先确认进程和当前最新制品，再判断是否继续核对。保持 RC4，不得标正式版。

## 22:56 本轮停止点 · RC4
- PASS，tests/release.py --check。docs/evidence/rc4/candidate2.log、gitEnd.log、statusEnd.log 均 exit=0。新包 dist/Orbit-Office-v1.0-rc4-20261231-225508-766948.zip，415610 字节，95 个白名单文件。SHA-256 bc2e7b35fd7a9465a9f47e25d44a8422a3c61a4dbc6628a2d314144e9529ca97，PowerShell 单独复核相同。脚本逐个核对源文件字节、名称与 CRC。额外检查 tests 下文件无遗漏，文档本地链接存在，压缩包无本项目绝对目录字符串。无权重、虚拟环境、资料库和测试证据。工作区 ACCEPTANCE 和本记录补写打包结果，包内为打包时的文档。
- 空目录用匹配 wheel 安装，Python 3.15.2，诊断正确报告私有 AI 未安装、云端关闭。启动器 HTTP、独立临时队列、114 项离线测试和 Node 检查通过。项目内已装模型的启动、端口冲突、UI、生成另见 launch1、live2ai、groundedUI。未物理双击、未重新下载、未在新目录安装权重、未执行生成的 Python、未实测 Excel 桌面重算或手机真机。旧包与历史记录保留。main 工作树未提交，未推送。
- FAIL，严格模型内容仍未达标。失败细节与证据索引见 ACCEPTANCE 顶部。后续先核对 HEAD、工作树与批次，一条只读命令为 .\.venv\Scripts\python.exe -B -X utf8 tests/audit_failures.py f02 f01 。新一轮须有新的方法和证据，不重复抽样。若处理 Luna 的时间字段与持续时间约束，可用未占用批次运行 .\.venv\Scripts\python.exe -B -X utf8 tests/followup.py 4b legacy f02-legacy-4b next01 ，仅复测第 33、39 项。其他成员仍须区分原始题和工具产品路径，未验证前不允许升级正式版。

## 2026-12-31 23:26 RC4 → RC5 起点
- 已完整读取本轮指令。main 1288859，启动前无已跟踪改动，两份指令和 orbit_rc_checks 未跟踪。未发现项目并行测试。docs/evidence/rc5/20261231-2324 下保存 commands.txt 和每条退出码。Python 3.15.2 原 114 测试、Node 26.13.1 引擎、只读 f02 审计均 0。普通沙箱诊断无法访问私有可执行文件，独立诊断 private.log 验证 0.40.26、两模型、11435、RTX 3050 4096 MiB 和内存 16004 MiB，云端关闭。未下载。
- before.json 中 32 次真实工具调用 16 通过、16 失败、0 异常。A02/03/08、B02/04/05/06/07 双路径均失败。web/workspace.js → Queue.submit → flow.schedule → contracts.job_plan → workers.execute → roles.run 只选了两笔金额，TOKEN 优先匹配千位数，contracts.independent 再用同一 parse，assess 依赖步骤名。下一步运行 .\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -p test_rc5.py -v ，再修复和复测。

## 2027-01-01 16:58 恢复 RC5
- 重新读取四份指定文档，核实 1288859、工作树与进程。上次已创建 tests/test_rc5.py，red.log 有 31 个失败和 1 个错误（8 个测试方法，含子测试），源码尚未改动。未重跑旧基线。新日志目录 docs/evidence/rc5/20270101-1657。下一步修正数量及预算分项后运行 tests/test_rc5.py 与原始探针。

## 17:03 RC5 通过，进入 RC6
- amounts.py、quantities.py、flow.py、runtime.py 保留原始请求与分版本澄清、位置、明细关系和十进制计算，web/workspace.js 支持选项与自由补充。verification.py 独立枚举原文金额、样本、符号和字段，contracts.py 根据版本、输入、文件摘要和实际完成步骤判定。parse1 保留未应用成功的首次修改，parse2 和 oldNums2 成功。new5 包含自洽漏项、输入和输出篡改、重启及双项目隔离。check5.json 的 32 次全过，comparison.md 逐条比对旧输入及答案，full5 122/122、engine5、syntax5 通过。choice5 界面 6 组续答与 1 组取消通过，截图在 docs/evidence/rc6/1798794126940。
- 下面增加 tests/test_rc6.py，先执行 .\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -p test_rc6.py -v 。保留 RC4 的原评分，不把补测当首答。

## 17:09 RC6 第一轮
- 日志 docs/evidence/rc6/20270101-1703。red6 9 失败、1 错误。测试错误为访问缺失的 error 键，修复诊断后 red6utar 证实仅改讲稿也重建 Excel。修改 contracts、runtime、flow、roles、artifacts、assist、sources、structured、grounding、verification、workers 和 web/workspace.js。增加计划审批、只读路由、资料指令隔离、分母检查、时间路由、保留原始表和修订前值核对，预算演示单页编辑不重写其他内容。green6 新 7 组、reg6 全 129 项、node6、probe6 全通过。
- officeOne 退出 0，证据 rc6/1798794377620。真实 4B 和工具完成 UTAR 1–6，账目、词数、下载文件 ID 和内容、仅 slide3.xml 变化、撤权与跨项目拒绝、双击确认单条 ICS 通过。Luna 的模型把结束日期多进了一天，实际预览与 ICS 按工具正确。luna 定向复测 0/2，原答时段错误，工具 2/2 正确。增加时间短语和时长原文两个结构字段、短任务输出预算、显存降级释放和尝试记录，target6 通过。
- tests/fresh.json 新 80 题，内部可见，固定时钟 2028-02-28 08:00、种子 73、480 秒，原评分不变。串行运行 lunaFields、fresh2、fresh4、freshAuto。新题输出在 docs/evidence/rc6/rc6-20270101-1709-*.jsonl。若中断核对命令日志、进程、指纹和题号，无运行中测试才按未完成模式执行 .\.venv\Scripts\python.exe -B -X utf8 tests/heldout.py 2b rc6-20270101-1709 --fresh。

## 17:12 分开评测与边界修复
- lunaFields 真实 4B 两题均正确，原始输出与提取字段在 docs/evidence/rc4/rc6-luna-fields-20270101-1709-legacy-4b.jsonl。fresh2 已完成，27/80，退出 2。fresh4 及 freshAuto 使用与 2B 相同的源码指纹和题集，不同时运行其他模型。
- 新增 boundaryRed 8 个失败。为了冻结正在运行的模型基准，先在 .check/rc6-boundary 创建仅含源码和合成资料的隔离副本。amounts.py、assist.py、calendar_tool.py、contracts.py、verification.py 的补丁解决指明费用不扣、冲突口径、同句多项、标签反转、明确结束钟点、函数签名和单利核验。edge1 离线 8 组通过。未合入正式工作树，合入前必须比对摘要并完整回归。测试根目录的 tests/test_rc6.py 已包含全部新题。

## 17:18 设备与边界检查
- nativeDecks、nativeView 退出 0。rc6/slides1798794923118501900 中 3/5/8/12 页原生 PowerPoint 全部导出并测量文字框，13 页拒绝。excel1 退出 0，独立只读 Excel 16.0 计算 1798794377620 的 v1、v3，公式、图表、值及文件摘要通过。mobileChoices 在 390×844 桌面模拟中验证两个选项均可见可点击，另存 1798794948102/choices-mobile.png。
- fresh2 的标题数量误读另写 headingRed。运行中发现 4B 团队题一度只剩 588 MiB 可用系统内存。pressureRed 发现自动模式阈值偏低、错误字段标签、禁止多余演示及审核失败下载风险。edge2、pressure1 在 .check/rc6-boundary 修复后通过，新增要合入的文件为 workers.py、flow.py、local_ai.py。最终需按 manifest 比对后同步 amounts、assist、calendar_tool、contracts、flow、local_ai、verification、workers 共八模块，无权重或数据迁移。
- 仍在运行 fresh4，请勿再次启动。下一步等 freshAuto 也完成后 .\.venv\Scripts\python.exe -B -X utf8 tests/fresh_report.py rc6-20270101-1709 。另使用 tests/followup.py 的 --fresh --roles 5 对标题数量问题只复测失败题。应用补丁后重测完整离线、UI、调度和干净安装。

## 17:21 补充故障检查和冻结副本
- proofRed 验证仅返回肯定文本而绕开核验的两种故障。修复后 proofGreen 通过。新增 runtime.py，合计九个隔离补丁。工作区 docs/evidence/rc6/20270101-1703/frozen 已按清单保留 23 个评测前源码和测试文件，仅在本机。真实首批 4B 仍在执行，禁止并行启动其他模型。
- 三组首批 manifest 到齐且指纹相同时，用 .\.venv\Scripts\python.exe -B -X utf8 .check/rc6_apply.py 合入已验证副本，它会拒绝覆盖不匹配的修改。然后按顺序完整回归和复测，未宣称正式发布。

## 17:30 合入修复，核对首答
- rc6-20270101-1709 三份 manifest 匹配，完整首答 2B 27/80、4B 46/80、自动 54/80，各自退出 2。tests/fresh_report.py 只读重判后生成唯一 summary，audit 退出 0，不代表模型达标。未生成文件或事件，自动第 50 题未生成模型回复。新题详情见 docs/evidence/rc6。
- graphRed、graphGreen 均失败，第二次限定依赖边的匹配范围后 graphGreen2 五个子用例通过。17:28 合入九个模块，mergedProbe 32/32、mergedNode 通过。merged 的 155 项中，合法中间式被误判一项。labelRed 复现，修复 contracts.py 标签后的加减等式后 labelGreen、labelAll（156 项）、labelProbe、labelNode 与按 CRLF 检查均通过。
- 包名、启动器及界面同步 v1.0-rc6。当前正在按 commands.txt 顺序执行浏览器和私有模型回归，勿并行调用。自动模式第 39 题将“上下午未确定”中的下午误作肯定，还需补回归与修复。待串行定向重测 Vision、Orion、Luna 等失败项，再核验包。

## 17:37 文件和模型复验
- postUTAR、policy6、postAI、postFlow、postAuto、postLauncher、postFiles 均退出 0。目录依次为 1798795805198、1798795881150、1798795897532、1798795936748、1798796007128、1798796037589、1798796052476。自动调度 2B → 4B → 4B，取消、断连、工具与私有服务重连通过。原始硬件极低值已按完整日志修订为 261 MiB 可用 RAM。仅统计整机。
- 修复日程不明确表达、Echo 对错误值或遗漏比率的复核、团队逐阶段分工和空纠错字段。periodRed、disputeRed、emptyRed 可复现，三组对应 Green 通过，handoff 158 项和 32 探针通过，新增的空值用例尚待最后完整回归。未修改原始评分。
- Git 有 54 个历史 CRLF 或混合换行文件，默认误报 808 处 CR。原有多余空行已清理。.gitattributes 仅声明五类 Windows 文件保留 Git 默认三项检查并识别 CRLF，未改变换行转换或全局设置。20 个正反对照通过，eol 检查退出 0。
- 接下来的 postGround 完成后，将按 2b、4b、auto 串行执行 tests/followup.py，标签 rc6-target01，筛选 0 2 3 5 -1。然后标签 rc6-echo01 只测 Echo 历史失分，最后 tests/browser.py perf6。每条命令均在本次 commands.txt。断开时先查日志末尾的 exit 与相关进程、manifest，再恢复未完成者。包还未生成。

## 17:48 确认中断点并继续
- 重读 ORBIT-RC4-to-V1.0-PROMPT.md、RC-PROGRESS、ACCEPTANCE 和 KNOWN-ISSUES，核对工作树与 ORBIT 进程。main 仍为 1288859。postGround、postLayout、postFull、postNumbers、postLegacy、postReconnect、postProfile 全部退出 0。真实 Chrome 截图核对 v4 的复核标记和 390×844。postLauncher 使用端口 11435，模拟占用时改用 65260。performance 在 1798796772605 记录 idle、camera、tools、cold、switch，全程 WebGL，退出 0。
- 已回收上一轮 3 组定向复测，rc6-target01 原始 2B 3/38、4B 15/27、自动 19/23，rc6-echo01 三组 0/1。auditT、auditEcho 重新验评分、token、来源和父级指纹均退出 0，不代表通过。7 个 2B 标题仍丢词或过长。检查 .check/rc6-headings/pre.json 的两项哈希后合入 structured.py 和 workers.py，用户给出的词只放在任务区。另修正 grounding.py 错引旧版本与将草稿标签作为原值、contracts.py 混淆原支出和总支出。citeRed 12 个子测试失败，citeGreen、freshEnforcement、enforceProbe、enforceNode 通过。
- 现在只针对受影响的未过项目，串行执行 rc6-target02 和 rc6-echo02，参数见 commands.txt。日程和排序没有重复尝试，未改原题或判分。下步核验各命令、复测受影响的 UI 并按 tests/release.py --check 制作候选版。

## 17:55 最后交付前
- 核对 rc6-target02，2B 6/10、4B 0/1、自动 2/4。rc6-echo02 三个 0/1。两次未改善，停止对 Echo 同类提示的重复试验。auditT2 和 auditEcho2 通过。改用原文工具处理明确、唯一的一对字面量和值对照。版本引用增加单位、同名指标和唯一版本验证。引用位置、来源、冲突与文字模式的无文件约束同时修复。代码在 grounding、contracts、artifacts、flow、runtime、web/workspace。inlineGreen3 12 项通过。
- extraBrowser 首轮 2/4，extraBrowser2 3/4。后一组的 adjusted 保留数值正确、模型异议的失败。产品路径单独对照 rc6-quote-auto 1/1（有模型及工具），不视为纯模型答对。rc6-compare-auto 两题仍失败。调整自动协议时将模型的 reported 和 computed 两组字段分开核对并保留 verdict，原始纯模型协议未增加工具。verdictRed、compareRed 反例保留，修复后 verdictGreen、compareGreen 通过。复测仅运行未过的浏览器保险费案例 reconcile6 及两项真实自动团队问题。然后完成 lastUnit、lastNode、lastProbe、lastPip、lastCheck 及 tests/release.py --check。如被中断先查当日日志和 dist 是否已有 RC6 包。

## 17:59 候选交付检查
- rc6-quote-auto 的模型仍将版本写成年份，产品工具明确按原始引用纠正，1/1。rc6-compare-auto 两题失败，rc6-fields 复测通过 1/2，余下的是负结余缺币种。rc6-syntax 该题 1/1。上述四份只读审计均通过。不得合并首答。UI 保险费的 checkBill 和 typedBill 均失败。采用从已核验输入继承币种的格式后，unitBill 的 1798797509126 中模型前序、模型复算和独立工具均为 RM2000.00 和 50.00%。金额和百分比不由格式提供。
- 最终运行 deliverUnit 171/171（0 跳过）、deliverNode、deliverJS、deliverProbe 32/32、deliverPip 均退出 0。命令记录中缺失的一行已补注，保留原始日志。当前候选 v1.0-rc6 不满足严格内容发布条件。准备检查最终 ZIP，仅含 102 个白名单文件。
- 当前恢复先核对本机 docs/evidence/rc6/20270101-1703/commands.txt 与是否已有唯一 zip。已完成的模型测试只读复核用 .\.venv\Scripts\python.exe -B -X utf8 -c "import sys;sys.path.insert(0,'tests');from fresh_report import report;report('rc6-20270101-1709')" 。未产生包才执行 .\.venv\Scripts\python.exe -B -X utf8 tests/release.py --check 。最终制品信息留在包外。

## 2027-01-01 18:01 · RC6 包外验收记录

- 唯一制品 dist/Orbit-Office-v1.0-rc6-20270101-175953-697594.zip，477392 字节。SHA-256 为 `c7752c809c06841b5ed57e3b7e639e6f1a9f1377a9ac51217076d10f20d85524`。102 个白名单文件通过内容逐字节比对与 CRC 校验，凭据在 docs/evidence/rc6/20270101-1703/archive-manifest.json。未打包用户库、模型、日志、Prompt、临时探针或 .venv。
- tests/release.py --check 退出 0，日志同目录 package.log。在含中文和空格的空目录，用本地 wheel 在独立环境安装，依赖、启动器诊断、启动、HTTP、隔离队列、Python 171/171（0 跳过）和 Node 均通过。干净安装不含模型，因此诊断为未连接，启动真实双模型的证据来自有私有权重的原工作区。
- 保留 v1.0-rc6。未满足严格内容和独立交接门槛，尤其是固定模型的日期、金额、版本引用与跨工位协作。下一次只读核查优先执行 `.\.venv\Scripts\python.exe -B -X utf8 -c "import sys;sys.path.insert(0,'tests');from fresh_report import report;report('rc6-20270101-1709')"`。先对照 4B 交接中仍失败的任务与模型原文，研究独立原始协议的字段核验，按已有轮次上限开展新评测。禁止覆盖旧批次或把定向成绩折回首答。
- 本条仅追加到工作区的 RC-PROGRESS.md、ACCEPTANCE.md，不回写 ZIP。
