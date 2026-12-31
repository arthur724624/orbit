# 将 Orbit 接入 JARVIS 的后续方案

当前版本完全独立。以下是接入建议，未启用任何 JARVIS 连接。保留这份原型作为独立回归样本，确认效果后再在单独的集成分支中进行接入。

## 第一阶段只显示进度

保留 JARVIS 的任务队列为唯一执行来源。为 JARVIS 的已有任务实现只读适配器，把任务 ID、当前步骤、角色和结果状态映射到 Orbit。初步可将团队统筹 Orion 映射到 JARVIS，将复核员 Echo 映射到 FRIDAY。其他工位只在有对应任务时点亮。界面中的工作动画由真实阶段驱动。

独立版的 web/engine.js 在每次写入任务状态后触发 orbit:tasks 事件，detail 是 Engine.snapshot() 创建的数组。这个接口适合在不传递提示词与结果正文的情况下测试展示层。

~~~js
window.addEventListener('orbit:tasks', ({detail}) => {
  const job = detail.find(item => item.status === 'running')
  const role = job?.steps[job.stage]?.role
  console.log(role || 'idle')
})
~~~

每个元素包含 id、status、mode、stage 与 steps。stage 从 0 开始，任务完成时等于 steps.length。步骤包含 role、action 与 done。状态有 queued、running、paused、done、failed、cancelled。该事件在同一页面内使用，没有跨窗口或跨网络监听。

## 第二阶段接管提交

在 web/app.js 的提交处理器与 Engine 之间提供一层适配器。将分派、暂停恢复、取消、查询成果交给宿主。在集成模式中停用独立版的 Engine.pump 和本地模型请求，避免两套队列重复执行。启动时先获取一次完整状态快照，之后按任务版本处理增量事件。保留原有 JARVIS 的项目范围、授权和确认流程。

## 验收建议

- 单次分派只生成一个真实任务，重连或刷新不重复执行。
- 切换项目后不显示上一个项目的任务、成果或人物状态。
- 取消后的迟到输出不会重新点亮工位，失败时可看到当前失败步骤。
- JARVIS 关闭时，独立版仍可单独启动，旧任务不会自动复制到另一套系统。
- 在目标电脑上同时测试本机生成和三维场景，记录模型延迟、画面帧率与显存使用情况。

本机模型协议可参考 [Ollama 模型清单](https://docs.ollama.com/api/tags)、[模型详情](https://docs.ollama.com/api/show) 和 [文本生成](https://docs.ollama.com/api/generate)。

## 候选版补充

当前真实任务以 runtime.py 的本地 SQLite 为准，浏览器轮询并发布 orbit:tasks。工具模式为 tool，增加 waiting、review、partial 状态。若未来获得单独的集成授权，宿主仅提供只读状态快照，Orion 对应 JARVIS，Echo 对应 FRIDAY。该模式应禁用独立调度与提交，不产生第二套宿主队列。本轮没有实现连接。
