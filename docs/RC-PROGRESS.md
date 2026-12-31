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
