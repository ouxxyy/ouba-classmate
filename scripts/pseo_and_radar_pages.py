#!/usr/bin/env python3
"""Programmatic SEO 高意图专题页、中英双语页与AI职场雷达公网页面生成模块。

被 scripts/build_docs.py 调用，全部页面均包含：
- 首屏高密度可引用块（.quotable-summary）
- 独特结构化表格/追问链/七要素分镜/真实雇主招聘数据（拒绝薄内容）
- JSON-LD 结构化数据（TechArticle / Dataset / FAQPage / BreadcrumbList）
- <details> 交互问答块 + 精准锚文本跨站 DoFollow 互链
- 完整诚实能力边界披露（通过 guardrails 护栏校验）
"""

from __future__ import annotations

import datetime as dt
from email.utils import format_datetime
import html
import json
import pathlib
from typing import Callable

# =====================================================================
# 一、15 个高频岗位 × 大厂经历深挖模拟面试库（/interview-prep/{slug}/）
# =====================================================================
INTERVIEW_ROLES = [
    {
        "slug": "ai-pm",
        "name": "AI 产品经理（Agent / RAG / 大模型应用）",
        "en_name": "AI Product Manager",
        "level": "P6–P8 / 3–8 年",
        "search_intent": "AI产品经理面试题、Agent落地追问、大模型产品评测与ROI回答思路",
        "practice_param": "ai-pm-cost",
        "core_metrics": ["任务端到端完成率", "幻觉率 / 拒答准确率", "单次调用 Token 成本与延迟 P95", "人工接管率（Escalation Rate）"],
        "drill_chains": [
            (
                "你主导的 AI Agent 项目上线后，准确率从多少提到多少？怎么证明不是靠堆 Prompt 碰运气？",
                "追问 1：黄金评测集有多少条？Badcase 归因后 Top 3 根因分别是模型、检索还是意图路由？",
                "追问 2：如果老板要求把 Token 成本再砍 50%，你会牺牲哪个指标、保住哪条护栏？",
                "踩坑回答：我们接入了大模型做了智能客服，效果提升明显，用户反馈挺好。",
                "高分重答：我搭建了 320 条覆盖长尾工单的离线评测集，将意图召回与工具调用拆解归因；通过小模型路由+缓存把单次成本从 ¥0.18 压到 ¥0.06，同时守住人工兜底率不超过 12% 的红线。",
            ),
            (
                "RAG 知识库在真实业务中经常答非所问，你做过哪些不是纯调参的产品侧改造？",
                "追问 1：文档切分策略、权限隔离和过时文档治理谁来拍板？",
                "追问 2：当检索召回率与回答响应速度冲突时，你的交互兜底方案是什么？",
                "踩坑回答：算法同学调了 Embedding 模型和 TopK 参数，后来好多了。",
                "高分重答：我把问题拆成“知识源头治理+查询改写+引用可核验”三段：先淘汰了 28% 过期 SOP 文档，要求每条回答附原文段落锚点，让业务方 3 秒可证伪，采纳率从 41% 升至 74%。",
            ),
            (
                "传统需求你也可以用规则引擎做，为什么这个场景非要用大模型？ROI 怎么算？",
                "追问 1：如果不接 LLM，方案 B 的研发周期和天花板在哪？",
                "追问 2：项目失败或幻觉引发客诉时，谁承担最终业务风险？",
                "踩坑回答：因为现在全行业都在做 AI 化，老板也想探索一下新方向。",
                "高分重答：规则引擎只能覆盖 35% 标准化句式，维护成本每月 1.5 人月；引入 LLM 后长尾意图处理率达 82%，按单工单人工成本 ¥8 折算，4 个月收回研发与 API 成本。",
            ),
        ],
    },
    {
        "slug": "llm-algorithm",
        "name": "大模型算法工程师（微调 / RAG / 推理优化）",
        "en_name": "LLM Algorithm Engineer",
        "level": "校招SP–资深 / 1–7 年",
        "search_intent": "大模型算法面试高频深挖、SFT与DPO取舍、评测与推理加速",
        "practice_param": "llm-algo",
        "core_metrics": ["Benchmark 提升幅度与显著性", "TTFT / TPOT 推理延迟", "显存占用与吞吐 QPS", "线上业务转化/留存归因"],
        "drill_chains": [
            (
                "你选择 SFT 还是 RAG 还是 DPO/GRPO 解决当前业务问题？为什么不直接用强闭源模型 Prompt？",
                "追问 1：训练数据怎么清洗去重？正负样本配比做过哪些消融实验？",
                "追问 2：微调后通用能力退化（灾难性遗忘）你是怎么监控和止损的？",
                "踩坑回答：我们用 1 万条业务数据做了 LoRA 微调，效果比基座好很多。",
                "高分重答：在 500 条业务测试集上先测了闭源模型成本超预算 3 倍，随后用 8,400 条清洗样本混入 20% 通用指令做 SFT+DPO，专有任务 F1 从 0.64 升至 0.85，MMLU 仅波动 -0.4%。",
            ),
            (
                "高并发场景下你是如何把大模型推理延迟打下来的？",
                "追问 1：量化（AWQ/FP8）对业务精度损了多少？怎么评估可接受边界？",
                "追问 2：KV Cache 显存打满导致长尾 P99 飙升怎么定位和解决？",
                "踩坑回答：上了 vLLM 框架和 INT4 量化，速度变快了不少。",
                "高分重答：在双卡 A100 上对比 FP16 与 FP8 量化，在核心抽取任务精度损失 <0.8% 前提下，通过 Prefix Caching + Continuous Batching 将 P95 TTFT 从 1.8s 降至 0.42s，吞吐提升 2.7 倍。",
            ),
            (
                "离线指标涨了 5 个点，但上线 AB 测试业务指标没涨甚至微跌，你复盘出什么原因？",
                "追问 1：评测集和真实线上分布的偏移（Distribution Shift）体现在哪？",
                "追问 2：这次踩坑如何沉淀成团队后续的上线门禁？",
                "踩坑回答：可能是线上用户问的问题太杂了，跟测试集不太一样。",
                "高分重答：抽样 200 条线上负反馈发现测试集缺少多轮口语化纠错场景，且输出字数过长拉低了移动端阅读完播；随后新增多轮噪音测试集并加输出长度惩罚项，二次 AB 转化提升 4.2%。",
            ),
        ],
    },
    {
        "slug": "ai-agent-engineer",
        "name": "AI Agent 应用开发工程师（MCP / Workflow / Eval）",
        "en_name": "AI Agent Engineer",
        "level": "中高级 / 2–7 年",
        "search_intent": "AI Agent工程师面试题、Multi-Agent架构、MCP工具调用稳定性与护栏设计",
        "practice_param": "ai-agent-dev",
        "core_metrics": ["工具调用参数合法率", "多步任务循环失控率", "端到端成功率与耗时", "安全权限拦截覆盖率"],
        "drill_chains": [
            (
                "多智能体（Multi-Agent）很容易陷入死循环或上下文爆炸，你在生产环境怎么控制稳定性？",
                "追问 1：为什么不用单 Agent + 结构化工作流？拆分 Agent 的清晰边界是什么？",
                "追问 2：当某个工具超时或返回脏数据时，你的重试、降级与状态恢复机制是什么？",
                "踩坑回答：我们用了 LangGraph 搭了 5 个 Agent 协作，效果挺智能的。",
                "高分重答：能用确定性工作流解决的绝不交给自由规划；我将流程拆为只读检索与写操作确认两阶段，硬设最大步数=8 与预算熔断，工具 Schema 强校验使参数报错率从 14% 降至 1.2%。",
            ),
            (
                "你的 Agent 怎么防止提示词注入（Prompt Injection）和越权执行写操作？",
                "追问 1：外部网页或邮件内容里藏了恶意指令时，系统怎么隔离？",
                "追问 2：哪些高风险动作必须强制走人工确认（Human-in-the-loop）？",
                "踩坑回答：我们在 System Prompt 里写了让模型不要听外部指令。",
                "高分重答：不依赖 Prompt 祈祷安全，而是在工具执行层做硬权限隔离：所有外部数据默认标记不可信，读工具免确认、删改/发消息/支付类工具必须显式回执与二次授权拦截。",
            ),
            (
                "你如何给非确定性的 Agent 系统做回归测试与上线发布？",
                "追问 1：如何把波动大的端到端测试拆分成可复现的单元测试和轨迹评测？",
                "追问 2：模型供应商悄悄升级权重导致线上行为漂移怎么第一时间发现？",
                "踩坑回答：上线前团队会手动多试几个常见 Case 看看行不行。",
                "高分重答：用录制回放 Mock 工具响应保证工具链 100% 确定性单测，外加每日定时跑 60 条核心轨迹 Eval 监测工具命中率与步骤数，偏移超 5% 自动告警阻断发布。",
            ),
        ],
    },
    {
        "slug": "backend-java",
        "name": "Java 后端开发工程师（高并发 / 分布式 / 稳定性）",
        "en_name": "Senior Java Backend Engineer",
        "level": "P6–P7 / 3–8 年",
        "search_intent": "Java后端大厂面试项目深挖、高并发架构取舍、线上故障排查与性能优化",
        "practice_param": "backend-dev",
        "core_metrics": ["核心接口 QPS 与 P99 延迟", "系统可用性 SLA（几个 9）", "慢 SQL / FullGC 下降比例", "资损零事故与 RTO/RPO"],
        "drill_chains": [
            (
                "简历上写你主导了高并发重构，QPS 提升了 3 倍：重构前真正的瓶颈在哪里？你是怎么定位出来的？",
                "追问 1：当时除了加缓存和异步化，有没有考虑过其他方案？为什么放弃了？",
                "追问 2：加了 Redis 缓存后，双写一致性、缓存击穿和大 Key 问题怎么兜底的？",
                "踩坑回答：以前接口很慢，我加了 Redis 缓存和 RocketMQ 异步处理，性能提升 3 倍。",
                "高分重答：压测结合火焰图定位到 72% 耗时卡在订单热点行锁与同步写日志；我先拆出非核心链路异步化，再对读多写少配置引入多级本地+Redis 缓存和互斥锁防击穿，峰值 4,200 QPS 下 P99 从 680ms 降至 85ms。",
            ),
            (
                "讲一次你主导处理的真实线上 P1/P2 故障，当时最慌的 10 分钟你做了什么决策？",
                "追问 1：为什么先止血回滚而不是继续查根因？监控告警为什么没提前拦截？",
                "追问 2：复盘后落地的哪条工程改造彻底杜绝了同类事故再发？",
                "踩坑回答：有次数据库 CPU 飙到 100%，排查发现有个 SQL 没走索引，加上就好了。",
                "高分重答：大促前一次发布引发慢查询雪崩，3 分钟内通过限流开关切降级保住主交易，7 分钟回滚止血；事后在 CI 接入 SQL 执行计划门禁与慢查询自动熔断，半年零复发。",
            ),
            (
                "你们业务的数据一致性要求多高？分布式事务为什么选最终一致而不是强一致？",
                "追问 1：消息丢了、重复消费或下游一直失败时，对账补偿怎么闭环？",
                "追问 2：幂等键怎么设计？跨天重试还能保证不重复扣款吗？",
                "踩坑回答：我们用了 MQ 事务消息加 Redis 锁保证幂等。",
                "高分重答：支付与积分拆为两级：支付核心用本地事务表+唯一业务流水号数据库唯一索引防重；下游用定时 T+5 分钟核对账本自动补单，把强一致锁定在最小核心域内。",
            ),
        ],
    },
    {
        "slug": "backend-go",
        "name": "Go 后端开发工程师（微服务 / 云原生 / 网关）",
        "en_name": "Go Backend Engineer",
        "level": "中高级 / 2–7 年",
        "search_intent": "Go后端面试项目深挖、高并发协程调度、pprof内存泄漏排查与微服务治理",
        "practice_param": "backend-go",
        "core_metrics": ["容器 CPU/内存利用率", "Goroutine 峰值与泄漏归零", "RPC 超时与熔断成功率", "网关 P99 转发耗时"],
        "drill_chains": [
            (
                "你在 Go 服务线上排查过最棘手的内存上涨或 Goroutine 泄漏是怎么定位的？",
                "追问 1：用 pprof 抓取堆和协程 Profile 时，怎么排除正常高并发波动的干扰？",
                "追问 2：修完以后怎么在压测和监控里设护栏防止别人再写出阻塞 Channel？",
                "踩坑回答：服务内存一直涨，看监控发现协程太多了，检查代码加了 context 超时。",
                "高分重答：通过对比相隔 30 分钟的 pprof goroutine diff 锁定下游 HTTP 无超时且未关闭 Body 导致 12 万协程悬挂；统一封装带 context 截止时间与连接池上限的客户端，上线后常驻内存从 3.4GB 降回 620MB。",
            ),
            (
                "高吞吐网关或推送服务里，你是怎么避免 GC STW 和频繁内存分配拖慢 P99 的？",
                "追问 1：`sync.Pool` 复用对象有没有踩过脏数据或内存膨胀的坑？",
                "追问 2：为了这点性能牺牲的代码可读性值不值得？基线数据是多少？",
                "踩坑回答：把结构体字段对齐了一下，还用了 sync.Pool 减少 GC。",
                "高分重答：先通过 alloc_space 火焰图定位 65% 分配来自 JSON 反序列化与临时字节切片；仅在吞吐 1.8 万 QPS 的热路径引入预分配 Buffer 与 Pool，GC 频次降 58%，P99 从 42ms 降至 14ms。",
            ),
            (
                "服务拆微服务之后，跨服务调用链路变长、尾延迟放大，你是怎么治理的？",
                "追问 1：超时传递（Deadline Propagation）和重试风暴怎么防止雪崩？",
                "追问 2：有哪些本来就不该拆的服务被你反向合并过？",
                "踩坑回答：我们上了链路追踪和熔断器，调大了超时时间。",
                "高分重答：绝不盲目调大超时，而是用全链路剩余 Deadline 传递 + 自适应限流，把重试预算限制在总流量 10% 以内，同时将强耦合的 2 个低频 RPC 合并减少 1 次网络往返。",
            ),
        ],
    },
    {
        "slug": "frontend-architect",
        "name": "高级前端开发工程师（性能优化 / 工程化 / 全栈）",
        "en_name": "Senior Frontend Engineer",
        "level": "中高级 / 3–8 年",
        "search_intent": "前端大厂面试深挖、首屏性能LCP优化、复杂状态架构与跨端工程化",
        "practice_param": "frontend-dev",
        "core_metrics": ["LCP / INP / CLS 核心指标", "JS Bundle 体积削减比例", "白屏率与前端异常率", "研发构建耗时与发布效率"],
        "drill_chains": [
            (
                "你说把首屏加载速度优化了 50%，基线口径怎么测的？实验室数据还是真实用户 RUM 数据？",
                "追问 1：拆分看，DNS/TLS、TTFB、资源下载、JS 执行和接口串行各占多少毫秒？",
                "追问 2：做完这些优化，对业务的核心转化率或跳出率带来了多少真实增量？",
                "踩坑回答：做了路由懒加载、图片转 WebP、开启 Gzip，Lighthouse 分数提到 90 多。",
                "高分重答：基于真实用户 P75 上报发现首屏 2.9s 卡在首屏串行 3 个鉴权接口和 1.4MB 同步图表包；改为 SSR 直出首屏骨架+关键数据并发预取+图表按需异步加载，真实 P75 LCP 从 2.9s 降至 1.25s，落地页跳出率降 11%。",
            ),
            (
                "复杂表单或实时协作画布里，你是怎么解决高频输入卡顿和状态不同步的？",
                "追问 1：为什么选当前状态库而不是 React Context / 局部状态？重渲染怎么量化的？",
                "追问 2：弱网断连重连后的数据冲突怎么处理？",
                "踩坑回答：加了 useMemo 和 React.memo，还做了防抖节流。",
                "高分重答：通过 Profiler 发现大表单顶层状态触发 400+ 字段同步重绘；改为字段级细粒度订阅 + 虚拟列表，将输入响应 INP 从 240ms 降到 28ms，同时用本地草稿快照保证断网不丢数据。",
            ),
            (
                "在前端引入 AI 提效或重构旧工程时，你遇到最大的推行阻力是什么？怎么量化成效？",
                "追问 1：为什么团队不愿意用你推的新脚手架或组件规范？",
                "追问 2：迁移过程中怎么保证老业务零回归、不阻塞日常需求排期？",
                "踩坑回答：我写了一套新组件库和文档，慢慢让组里新页面用起来。",
                "高分重答：采用渐进式双栈共存，只先切最痛的构建链路把本地热更从 18s 降到 1.4s，让团队立刻体感收益，再配合 ESLint 增量门禁在 2 个季度内零故障完成 80% 核心页面迁移。",
            ),
        ],
    },
    {
        "slug": "data-analyst",
        "name": "商业/策略数据分析师（归因 / AB 实验 / 增长洞察）",
        "en_name": "Data Analyst / Business Intelligence",
        "level": "1–7 年",
        "search_intent": "数据分析师面试深挖、AB实验不显著怎么解释、指标异动归因与业务落地",
        "practice_param": "data-analyst",
        "core_metrics": ["指标异动定位时效", "AB 实验统计功效与护栏指标", "专题洞察驱动的增量 GMV/留存", "数据口径一致率"],
        "drill_chains": [
            (
                "你做过最骄傲的一次深度分析，如果业务方根本不认你的结论，你是怎么推动落地的？",
                "追问 1：你的分析结论有没有排除季节性、流量结构变化等混杂因素（Confounders）？",
                "追问 2：策略上线后怎么回溯验证收益真的归功于你的建议，而不是大盘自然涨？",
                "踩坑回答：我发现某渠道留存低，出了份 PPT 报告给运营，他们调整后留存提升了。",
                "高分重答：先拆出老客与新客结构消除辛普森悖论，锁定次留跌 6pp 集中在首日无核心动作的 22% 流量；联合产品设计 10% 灰度 AB 实验验证新引导流程，实验组 7 日留存净增 +3.1pp（p<0.01）后全量推开。",
            ),
            (
                "AB 实验出现“核心指标微涨但不显著”或者“短期转化涨、长期留存跌”，你怎么给老板拍板建议？",
                "追问 1：样本量、实验周期和辛普森悖论都核查了吗？有没有存在网络效应/分流污染？",
                "追问 2：如何在收益指标和体验护栏指标之间定取舍阈值？",
                "踩坑回答：不显著的话就再多跑几天看看，或者看下细分人群有没有显著的。",
                "高分重答：绝不事后偷看 p 值或乱切人群凑显著；先核查 SRM 分流偏差与样本量功效（MDE），若短期补贴拉转化但护栏退货率/客诉率越红线，直接输出“不建议全量+改小范围精准人群复测”的书面结论。",
            ),
            (
                "大盘核心指标突然暴跌 15%，你的前 30 分钟排查路线图是什么？",
                "追问 1：怎么在 5 分钟内区分“埋点/ETL 故障”还是“真实业务下滑”？",
                "追问 2：如果发现是外部竞品补贴导致，你会给管理层出哪 3 项可量化追踪的数据支持？",
                "踩坑回答：先看是不是数据没跑出来，然后按地区、渠道、版本逐层拆解。",
                "高分重答：第 1 步校验上下游日志行数与核心漏斗各环节比例锁定是否数据异常；第 2 步按端/版本/渠道/新老客四维正交拆解计算贡献度，30 分钟内给出“80% 跌幅归因于某单一版本支付失败率飙升”的定位结论。",
            ),
        ],
    },
    {
        "slug": "b2b-pm",
        "name": "B 端产品经理（SaaS / 供应链 / 复杂工作流）",
        "en_name": "B2B / SaaS Product Manager",
        "level": "3–8 年",
        "search_intent": "B端产品经理大厂面试题、大客户定制与标品平衡、复杂权限与流程抽象",
        "practice_param": "b2b-pm",
        "core_metrics": ["客户续费率 NDR / 流失率", "交付实施周期缩减天数", "核心流程人效提升比例", "标品复用率 vs 定制人天占比"],
        "drill_chains": [
            (
                "KA 大客户出高价要一个奇葩定制功能，销售天天催，你怎么决策做不做？怎么抽象成标品？",
                "追问 1：如果硬拒了掉单怎么办？如果全做了代码变屎山拖垮交付怎么办？",
                "追问 2：你用什么数据证明你抽象出来的配置化能力真的被其他客户用起来了？",
                "踩坑回答：我和销售、客户沟通后，把他们的需求做成通用配置，满足了客户也沉淀了产品。",
                "高分重答：先穿透客户口头方案找到真实审批风控痛点，评估研发成本占合同毛利 45% 超红线；通过拆解为“通用工作流钩子 + 轻脚本扩展”，标品侧投入 8 人日复用给 14 家同类客户，该大客户也按期回款。",
            ),
            (
                "你设计的 B 端系统上线后，一线业务人员嫌麻烦继续私下用 Excel，你怎么破局？",
                "追问 1：上线前为什么没发现录入成本高于收益？你去一线跟岗过几天？",
                "追问 2：除了靠老板行政命令强推，你在产品侧怎么重构让他们愿意主动用？",
                "踩坑回答：我们做了几次培训，还简化了表单字段，后来使用率就上来了。",
                "高分重答：蹲点一线 3 天发现原本需要重复填 19 个字段且导出慢；改用 OCR 自动预填 + 批量导入并砍掉 11 个非必填项，将单据录入从 6 分钟压到 45 秒，2 个月内活跃覆盖率从 34% 升至 91%。",
            ),
            (
                "B 端项目周期长、难做 AB 测试，你怎么向老板证明你做的这个版本产生了真实商业价值？",
                "追问 1：怎么把“提升效率”翻译成财务听得懂的人天节约、坏账下降或续费率提升？",
                "追问 2：上线后的哪项数据曾打脸你原先的假设？",
                "踩坑回答：客户满意度高了，工单变少了，续费情况也挺稳定。",
                "高分重答：上线前先冻结 4 周旧流程工时、差错率与实施人天作为基线；上线 60 天后核算平均实施周期从 28 天缩至 16 天、单客户交付毛利提升 9pp，用财务可审计指标结项。",
            ),
        ],
    },
    {
        "slug": "growth-pm",
        "name": "增长产品经理（拉新 / 留存 / 转化漏斗）",
        "en_name": "Growth Product Manager",
        "level": "2–7 年",
        "search_intent": "增长产品经理面试深挖、裂变与留存策略、防羊毛党与长期LTV核算",
        "practice_param": "growth-pm",
        "core_metrics": ["CAC 与 LTV/CAC 回收周期", "次日 / 7 日 / 30 日留存曲线", "核心漏斗步步转化率", "真实自然新增 vs 补贴水分"],
        "drill_chains": [
            (
                "你做的一次增长活动带来大量新增，但去掉补贴后次月留存跌穿，这次你怎么复盘？",
                "追问 1：怎么提前设计防羊毛党规则和长期 ROI 回收口径？",
                "追问 2：给你同样预算重来一次，你会把钱从拉新挪到哪个激活环节？",
                "踩坑回答：拉新人数超额完成了目标，只是后期运营没跟上留存一般。",
                "高分重答：复盘发现现金直返引来 48% 非目标薅羊毛人群；重构机制为“完成核心 aha 动作解锁权益 + 阶梯奖励”，虽然获客单价微升 12%，但 30 日留存翻倍、LTV/CAC 从 0.8 扭正到 2.4。",
            ),
            (
                "在预算几乎为 0 的存量阶段，你是如何靠产品机制挖出 20%+ 转化增量的？",
                "追问 1：怎么锁定漏斗里性价比最高的那一层流失，而不是到处乱改按钮颜色？",
                "追问 2：实验上线后的长期疲劳效应（Novelty Effect）怎么剔除？",
                "踩坑回答：我们优化了弹窗样式和注册流程，转化率提升了不少。",
                "高分重答：通过行为回放发现 61% 用户卡在“先强制登录才能看到结果”；把体验链路前置为“免登录出前 3 条结果 + 完整报告解锁登录”，连续跑满 21 天消除新奇效应后净注册转化稳定提升 +27%。",
            ),
            (
                "增长指标和主站体验经常打架（比如弹窗拉转化但用户骂），你怎么和核心产品团队博弈？",
                "追问 1：你的实验里设了哪些体验护栏指标（如退订率、停留时长、负反馈率）？",
                "追问 2：什么时候应该主动叫停一个短期数据很好看的增长实验？",
                "踩坑回答：尽量把弹窗做得好看克制一点，大家互相配合达成 KPI。",
                "高分重答：和主站共建“一票否决护栏”——只要 7 日卸载率或客诉率上升超 0.3pp，哪怕当日转化涨 15% 也自动下线，用共同的长期留存目标替代短期抢流量。",
            ),
        ],
    },
    {
        "slug": "monetization-pm",
        "name": "商业化产品经理（变现 / 定价 / 会员 / 广告）",
        "en_name": "Monetization Product Manager",
        "level": "3–8 年",
        "search_intent": "商业化产品经理面试题、会员定价分层、付费墙设计与体验平衡",
        "practice_param": "monetization-pm",
        "core_metrics": ["ARPU / ARPPU 与付费渗透率", "会员续费率与退款率", "eCPM / 广告填充率", "商业化对核心留存的负向损耗"],
        "drill_chains": [
            (
                "你设计的会员体系或付费墙怎么定权益边界和价格锚点？凭什么用户愿意掏钱？",
                "追问 1：调价或收紧免费额度后，免费用户的流失和口碑反弹怎么量化评估？",
                "追问 2：连包月、季卡、年卡的价格阶梯是怎么通过价格弹性测试算出来的？",
                "踩坑回答：参考了竞品 19 元/月的定价，把高级功能放到 VIP 里，收入涨了 30%。",
                "高分重答：先通过用户价值聚类把“高频刚需但低边际成本”的基础体验保留免费做裂变，将“深度报告导出与批量效率”划入付费；经 Van Westendorp 价格测试与三档锚定，付费率从 2.1% 升至 3.8%，退款率保持 <1.5%。",
            ),
            (
                "老板要本季度营收多冲 40%，但流量大盘没涨，你的拆解公式和优先级排序是什么？",
                "追问 1：短期杀鸡取卵（狂插广告/硬付费墙）和可持续变现的界线怎么画？",
                "追问 2：在你的过往项目里，哪个变现动作投入产出比最高，哪个完全不及预期？",
                "踩坑回答：一方面提付费率，一方面提客单价，同时拓展广告位。",
                "高分重答：按 `收入 = 活跃 × 付费触发触达率 × 转化率 × ARPPU × 复购` 拆解，发现高意图场景触达率仅 18% 为最大短板；优先在核心结果页嵌入精准权益升级而非首页盲目弹窗，单季营收增 36% 且次月留存零下降。",
            ),
            (
                "如果付费转化涨了，但大量用户首月自动扣费后投诉退款，你会怎么重构订阅体验？",
                "追问 1：扣费前提醒和一键取消短期会掉续费，你怎么说服管理层接受？",
                "追问 2：如何从“靠忘记取消赚钱”转向“靠真实复访价值自动续费”？",
                "踩坑回答：加个扣费提醒短信，减少客诉，同时多给会员发些优惠券。",
                "高分重答：用数据测算客诉通道惩罚与渠道评分下跌带来的自然流量损失远超暗扣收益；改为续费前 3 天展示“本月已为你节省 X 小时/生成 Y 份报告”的价值账单，主动续费率反升 8pp，客诉下降 72%。",
            ),
        ],
    },
    {
        "slug": "qa-eval-engineer",
        "name": "测试开发 / AI 评测工程师（自动化 / 稳定性 / Eval）",
        "en_name": "QA & AI Evaluation Engineer",
        "level": "2–7 年",
        "search_intent": "测试开发与AI Eval工程师面试题、大模型自动化评测体系、线上逃逸Bug治理",
        "practice_param": "qa-eval",
        "core_metrics": ["线上漏测率（Escaped Defects）", "自动化回归覆盖率与执行时长", "LLM-as-a-Judge 人工一致率", "发布阻断精准度"],
        "drill_chains": [
            (
                "大模型输出每次都不一样，你怎么搭建一套开发和产品都服气的 AI 自动化评测体系？",
                "追问 1：用大模型当裁判（LLM-as-a-Judge）本身也会偏心或误判，怎么校准？",
                "追问 2：评测维度太多导致跑一次又慢又贵，怎么分层设门禁？",
                "踩坑回答：我们整理了 200 条问题让 GPT-4 打分，分数高了就允许上线。",
                "高分重答：先拆分确定性规则断言（格式/引用行号/延迟/禁词）与主观语义评分；裁判 Prompt 用 100 条双盲人工标注校准到一致率 >88%，PR 门禁只跑 40 条高危快测（<3 分钟），全量 300 条夜间回归。",
            ),
            (
                "你搭建的自动化测试平台很多团队跑了一阵就废了（用例老挂没人修），你怎么解决维护成本？",
                "追问 1：UI 自动化极易碎，你的测试金字塔比例是怎么重构的？",
                "追问 2：怎么量化你做的测试工程工具为业务省下了多少人天？",
                "踩坑回答：要求测试同学每次发版前必须把失败的脚本修好再合代码。",
                "高分重答：砍掉 70% 脆弱的端到端 UI 脚本，下沉到契约接口与核心主干流程，引入自动录放流量比对（Diff Replay），将维护工时压缩 65%，上线前拦截高危回归缺陷 23 起。",
            ),
            (
                "发版时间极其紧张，研发和产品联手催你“先带病上线回头再修”，你如何专业博弈？",
                "追问 1：你的风险分级标准是什么？哪类缺陷可以灰度放行、哪类必须一票否决？",
                "追问 2：你如何提供折中方案既保业务窗口又守住质量底线？",
                "踩坑回答：如果影响核心功能就坚决不给上，让老板拍板签字免责。",
                "高分重答：不情绪化对抗，10 分钟内把缺陷影响面、受影响用户比例、回滚预案和灰度开关打包成风险单；对资损/数据损坏一票否决，对局部体验缺陷提出“5% 灰度+实时监控+可秒级回滚”可控上线方案。",
            ),
        ],
    },
    {
        "slug": "c-end-pm",
        "name": "C 端产品经理（社区 / 内容 / 社交 / 工具应用）",
        "en_name": "Consumer Product Manager",
        "level": "1–7 年",
        "search_intent": "C端产品经理面试高频题、用户洞察与需求伪命题证伪、产品冷启动与留存",
        "practice_param": "c-end-pm",
        "core_metrics": ["次留 / 7 日留存与 DAU/MAU 粘性", "核心内容消费/互动深度", "冷启动自然传播系数 K 值", "NPS 与核心场景完播率"],
        "drill_chains": [
            (
                "说一个你曾经深信不疑、但上线后彻底证伪的产品想法，你是怎么发现并止损的？",
                "追问 1：做之前有没有用最小成本（MVP / 假门测试）验证过？为什么还是踩坑了？",
                "追问 2：这个教训如何改变了你后面做需求评审的习惯？",
                "踩坑回答：之前做了个复杂社区互动功能，用户不太爱用，后来下线了。",
                "高分重答：曾假设用户想在工具内做长内容分享，投入 3 周开发后 7 日渗透仅 1.4%；回访 12 位目标用户发现他们只要“1 秒生成高颜值结果小票发朋友圈”，随即砍掉重社区改为轻分享卡片，自然裂变流量涨 4 倍。",
            ),
            (
                "在没有大流量推荐位的情况下，你是怎么帮一个 0–1 新功能找到前 1,000 个种子用户的？",
                "追问 1：你怎么区分种子用户的“客套夸奖”和“真实付费/复访刚需”？",
                "追问 2：早期留存卡在 15% 上不去，你是怎么拆解定位核心卡点的？",
                "踩坑回答：在小红书和微信群发帖宣传，拉了个种子用户群收集反馈。",
                "高分重答：不靠广撒网，只锁定正在痛点期（如刚被拒简历/明天要面试）的 50 位精准用户做 1v1 录屏观察，只认“7 天内主动二次回访”作真实留存指标，连续迭代 3 版把核心路径耗时从 12 分钟缩至 2 分钟。",
            ),
            (
                "如果面试官现场让你拆解一款你日常高频使用的产品，你会怎么避免流于表面夸功能？",
                "追问 1：它当前最大的商业化与用户体验矛盾是什么？",
                "追问 2：如果你接手它的下一版本，你最想砍掉哪个功能？为什么？",
                "踩坑回答：它的界面很简洁、交互流畅、推荐算法很精准，很懂用户。",
                "高分重答：按“目标人群核心焦虑 → 供需生态飞轮 → 关键指标约束 → 竞品差异壁垒”四层拆解，并结合公开财报或留存短板提出有取舍代价的改进假设与 AB 验证设计。",
            ),
        ],
    },
    {
        "slug": "operations-growth",
        "name": "互联网运营专家（内容 / 社群 / 电商 / 活动）",
        "en_name": "Digital Operations Specialist",
        "level": "2–7 年",
        "search_intent": "互联网运营面试深挖、内容流量复利、私域转化与活动ROI复盘",
        "practice_param": "operations",
        "core_metrics": ["曝光→点击→转化全链路 ROI", "自然搜索/推荐长尾占比", "复购率与私域 LTV", "单人内容产能与自动化提效"],
        "drill_chains": [
            (
                "你做过最爆的一场活动或一篇 10w+ 内容，剔除运气成分后可复制的方法论是什么？",
                "追问 1：如果换一个产品或预算砍半，你的方案里哪 3 步依然能跑通？",
                "追问 2：那次爆火带来了多少真实成交/高留存用户，还是只有一堆看热闹的泛粉？",
                "踩坑回答：那次抓住了热点话题，标题起得好，阅读量破 10 万涨粉 3000。",
                "高分重答：核心不在追娱乐热点，而在于把高频痛点包装成“可自测模板/对比清单”作为钩子；将这套结构复用在 6 个细分话题上，平均收藏率稳定在 14%+，私域转化精准度比泛热点高 5 倍。",
            ),
            (
                "很多社群拉完人 3 天就死群了，你是如何量化私域健康度并提升复购转化的？",
                "追问 1：发广告掉粉、不发广告没业绩，你的内容价值与促销频次怎么配比？",
                "追问 2：你用哪些 AI 或自动化工具把手工重复运营动作解放出来的？",
                "踩坑回答：每天在群里发早安和干货，定期做秒杀和答疑保持活跃。",
                "高分重答：把大杂烩群改为“7 天任务营+周期固定情报周报”，用明确节点制造交付感；同时用脚本自动汇总高频提问沉淀成公开 FAQ 页面反哺搜索流量，单人运营承载用户数扩大 4 倍。",
            ),
            (
                "当投流成本（CPA）持续上涨 40% 时，你如何调整投放与自然流量配比守住利润？",
                "追问 1：怎么通过落地页承接和钩子重构把同样流量的转化率拉高？",
                "追问 2：哪些渠道数据看着点击高但后端 ROI 长期倒挂，你是怎么果断砍掉的？",
                "踩坑回答：优化投放素材多测几组创意，同时拓展一些免费的新媒体渠道。",
                "高分重答：建立分渠道 30 天回收看板，砍掉点击高但 7 日流失超 80% 的 2 个泛信息流计划，将 35% 精力转向搜索长尾内容与工具型诱饵页，60 天内把综合获客成本压降 31%。",
            ),
        ],
    },
    {
        "slug": "pmo-project-manager",
        "name": "技术项目经理 / PMO（跨团队交付 / 风险管控）",
        "en_name": "Technical Project Manager / PMO",
        "level": "3–8 年",
        "search_intent": "项目经理PMO大厂面试题、跨部门推不动怎么解决、延期风险预警与范围蔓延控制",
        "practice_param": "pmo",
        "core_metrics": ["重点项目按期交付率", "需求变更率与范围蔓延拦截", "跨团队阻塞平均解决时长", "研发资源利用率与返工率"],
        "drill_chains": [
            (
                "你没有实权（不是研发和产品的直属老板），跨部门协同推不动、互相甩锅时你怎么破局？",
                "追问 1：除了拉大老板压人，你在机制层面怎么让协作方愿意按时交付？",
                "追问 2：举一个真实案例，当时最核心的利益冲突是什么？你如何重新对齐？",
                "踩坑回答：多沟通拉齐目标，每天开站会盯进度，实在不行升级找领导协调。",
                "高分重答：不靠催进度当“传话筒”，而是先帮依赖方算清“不配合导致的共同业务损失”并把大需求拆成不占其主线排期的最小接口；将跨团队依赖公开透明化进周会红黄灯看板，阻塞平均解决周期从 5 天缩到 1.2 天。",
            ),
            (
                "项目临上线前一周，业务方突然硬塞一个高优改动，你是硬顶回去还是妥协？",
                "追问 1：你怎么用数据评估这次变更对原排期、测试覆盖和线上稳定性的量化冲击？",
                "追问 2：事后如何建立变更控制委员会（CCB）防止每次发版都被突袭？",
                "踩坑回答：和业务沟通风险，能排下就加班做，排不下就放到下个版本。",
                "高分重答：立刻拿出“范围-时间-质量”三选一影响评估表，明确告知硬塞该需求将导致核心压测缺失、延期概率升至 75%；推动拆出可独立灰度的小步快跑方案，主版本如期零事故上线，新增需求 5 天后热更。",
            ),
            (
                "你怎么证明你这个 PMO 的存在真的让交付变快了，而不是多了一层填表流程？",
                "追问 1：你砍掉过哪些低效会议或冗余审批？",
                "追问 2：如果把你从那个项目抽走，哪里会立刻出问题？",
                "踩坑回答：项目最终按时上线了，团队反馈流程比以前清晰很多。",
                "高分重答：用导入前后两个季度对比数据说话：需求返工率从 26% 降至 9%、跨团队集成提测延期天数从平均 4.5 天降至 0.8 天，同时将团队周例会总时长压缩 40%。",
            ),
        ],
    },
    {
        "slug": "software-engineer-en",
        "name": "Software Engineer — Behavioral & Technical Deep-Dive (English / Global)",
        "en_name": "Software Engineer Behavioral & System Deep-Dive",
        "level": "L4–L6 / Senior & Staff",
        "search_intent": "Software Engineer behavioral interview questions, STAR method follow-ups, technical trade-offs",
        "practice_param": "swe-en",
        "core_metrics": ["P99 Latency & Error Budget", "Availability SLA & MTTR", "Cost per Request / Infra Savings", "Cross-team Adoption & Blast Radius"],
        "drill_chains": [
            (
                "Tell me about the hardest technical trade-off you personally made where every option had clear downsides.",
                "Follow-up 1: What specific data or benchmark proved your Option A beat Option B?",
                "Follow-up 2: What broke or degraded after shipping, and how did you mitigate the downside?",
                "Weak answer: We migrated our service to microservices to scale better and the team was happy with the result.",
                "Strong answer: Facing 3x traffic growth with a 2-week deadline, I chose targeted read-replica partitioning plus idempotent async queues over a full rewrite—cutting P99 latency from 520ms to 95ms while explicitly accepting a 2-second eventual consistency window on analytics views.",
            ),
            (
                "Describe a production outage you owned end-to-end. What went wrong in your initial diagnosis?",
                "Follow-up 1: How did you communicate blast radius to leadership before knowing the root cause?",
                "Follow-up 2: Which automated guardrail did you add so human discipline is no longer required?",
                "Weak answer: There was a memory leak in production, I checked logs, fixed the bug, and redeployed.",
                "Strong answer: During a peak checkout spike, error rates hit 4.8%. I triggered rollback within 4 minutes to stop revenue loss before debugging; root-cause analysis showed unbounded connection retries. Added circuit breakers and canary error-budget gates that caught 2 similar regressions pre-prod.",
            ),
            (
                "Tell me about a time you pushed back against a senior stakeholder or product requirement.",
                "Follow-up 1: How did you separate personal preference from measurable engineering risk?",
                "Follow-up 2: What alternative did you propose to achieve their business goal safely?",
                "Weak answer: Product wanted a feature fast, I told them we had tech debt so we delayed it.",
                "Strong answer: Instead of saying 'no', I quantified that skipping schema migration validation risked 40 minutes of write downtime; proposed a dual-write shadow migration that shipped the core user value on schedule with zero downtime.",
            ),
        ],
    },
]

# =====================================================================
# 二、15 个热门互联网/AI 公司入职前客观核查清单（/company-check/{slug}/）
# 严格遵循中立客观四态核验原则：不发布未经证实的负面指控，专注公开维度与面试反问
# =====================================================================
COMPANIES_CHECK = [
    ("bytedance", "字节跳动（ByteDance / 抖音 / 豆包 / 飞书）", "内容平台 / 大模型 / 全球化商业化", "重点核实：所在业务线是核心增长部门（豆包/商业化/电商/TikTok）还是探索型新业务；职级（2-1/2-2/3-1）对应的真实汇报层级与绩效分布口径；年终奖月数与期权回购/归属节奏。"),
    ("tencent", "腾讯（Tencent / 微信 / 混元 / 腾讯云 / IEG）", "社交 / 游戏 / 企业服务 / 大模型", "重点核实：具体所属 BG（WXG/IEG/CSIG/TEG/PCG）与盈利状态；职级（9/10/11 级）及晋升通道拥挤度；正式编制 vs 社招外包合同主体核验。"),
    ("alibaba", "阿里巴巴（淘天 / 阿里云 / 通义 / 国际数字商业）", "电商 / 云计算 / 开源大模型 / 跨境", "重点核实：所属独立业务集团的独立核算与盈利考核指标；职级改革后对应的薪资结构与股权归属条款；团队近 12 个月组织架构稳定性。"),
    ("meituan", "美团（核心本地商业 / 无人机 / 海外 Keeta / AI）", "本地生活 / 即时零售 / 全球化", "重点核实：核心到店到家业务与海外/创新业务的考核周期差异；职级（L7/L8/L9）评审标准与季度 OKR 节奏；跨城调动与加班调休口径。"),
    ("pinduoduo", "拼多多（PDD / Temu）", "国内电商 / 跨境电商", "重点核实：工作制（单休/大小周/工时预期）与个人生活边界匹配度；薪资中固定月薪、竞业协议范围与年终绩效占比；岗位职责是业务攻坚还是高频执行。"),
    ("xiaohongshu", "小红书（RED）", "内容社区 / 电商 / 商业化 / 搜索与 AI", "重点核实：商业化、交易、社区、搜索各线资源倾斜度；期权估值口径与流动性规则；入职后 90 天试用期考核的具体量化目标。"),
    ("kuaishou", "快手（Kuaishou / 可灵 Kling AI）", "短视频 / 电商 / AI 视频生成", "重点核实：核心电商主站与可灵 AI 等前沿技术团队的资源投入周期；职级（E7/E8/E9）晋升门槛；岗位是存量维稳还是增量创新。"),
    ("baidu", "百度（搜索 / 文心 / 智能云 / 萝卜快跑）", "搜索 / 大模型 / 云与自动驾驶", "重点核实：所属业务线的商业变现闭环与集团战略优先级；绩效评级分布与调薪节奏；研发/产品岗位在 AI 重构中的实际决策权限。"),
    ("netease", "网易（游戏 / 有道 / 云音乐 / 严选）", "游戏 / 教育 AI / 音乐社区", "重点核实：具体事业部（互娱/雷火/有道/云音乐）独立财务状况与福利差异；项目组处于立项研发期、成熟现金牛期还是收缩优化期；年终奖金发放规则。"),
    ("jd", "京东（零售 / 物流 / 科技 / 工业）", "自营电商 / 供应链 / 产业科技", "重点核实：薪资结构中“16–20 薪”对应的真实绩效达成比例；采销/产研不同序列的考勤与考核标准；所在类目或中台的业务增长趋势。"),
    ("huawei", "华为（ICT / 终端 / 华为云 / 车 BU）", "硬件 / 云计算 / 智能汽车 / 操作系统", "重点核实：正式员工 vs OD 合同主体与转正概率口径；职级（15–19 级）与绩效 A/B+/B/C 分布；TUP/虚拟股分红周期与海外出差要求。"),
    ("mihoyo", "米哈游（miHoYo / HoYoverse）", "二次元游戏 / 引擎与 AI 交互", "重点核实：具体项目组（成熟上线项目 vs 在研未公布新项目）的周期风险；团队审美与工程标准门槛；年终奖弹性区间与加班文化真实体感。"),
    ("moonshot", "月之暗面（Moonshot AI / Kimi）", "通用大模型 / AI 原生消费应用", "重点核实：当前产品迭代方向与商业化验证进度；创业高密度节奏下个人边界与职责清晰度；期权池行权价、稀释条款与现金薪资配比。"),
    ("zhipu", "智谱 AI（Zhipu AI / GLM）", "基座大模型 / 政企与开发者 API", "重点核实：ToB 政企私有化交付 vs ToC/API 标准化产品的岗位权重；项目出差与交付压力；技术路线与个人职业履历的长期复用价值。"),
    ("minimax", "MiniMax（海螺 AI / 星野 / 开放平台）", "多模态大模型 / 视频语音 / 全球化 C 端", "重点核实：出海多模态产品（视频/音频）与国内业务线的增长指标；团队扁平化协作下的结果交付节奏；薪资现金与期权比例及竞业条款。"),
]

# =====================================================================
# 三、15 个可灵 Kling / 即梦 Seedance 2.0 / Veo 3 / Sora 2 爆款分镜 Prompt 模板（/storyboard-prompts/{slug}/）
# 放大全账号唯一自然 Google 流量最高仓（storyboard-scavenger）的增长红利！
# =====================================================================
STORYBOARD_TEMPLATES = [
    ("kling-cinematic-short-drama", "可灵 Kling 电影感竖屏短剧分镜与提示词模板", "Kling 2.0 / 2.6", "竖屏短剧 / 情绪冲突开场", "低机位缓慢推进（Slow Dolly In），35mm 电影镜头，浅景深", "Cinematic vertical shot, 35mm anamorphic lens, rain-soaked neon street at night, a young woman turns sharply toward camera holding a torn offer letter, shallow depth of field, warm tungsten rim light contrasting cold cyan rain, subtle handheld micro-shake, 24fps film grain, ultra realistic."),
    ("kling-ecommerce-product-hero", "可灵 Kling 高转化电商产品广告 5 秒镜头提示词", "Kling 2.0 / 2.6", "3C / 咖啡 / 美妆产品主图视频", "微距环绕滑轨（Macro Orbit 45°）+ 升格 60fps 慢动作", "Commercial macro studio shot of a matte obsidian espresso cup on dark slate, golden crema pouring in silky slow motion, delicate rising steam catching soft side key light, smooth 45-degree orbital camera glide, crisp specular highlights, clean minimalist luxury ad aesthetic."),
    ("kling-wuxia-action-fight", "可灵 Kling 古风武侠竹林打斗运镜分镜模板", "Kling 2.0 / 2.6", "古风国漫 / 仙侠短片", "高速甩镜跟拍（Whip Pan Tracking）+ 飘落竹叶前景遮挡", "Epic Chinese wuxia cinema shot in misty bamboo forest at dawn, lone swordsman in flowing ink-black robes leaps diagonally through drifting bamboo leaves, dynamic low-angle tracking camera, volumetric morning sunbeams piercing fog, crisp cloth physics, dramatic motion blur."),
    ("kling-cyberpunk-city-chase", "可灵 Kling 赛博朋克雨夜霓虹追逐分镜提示词", "Kling 2.0 / 2.6", "科幻短片 / 音乐视觉", "FPV 低空穿越俯冲（Dynamic FPV Swoop）", "Neon-drenched cyberpunk alleyway in pouring rain, reflective wet asphalt mirroring holographic magenta and cyan billboards, sleek electric motorcycle weaving past steam vents, dynamic low-altitude FPV tracking shot, rain droplets streaking across lens, Blade Runner mood."),
    ("seedance-character-emotion-closeup", "即梦 Seedance 2.0 人物微表情与情绪反转分镜模板", "Seedance 2.0 / 即梦", "职场剧情 / 情感口播故事片", "特写缓推（Tight Close-Up Push-In）+ 自然窗光", "即梦 5 秒特写镜头：深夜工位台灯冷光下，年轻产品经理盯着屏幕沉默 1 秒，随后缓缓深吸一口气，嘴角克制地扬起一丝释然微笑；85mm 浅景深特写缓慢推近，细腻皮肤质感与眼神光变化，写实电影调色，无过度美颜。"),
    ("seedance-music-mv-beat-cut", "即梦 Seedance 2.0 音乐卡点 MV 多镜头转场脚本", "Seedance 2.0 / 即梦", "音乐 MV / 节奏卡点短视频", "三镜连切（广角建立 → 中景律动 → 旋转匹配剪辑）", "即梦 10 秒多镜头分镜：[0-3s] 黄金时刻天台广角，风吹起白色衬衫，逆光轮廓；[3-6s] 镜头随鼓点向前急推至中景，人物转身回头；[6-10s] 360度环绕升格慢动作，城市晚霞灯火在背景虚化成金色光斑，柯达 2383 电影胶片色调。"),
    ("seedance-anime-healing-slice", "即梦 Seedance 2.0 新海诚风治愈系动画分镜模板", "Seedance 2.0 / 即梦", "二次元治愈 / 书单情感号", "固定远景微风动效 + 云影缓慢流动", "日式治愈系手绘动画风格，傍晚海边无人电车站，橘粉色积雨云倒映在湿润站台，蓝色电车缓缓驶过卷起微风与光尘，细腻水彩质感与高对比光影，柔和镜头微微右摇，氛围宁静温暖。"),
    ("seedance-brand-storytelling-ad", "即梦 Seedance 2.0 品牌温情故事短片七要素分镜", "Seedance 2.0 / 即梦", "品牌 Tvc / 个人 IP 宣传片", "中景横向滑轨（Smooth Lateral Tracking）", "清晨暖阳斜射进木质书房，桌面摊开手写笔记与温热手冲咖啡，镜头平稳横移扫过白板上的职业路线草图，自然浅景深过渡到窗外苏醒的城市天际线，暖色调纪录片光影，真实生活质感。"),
    ("seedance-chinese-ink-painting", "即梦 Seedance 2.0 新中式水墨国风流动分镜模板", "Seedance 2.0 / 即梦", "文旅宣传 / 国风品牌视觉", "缓慢航拍拉远（Slow Aerial Pull-Back）", "新中式青绿山水写意水墨风，浓淡墨色在宣纸纹理上自然晕染化作云雾缭绕的群峰，一叶扁舟划破江面泛起金箔般涟漪，镜头如卷轴般平稳拉远，东方留白美学，飘逸雅致。"),
    ("veo3-commercial-food-macro", "Google Veo 3 商业美食微距广告与原生音效分镜", "Google Veo 3", "餐饮广告 / 质感短片", "超微距俯拍推近（Top-Down Macro Push）+ 环境 ASMR 声景", "Ultra-crisp commercial macro shot of crispy golden tempura dipping into dark soy broth, delicate oil bubbles shimmering, warm tungsten studio backlighting, shallow depth of field, subtle ambient kitchen sizzle and crisp crunch audio cues, 4K cinema grade."),
    ("veo3-tech-product-launch", "Google Veo 3 科技硬件发布会级开场动画分镜", "Google Veo 3", "AI 产品发布片 / SaaS 官网首屏", "极简暗黑棚拍扫光（Sweeping Rim Light Reveal）", "Sleek anodized titanium wearable device emerging from soft obsidian shadow, precision laser-thin cyan rim light sweeping slowly across chamfered edges, ultra-smooth robotic arm camera reveal, Apple-keynote level industrial minimalism, crisp subtle metallic resonance."),
    ("veo3-documentary-city-timelapse", "Google Veo 3 城市职场纪录片质感延时与人像衔接", "Google Veo 3", "职场纪实 / 个人品牌纪录片", "高楼延时平滑衔接街头手持跟拍", "Documentary realism: dusk settles over Shenzhen CBD glass towers as office lights flicker on, smoothly transitioning to eye-level handheld tracking of commuters exiting a glowing subway escalator, natural practical lighting, candid human authenticity."),
    ("sora2-surreal-concept-transition", "OpenAI Sora 2 超现实概念视觉一镜到底转场模板", "OpenAI Sora 2", "创意短片 / 病毒传播概念广告", "无缝穿透式一镜到底（Continuous Morph Fly-Through）", "Continuous unbroken camera fly-through starting inside a glowing glass coffee cup, smoothly emerging above a miniature snow-covered alpine train crossing a viaduct at twilight, magical realism lighting, buttery smooth 24fps motion continuity."),
    ("sora2-explainer-3d-isometric", "OpenAI Sora 2 3D 等距微缩世界产品解说分镜", "OpenAI Sora 2", "AI 工具解说 / 知识科普动画", "45° 等距上帝视角缓慢环绕（Isometric Diorama Pan）", "Charming miniature 3D isometric diorama of a futuristic career studio: tiny glowing resume cards float along conveyor tracks into an AI radar scanner, soft clay-and-glass PBR materials, warm studio global illumination, smooth gentle camera pan."),
    ("multi-model-workplace-talking-broll", "通用口播高质感 B-Roll 空镜分镜库（适配可灵/即梦/Veo）", "Kling / Seedance / Veo", "知识博主口播 / 职场干货 B-Roll", "中景平稳推轨 + 强对比自然光", "Clean editorial B-roll of a developer's desk at golden hour: laptop screen softly glowing with clean code and charts, hand jotting notes in a minimalist notebook, subtle dust motes floating in warm window beam, calm slow push-in, ideal background for voiceover."),
]

# =====================================================================
# 四、10 个高频岗位简历 vs JD 证据拆解自检模板页（/resume-check/{slug}/）
# =====================================================================
RESUME_CHECKS = [
    ("ai-pm-transition", "传统产品经理转 AI 产品经理：简历 JD 匹配与证据补齐清单", "AI产品经理", ["大模型/Agent落地闭环", "评测集(Eval)与Badcase归因", "Token成本与延迟ROI测算", "业务场景边界与人工兜底设计"], "参与公司 AI 助手项目，负责对接研发上线。", "独立定义客服 Agent 意图路由与 300 条黄金评测集，通过 Badcase 归因将回答准确率从 68% 提至 89%，单次调用成本压降 62%。"),
    ("backend-senior-jump", "3–8 年后端开发跳槽涨薪：简历 JD 高频要求与防踩坑自检", "高级后端开发", ["高并发性能基线与优化前后对比", "分布式一致性与故障止血复盘", "核心架构拍板与方案 B 取舍", "可观测性与工程效率量化"], "负责订单系统日常维护和性能优化，提升系统稳定性。", "主导大促订单热点链路重构，通过多级缓存与异步削峰将峰值 4,200 QPS 下 P99 延迟从 680ms 压至 85ms，连续 3 次大促零资损。"),
    ("data-analyst-upgrade", "数据分析师跳槽大厂：简历避开“取数工具人”标签的证据清单", "高级商业/策略数据分析师", ["从异动定位到策略落地的业务闭环", "AB 实验设计与统计显著性把控", "剔除混杂因素的因果归因案例", "指标体系搭建与决策影响面"], "熟练使用 SQL/Python 取数出周报，支持运营团队分析活动效果。", "拆解新客次留跌 6pp 根因并主导 10% 灰度 AB 实验重构首日引导，验证实验组 7 日留存净增 +3.1pp（p<0.01）后全量推广。"),
    ("frontend-senior-check", "中高级前端简历 JD 证据自检：性能、工程化与业务结果写法", "高级前端工程师", ["真实用户 RUM 性能指标（LCP/INP）", "复杂状态管理与重渲染优化数据", "跨端/微前端架构治理与构建提效", "前端稳定性与白屏率监控"], "使用 React/Vue 开发后台管理系统，优化了首屏加载速度。", "主导核心交易页 SSR 改造与分包治理，将真实用户 P75 LCP 从 2.9s 压至 1.25s，落地页跳出率下降 11%，本地热更从 18s 缩至 1.4s。"),
    ("b2b-pm-saas", "B 端/SaaS 产品经理简历自检：如何量化复杂流程与商业毛利", "高级 B 端产品经理", ["复杂业务建模与多租户权限抽象", "标品复用率 vs KA 定制权衡案例", "实施交付周期与一线使用率提升", "续费率 NDR 或客单价增长归因"], "负责 ERP 审批模块迭代，对接大客户需求，获得客户好评。", "将 KA 客户定制审批抽象为通用工作流引擎，后续复用至 14 家付费企业，平均实施交付周期从 28 天缩至 16 天，核心表单一线使用率从 34% 升至 91%。"),
    ("growth-pm-funnel", "增长产品经理简历匹配自检：拉新、留存与长期 LTV 写法规范", "增长产品经理", ["核心漏斗转化提升与真实对照口径", "剔除补贴水分的长期留存证据", "低成本产品内生增长机制（PLG）", "增长与体验护栏指标平衡案例"], "策划多次裂变拉新活动，带来数万新增用户，提升活跃度。", "将“强制登录”重构为“先体验结果再解锁完整报告”，跑满 21 天消除新奇效应后净注册转化提升 27%，30 日留存保持稳中有升。"),
    ("llm-algorithm-resume", "大模型算法工程师简历 JD 匹配：消融实验、推理吞吐与业务收益", "大模型算法工程师", ["SFT/DPO/RAG 选型依据与消融数据", "推理加速（vLLM/量化）延迟与精度代价", "离线 Benchmark 到线上 AB 指标转化", "高质量数据工程与防幻觉门禁"], "熟悉大模型微调和 RAG 技术，参与过公司垂类问答模型研发。", "构建 8,400 条清洗样本做 SFT+DPO 将业务抽取 F1 从 0.64 提至 0.85，通过 FP8 量化与 Prefix Caching 将 P95 TTFT 从 1.8s 压至 0.42s。"),
    ("qa-eval-resume", "测试开发 / AI Eval 简历匹配自检：从“点点点”到质量门禁架构", "测试开发 / AI 评测工程师", ["线上漏测率与故障拦截数量", "自动化测试金字塔重构与维护降本", "AI 模型自动化评测集与裁判校准", "CI/CD 发布门禁与压测容量保障"], "负责版本功能测试和自动化脚本编写，保障项目顺利上线。", "搭建 300 条黄金测试集与自动化回归门禁，将裁判模型与人工一致率校准至 89%，上线前拦截高危缺陷 23 起，手工回归耗时压缩 65%。"),
    ("operations-resume", "互联网运营简历 JD 证据自检：告别自嗨数据，用 ROI 与复利说话", "资深增长/内容运营", ["曝光→点击→转化全链路 ROI 漏斗", "可复制的爆款内容/活动结构模型", "自然长尾流量占比与私域复购 LTV", "跨部门协同与工具化提效产能"], "负责公众号和小红书运营，产出多篇爆款文章，涨粉数千人。", "围绕高意图搜索痛点建立“自测模板+专题周报”内容模型，平均收藏率达 14%+，60 天内将综合获客成本压降 31%，私域复购提升 2.1 倍。"),
    ("fresh-grad-resume", "应届生 / 0–2 年求职简历 JD 匹配自检：小项目写出硬核证据", "校招 / 初级产研", ["把课程/开源/实习拆出清晰个人边界", "小样本下的前后对比与可验证产出", "主动发现并解决真实痛点的自驱证据", "贴合目标 JD 术语而不堆砌空洞词汇"], "在校期间参与多个项目开发，学习能力强，能快速适应团队工作。", "独立开发并开源简历 JD 本地匹配工具，编写 98 项自动化测试覆盖核心边界条件，上线 30 天获得 87 位开发者 Star 与 300+ 独立使用。"),
]


def _escape(text: str) -> str:
    return html.escape(str(text or ""))


def _load_radar_snapshot(root: pathlib.Path) -> dict | None:
    snap_file = root / "data" / "radar_snapshot.json"
    if not snap_file.is_file():
        return None
    try:
        return json.loads(snap_file.read_text(encoding="utf-8"))
    except Exception:
        return None


def build_all_extended_pages(
    *,
    root: pathlib.Path,
    docs_dir: pathlib.Path,
    site_base: str,
    suite_url: str,
    main_site: str,
    interview_site: str,
    build_date: str,
    bench_sample_date: str,
    bench_repos: list[dict],
    layout_fn: Callable,
    write_guarded_fn: Callable,
    quotable_fn: Callable,
    faq_details_fn: Callable,
    faq_schema_fn: Callable,
    hero_card_fn: Callable | None = None,
    showcase_fn: Callable | None = None,
) -> tuple[list[str], list[dict]]:
    """构建英文站、AI职场雷达公网版与 59 个 pSEO 高意图页面。

    返回：(新增 URL 列表, 供 llms-full.txt 汇总的页面元信息列表)
    """
    urls: list[str] = []
    llms_entries: list[dict] = []

    def _add(rel_path: str, slug: str, title: str, desc: str, body: str, ld: dict, *, lang: str = "zh-CN", og_img: str = "og-main.png", hreflangs: list[tuple[str, str]] | None = None, summary_line: str = "") -> None:
        out_path = docs_dir / rel_path / "index.html" if rel_path else docs_dir / "index.html"
        html_str = layout_fn(
            title=title,
            description=desc,
            canonical_path=f"{rel_path}/" if rel_path and not rel_path.endswith("/") else rel_path,
            body_html=body,
            json_ld=ld,
            lang=lang,
            og_image=f"{site_base}/assets/{og_img}",
            hreflangs=hreflangs,
        )
        write_guarded_fn(out_path, slug, html_str)
        full_url = f"{site_base}/{rel_path.strip('/')}/" if rel_path else f"{site_base}/"
        urls.append(full_url)
        llms_entries.append({"title": title, "url": full_url, "summary": summary_line or desc})

    # ------------------------------------------------------------------
    from search_journeys import extra_pages, topic_hub, job_row, work_filter
    extra_pages(_add,json.loads((root/"content/discovery.json").read_text()),site_base)
    # 模块 A：原生英文独立站（/en/ 与 /en/benchmark/，含双向 hreflang）
    # ------------------------------------------------------------------
    en_faqs = [
        {
            "q": "How do I install Ouba Classmate skills into Claude Code, Cursor, or Codex?",
            "a": "Run `claude plugin marketplace add ouxxyy/ouba-classmate` or `npx skills add ouxxyy/ouba-classmate` to install all 9 open-source career & creative skills in one command.",
        },
        {
            "q": "Does jd-resume-match upload my private resume or fabricate bullet points?",
            "a": "No. The resume-scoring tool runs locally with zero network requests and cites exact resume line numbers (L1..Ln) using deterministic scoring (`jd-match-rubric/0.1.0`).",
        },
        {
            "q": "What are the honest boundaries and limitations of this suite?",
            "a": "Self-developed tools focus on evidence auditing and mock interview drilling; `jd-resume-match` does not export visual PDF resumes (D3=0/2 in our public benchmark). Pair with dedicated PDF template skills when visual typesetting is needed.",
        },
    ]
    en_hero_card = (
        hero_card_fn(
            "ouba-classmate",
            "Ouba Classmate · Open-Source Career & Creative Agent Suite",
            "11 Original Repos · 8 Agent Skills · 12-Repo Benchmark · Local-First MCP",
            suite_url,
            is_en=True,
            eager=True,
        )
        if hero_card_fn
        else ""
    )
    en_modules_html = ""
    if showcase_fn:
        en_modules_html = (
            '<div class="showcase-toolbar">'
            '<div class="filter-pills" data-filter-scope="en-core-modules" role="group" aria-label="Filter modules">'
            '<button type="button" class="filter-pill is-active" data-filter-val="all" aria-pressed="true">All Core <span class="pill-count">4</span></button>'
            '<button type="button" class="filter-pill" data-filter-val="career" aria-pressed="false">Career <span class="pill-count">3</span></button>'
            '<button type="button" class="filter-pill" data-filter-val="creative" aria-pressed="false">AI Video <span class="pill-count">1</span></button>'
            '</div>'
            '<div class="showcase-controls"><button type="button" class="ctrl-btn" data-toggle-motion aria-pressed="false">⏸ Pause Motion</button></div>'
            '</div>'
            '<div id="en-core-modules" class="showcase-list">'
            + showcase_fn(
                "jd-resume-match",
                "1. Deterministic Resume vs. JD Matcher (jd-resume-match)",
                "Audits every JD requirement against exact resume lines (L1..Ln) using deterministic rubric scoring. Includes a zero-dependency Python stdio MCP Server.",
                f"{site_base}/tools/jd-resume-match/",
                "Tool Details →",
                "https://github.com/ouxxyy/jd-resume-match",
                index_label="01",
                install_cmd="uvx jd-resume-match-mcp --self-test",
                is_en=True,
            )
            + showcase_fn(
                "ai-interviewer",
                "2. Bilingual Voice AI Mock Interviewer (ai-interviewer)",
                "Drills real project stories with 2-level follow-up pressure testing, quote-cited 5-dimension scoring, and first-vs-retry answer comparisons.",
                f"{interview_site}/en/",
                "Launch Free Hosted App →",
                "https://github.com/ouxxyy/ai-interviewer",
                index_label="02",
                install_cmd="npx skills add ouxxyy/ouba-classmate --skill ai-interviewer",
                is_en=True,
            )
            + showcase_fn(
                "sherlock-company",
                "3. Pre-Offer Employer Research (sherlock-company)",
                "Separates verified filings, leads, conflicting claims, and unknowns before signing an offer. Outputs an offline HTML due-diligence dossier.",
                f"{site_base}/company-check/",
                "15 Tech Company Checklists →",
                "https://github.com/ouxxyy/sherlock-company",
                index_label="03",
                install_cmd="npx skills add ouxxyy/ouba-classmate --skill sherlock-company",
                is_en=True,
            )
            + showcase_fn(
                "storyboard-scavenger",
                "4. AI Video Storyboard & Prompt Skill (storyboard-scavenger)",
                "Breaks creative briefs into 7-element camera storyboards tailored for Kling, Seedance 2.0, Google Veo 3, and OpenAI Sora 2.",
                f"{site_base}/storyboard-prompts/",
                "15 Prompt Templates →",
                "https://github.com/ouxxyy/storyboard-scavenger",
                index_label="04",
                install_cmd="npx skills add ouxxyy/ouba-classmate --skill seedance-storyboard",
                is_en=True,
            )
            + "</div>"
        )
    else:
        en_modules_html = f"""<div class="grid">
      <div class="card"><h3>1. Deterministic Resume vs. JD Matcher (<code>jd-resume-match</code>)</h3><p>Audits every JD requirement against exact resume lines (L1..Ln).</p></div>
    </div>"""

    en_home_body = f"""
    <div class="card">
      <span class="badge">Open Source · MIT · Updated {build_date}</span>
      <h1>Ouba Classmate — Open-Source AI Career Agent Skills &amp; Local MCP Suite</h1>
      {en_hero_card}
      {quotable_fn(
          f"$0 Open Source (MIT) · 9 Agent Skills · 1 PyPI Local MCP · 12-Repo Benchmark · 8 Free Mock Interviews/Day · Updated {build_date}",
          [
              "One-command install for Claude Code, Cursor & Codex: `npx skills add ouxxyy/ouba-classmate` and `uvx jd-resume-match-mcp --self-test` ($0 free, MIT licensed).",
              "Deterministic Resume-to-JD Matcher (`jd-resume-match`): scores every JD requirement against exact resume lines (L1..Ln) with 0 cloud upload and 0 fabrication.",
              "Free Voice & Text AI Mock Interviewer (`ai-interviewer`): live bilingual practice at interview.redboook.cn/en/ (8 free sessions/day, no API key needed). Honest boundary: no PDF visual typesetting (D3=0/2).",
          ],
          lang="en",
      )}
      <p><strong>Ouba Classmate</strong> is an open-source career engineering suite built for software engineers, product managers, and AI practitioners. Instead of black-box resume rewriting, it combines multi-platform job discovery, deterministic evidence-based JD matching, voice mock interviews, and pre-offer employer due diligence.</p>
      <div class="action-bar">
        <a class="btn-star" data-action="star" href="{suite_url}">★ Star on GitHub (ouxxyy/ouba-classmate)</a>
        <a class="btn-pill is-gold" href="{interview_site}/en/">Try Free Voice Mock Interview →</a>
        <a class="btn-pill" href="{main_site}/en/">1v1 Career Strategy &amp; Free Web Tools →</a>
        <a class="btn-pill" href="{site_base}/en/benchmark/">Read Public Benchmark (12 Repos) →</a>
      </div>
      <h3>Quick Install (Claude Code / Cursor / Codex / PyPI MCP)</h3>
      <pre><code>claude plugin marketplace add ouxxyy/ouba-classmate
npx skills add ouxxyy/ouba-classmate
uvx jd-resume-match-mcp --self-test</code></pre>
    </div>

    <h2>Core Open-Source Modules &amp; Live Dynamic Cards</h2>
    {en_modules_html}

    <h2>Honest Boundaries &amp; FAQ</h2>
    <div class="card">
      <p><strong>Capability Boundaries &amp; Pricing ($0 Open Source):</strong> <code>jd-resume-match</code> focuses strictly on deterministic line-number evidence verification rather than visual PDF typesetting (scored 0/2 on D3 in our public benchmark). Hosted interview demos offer 8 free sessions per visitor per day (30/IP) with zero API key required; self-hosting uses your own LLM API key.</p>
      <p><strong>Explore Live Market Signals &amp; Pricing:</strong> Browse the <a href="{site_base}/en/radar/">English AI Career Radar</a> for verified employer hiring snapshots, inspect our <a href="{site_base}/en/benchmark/">12-repo open benchmark methodology</a>, or review <a href="{site_base}/pricing.md">transparent pricing &amp; free quotas</a>.</p>
    </div>
    {faq_details_fn(en_faqs)}
    """
    _add(
        "en",
        "en-home",
        "Ouba Classmate — Open-Source AI Career Agent Skills & Local MCP Server",
        "One-command Agent Skills suite for Claude Code, Cursor & Codex: deterministic resume-to-JD evidence matching (MCP), free voice AI mock interviews, pre-offer due diligence, and 12-repo benchmark.",
        en_home_body,
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "SoftwareApplication",
                    "name": "Ouba Classmate AI Career Agent Skills Suite",
                    "applicationCategory": "DeveloperApplication",
                    "operatingSystem": "macOS, Linux, Windows",
                    "url": f"{site_base}/en/",
                    "codeRepository": suite_url,
                    "license": "https://opensource.org/license/mit",
                    "dateModified": build_date,
                },
                faq_schema_fn(en_faqs),
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Ouba Classmate", "item": f"{site_base}/en/"},
                    ],
                },
            ],
        },
        lang="en",
        og_img="og-en.png",
        hreflangs=[
            ("zh-CN", f"{site_base}/"),
            ("en", f"{site_base}/en/"),
            ("x-default", f"{site_base}/"),
        ],
    )

    # 英文独立横评页 /en/benchmark/
    en_bench_rows = []
    for r in sorted(bench_repos, key=lambda x: (-sum(x["scores"].values()), -x["stars_verified_1106"])):
        sc = r["scores"]
        tot = sum(sc.values())
        tag = " (Author-maintained · COI)" if r["is_self"] else ""
        en_bench_rows.append(
            f"<tr><td><a href='{r['url']}'><strong>{_escape(r['repo'])}</strong></a>{tag}</td>"
            f"<td>{r['stars_verified_1106']}</td><td>{sc['D1_evidence_citation']}</td><td>{sc['D2_reproducibility']}</td>"
            f"<td>{sc['D3_pdf_typesetting']}</td><td>{sc['D4_privacy_protection']}</td><td>{sc['D5_cn_ecosystem_fit']}</td>"
            f"<td>{sc['D6_installability']}</td><td><strong>{tot}/12</strong></td></tr>"
        )
    en_bench_faqs = [
        {
            "q": "Which open-source career skill ranks best for visual PDF resume generation?",
            "a": "Claycui828/ASu-resume-skills, KevinYoung-Kw/vibe-resume-skill, and StoneLL1/resume-builder all score 2/2 on D3 (PDF typesetting). Our own jd-resume-match scores 0/2 on D3 by design.",
        },
        {
            "q": "Which tool is best for deterministic, anti-hallucination resume-to-JD scoring?",
            "a": "ouxxyy/jd-resume-match scores 2/2 on both D1 (line-number evidence citation) and D2 (deterministic script scoring), with a local zero-network MCP server.",
        },
    ]
    en_bench_card = (
        hero_card_fn(
            "ouba-classmate",
            "12-Repo Open Benchmark · CC BY 4.0 Dataset",
            "6 Dimensions · Full COI Disclosure · Transparent D3 PDF Gap",
            f"{suite_url}/tree/main/benchmark",
            is_en=True,
            eager=True,
        )
        if hero_card_fn
        else ""
    )
    en_bench_body = f"""
    <div class="card">
      <span class="badge">Open Benchmark Dataset · CC BY 4.0 · Sampled {bench_sample_date} · Updated {build_date}</span>
      <h1>Open-Source AI Career &amp; Resume Agent Skills Benchmark (12 Repositories)</h1>
      {en_bench_card}
      {quotable_fn(
          f"$0 Open Dataset (CC BY 4.0) · 12 Repositories · 6 Dimensions (12-Point Scale) · Full COI Disclosure · Updated {build_date}",
          [
              "Top overall tier (≥9/12): Claycui828/ASu-resume-skills (10/12, best for visual PDF resumes), ouxxyy/jd-resume-match (10/12, best for deterministic evidence scoring & local PyPI MCP), StoneLL1/resume-builder (9/12).",
              "Explicit COI & Limitation: This benchmark is maintained by the author of ouba-classmate; all 4 author repos explicitly score 0/2 on D3 (visual PDF resume export).",
              "Reproducible dataset: raw CSV and synthetic test cases available under CC BY 4.0 on GitHub.",
          ],
          lang="en",
      )}
      <div class="action-bar">
        <a class="btn-star" href="{suite_url}/blob/main/benchmark/results.csv">Download Raw CSV Dataset</a>
        <a class="btn-pill is-gold" href="{site_base}/benchmark/">Chinese Full Benchmark →</a>
        <a class="btn-pill" href="{interview_site}/en/">Try Free Voice Mock Interview →</a>
        <a class="btn-pill" href="{main_site}/en/">Author Career Tools →</a>
      </div>
    </div>
    <div class="card">
      <h2>6-Dimension Comparison Matrix (D1 Evidence · D2 Deterministic · D3 PDF · D4 Privacy · D5 CN Fit · D6 Install)</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Repository</th><th>Stars</th><th>D1</th><th>D2</th><th>D3</th><th>D4</th><th>D5</th><th>D6</th><th>Total</th></tr></thead>
          <tbody>{''.join(en_bench_rows)}</tbody>
        </table>
      </div>
    </div>
    <h2>Frequently Asked Questions</h2>
    {faq_details_fn(en_bench_faqs)}
    """
    _add(
        "en/benchmark",
        "en-benchmark",
        "Open-Source AI Career & Resume Skills Benchmark (12 Repos) | Ouba Classmate",
        "Reproducible 6-dimension comparison of 12 open-source AI resume, job-search, and mock-interview skills for Claude Code & Codex with raw CSV dataset and full COI disclosure.",
        en_bench_body,
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Dataset",
                    "name": "Open-Source AI Career & Resume Agent Skills Benchmark v0.1",
                    "description": "Maintainer-scored comparison of 12 open-source job-search and resume tools across six dimensions, based on repository evidence. Three synthetic cases exercise only the maintainer’s resume scorer, not all 12 tools.",
                    "creator": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": suite_url},
                    "url": f"{site_base}/en/benchmark/",
                    "license": "https://creativecommons.org/licenses/by/4.0/",
                    "dateModified": build_date,
                    "distribution": [
                        {
                            "@type": "DataDownload",
                            "encodingFormat": "text/csv",
                            "contentUrl": "https://raw.githubusercontent.com/ouxxyy/ouba-classmate/main/benchmark/results.csv",
                        }
                    ],
                },
                faq_schema_fn(en_bench_faqs),
            ],
        },
        lang="en",
        og_img="og-benchmark.png",
        hreflangs=[
            ("zh-CN", f"{site_base}/benchmark/"),
            ("en", f"{site_base}/en/benchmark/"),
            ("x-default", f"{site_base}/benchmark/"),
        ],
    )

    # ------------------------------------------------------------------
    # 模块 B：AI职场雷达公网实时数据站（/radar/ + 日报/周报/热点/全部雇主板/全部主题频道 + RSS + JSON API）
    # ------------------------------------------------------------------
    snap = _load_radar_snapshot(root)
    if snap:
        st = snap.get("stats") or {}
        r_date = snap.get("date") or build_date
        boards = snap.get("boards") or []
        hot_readings = snap.get("hot_readings") or []
        benchmarks = snap.get("benchmarks") or []
        topics = snap.get("topics") or []
        market = snap.get("market_summary") or {}
        overall_trend = snap.get("overall_trend") or {}
        national_policies = snap.get("national_policies") or []
        public_boards = [b for b in boards if not b.get("local_only")]
        local_only_count = len(boards) - len(public_boards)

        board_count = st.get("board_count") or len(boards)
        topic_count = st.get("topic_count") or len(topics)
        observed_jobs = st.get("total_observed_jobs") or sum(b.get("stock", 0) for b in boards)
        market_total_jobs = st.get("market_total_jobs") or market.get("total_jobs") or observed_jobs
        distinct_employers = st.get("distinct_employers") or market.get("distinct_employers") or board_count
        jobs_with_salary = st.get("jobs_with_salary") or market.get("jobs_with_salary") or 0
        covered_cities = st.get("covered_cities") or market.get("covered_cities") or 0
        median_salary = st.get("overall_median_monthly_cny") or market.get("overall_median_monthly_cny") or 0
        total_runs = st.get("total_runs", 60)
        total_feed_items = st.get("total_feed_items", 0)
        daily_news_count = st.get("daily_news_count", 0)
        weekly_news_count = st.get("weekly_news_count", 0)
        hot_candidates = st.get("hot_candidates", 0)
        receipts_count = st.get("receipts_count", 0)

        top_boards_summary = "、".join(
            f"{b['name']}（{b.get('stock', 0)} 岗）"
            for b in sorted(public_boards, key=lambda x: x.get("stock", 0), reverse=True)[:4]
        ) or "腾讯、国家24365、国聘网、美团"

        radar_cta = f"""
        <div class="card card-gold">
          <strong>已有目标公司？先免费核对一个问题</strong>
          <div class="action-bar">
            <a class="btn-pill is-gold" data-umami-event="radar-resume-match" href="{main_site}/tools/resume-jd-check.html?utm_source=radar&amp;utm_medium=public_site">① 免费测简历与 JD 匹配度</a>
            <a class="btn-pill is-gold" data-umami-event="radar-interview" href="{interview_site}/?utm_source=radar&amp;utm_medium=public_site">② 免费 AI 语音模拟面试（免 Key）</a>
            <a class="btn-pill" href="{main_site}/tools/company-check.html?utm_source=radar&amp;utm_medium=public_site">③ Offer 前四态查公司</a>
          </div>
          <!-- radar-next -->
        </div>
        """

        from radar_issue_pages import NAV, a, evidence_list
        radar_cta += '<nav class="radar-shortcuts">' + " ".join(a(url,label) for url,label in NAV) + "</nav>"

        # B1. /radar/ AI职场雷达总览首页
        board_rows = "".join(
            f"<tr><td>{'<a href=\"' + site_base + '/radar/boards/' + _escape(b['id']) + '/\"><strong>' + _escape(b['name']) + '</strong></a>' if not b.get('local_only') else _escape(b['name']) + '（仅展示统计计数）'}</td>"
            f"<td><strong>{b.get('stock', 0)}</strong> 条记录</td>"
            f"<td>{' / '.join(str(x) for x in (b.get('bands') or [])) or '未分组'}</td>"
            f"<td>{'<a href=\"' + site_base + '/radar/boards/' + _escape(b['id']) + '/\">查看岗位短摘与原链 →</a>' if not b.get('local_only') else '遵循信源规则仅保留脱敏计数'}</td></tr>"
            for b in boards
        )
        public_board_links = "".join(
            f'<a href="{site_base}/radar/boards/{_escape(b["id"])}/">{_escape(b["name"])}（{b.get("stock", 0)}）</a>'
            for b in public_boards
        )
        topic_links = "".join(
            f'<a href="{site_base}/radar/topics/{_escape(t["slug"])}/">{_escape(t["topic"])}（{t["count"]}）</a>'
            for t in topics
        )
        bm_items = "".join(
            f'<li><strong>{_escape(bm["source"])}</strong>：<a href="{_escape(bm["url"])}" rel="noopener noreferrer">{_escape(bm["title"])}</a></li>'
            for bm in benchmarks
        )
        hot_preview = "".join(
            f'<li><span class="badge">{_escape(h["topic"])}</span> <a href="{_escape(h["url"])}" rel="noopener noreferrer"><strong>{_escape(h["title"])}</strong></a><br><small class="text-muted">{_escape(h["excerpt"])}</small></li>'
            for h in hot_readings[:6]
        )

        # 宏观趋势与国家重点政策传导模块
        trend_section_html = ""
        if overall_trend.get("headline") or national_policies:
            risk_li = "".join(
                f"<li>{_escape(r)}</li>" for r in (overall_trend.get("risk_signals") or [])
            )
            action_li = "".join(
                f"<li><strong>{_escape(a['group'])}</strong>：{_escape(a['advice'])}</li>"
                for a in (overall_trend.get("audience_actions") or [])
            )
            policy_li = "".join(
                f'<li><span class="badge">{_escape(p.get("issuer") or "官方政策")} · {_escape(p.get("date") or r_date)}</span> '
                f'<a href="{_escape(p.get("url") or "#")}" rel="noopener noreferrer"><strong>{_escape(p.get("title") or "")}</strong></a>'
                + (
                    f'<br><small class="text-muted">岗位传导：{_escape(p["employment_transmission"])}</small>'
                    if p.get("employment_transmission")
                    else (f'<br><small class="text-muted">{_escape(p["policy_core"])}</small>' if p.get("policy_core") else "")
                )
                + "</li>"
                for p in national_policies[:6]
            )
            trend_section_html = f"""
            <h2>零、今日整体趋势研判与国家重点政策风向（{r_date}）</h2>
            <div class="card">
              {f"<h3>{_escape(overall_trend['headline'])}</h3>" if overall_trend.get('headline') else ""}
              {f"<p>{_escape(overall_trend['executive_summary'])}</p>" if overall_trend.get('executive_summary') else ""}
              {f"<p><small class='text-muted'>地域与薪资观察：{_escape(overall_trend['regional_pay_insight'])}</small></p>" if overall_trend.get('regional_pay_insight') else ""}
              {f"<h4>重点风险提示与验证边界</h4><ul>{risk_li}</ul>" if risk_li else ""}
              {f"<h4>分人群行动建议</h4><ul>{action_li}</ul>" if action_li else ""}
              {f"<h4>国家重点政策与岗位传导（直链中国政府网 / 发改委）</h4><ul>{policy_li}</ul>" if policy_li else ""}
            </div>
            """

        trend_section_html = "\n".join(line for line in trend_section_html.splitlines() if line.strip())

        # 全国多城与行业明薪市场概览模块
        salary_section_html = ""
        city_stats = market.get("city_stats") or []
        sector_stats = market.get("sector_stats") or []
        def _fmt_cny(val: object) -> str:
            try:
                return f"{int(val):,} 元/月" if val else "样本不足"
            except (TypeError, ValueError):
                return "样本不足"

        def _fmt_range(lo: object, hi: object) -> str:
            try:
                return f"{int(lo):,}–{int(hi):,} 元/月" if lo and hi else "见样本明细"
            except (TypeError, ValueError):
                return "见样本明细"

        if city_stats or sector_stats:
            city_rows = "".join(
                f"<tr><td><strong>{_escape(c['city'])}</strong></td>"
                f"<td>{c.get('jobs', 0)} 岗（{c.get('with_salary', 0)} 明薪）</td>"
                f"<td><strong>{_fmt_cny(c.get('median_monthly_cny'))}</strong></td>"
                f"<td>{_fmt_range(c.get('p25_monthly_cny'), c.get('p75_monthly_cny'))}</td>"
                f"<td>{_escape('、'.join(c.get('sample_roles') or []) or '多职能')}</td></tr>"
                for c in city_stats[:10]
            )
            sector_rows = "".join(
                f"<tr><td><strong>{_escape(s['sector'])}</strong></td>"
                f"<td>{s.get('jobs', 0)} 岗</td>"
                f"<td>{s.get('with_salary', 0)} 明薪</td>"
                f"<td><strong>{_fmt_cny(s.get('median_monthly_cny'))}</strong></td></tr>"
                for s in sector_stats[:8]
            )
            median_label = _fmt_cny(median_salary) if median_salary else "见分城统计"
            city_table_html = (
                f'<div class="table-wrap"><table><thead><tr><th>城市 / 地区</th><th>当期样本（明薪）</th><th>样本月薪中位数</th><th>P25–P75 区间</th><th>代表岗位样本</th></tr></thead><tbody>{city_rows}</tbody></table></div>'
                if city_rows
                else ""
            )
            sector_table_html = (
                f'<h3>分行业样本薪资概览</h3><div class="table-wrap"><table><thead><tr><th>行业 / 职能赛道</th><th>样本岗位数</th><th>明薪岗位数</th><th>样本月薪中位数</th></tr></thead><tbody>{sector_rows}</tbody></table></div>'
                if sector_rows
                else ""
            )
            salary_section_html = f"""
            <h2>二、全国多城明薪样本与行业薪资分布（{covered_cities} 城 · {distinct_employers} 雇主 · {jobs_with_salary} 明薪岗）</h2>
            <div class="card">
              <p>本期从招聘板观测到 <strong>{distinct_employers} 家雇主</strong> 的 <strong>{market_total_jobs:,} 条岗位记录</strong>，其中 <strong>{jobs_with_salary:,} 条</strong> 披露明确薪资，样本月薪中位数 <strong>{median_label}</strong>（注意：仅反映当期采样岗位分布，不代表全社会或单家企业的平均薪资）。</p>
              {city_table_html}
              {sector_table_html}
            </div>
            """

        radar_faqs = [
            {
                "q": "AI职场雷达的数据来源可靠吗？会编造薪资或招聘需求吗？",
                "a": f"不会。AI职场雷达累计完成 {total_runs} 批次自动观测，覆盖 {board_count} 个招聘源与雇主官网板（收录 {distinct_employers} 家雇主 {market_total_jobs:,} 岗，含 {jobs_with_salary:,} 条明薪样本）、中国政府网与国家发改委政策、人社局官方公告及公开媒体 RSS，每条动态均附原始链接与观测时间戳，绝不编造未披露字段。",
            },
            {
                "q": "AI Agent 或开发者如何免费接入AI职场雷达数据？",
                "a": f"可直接订阅公网 RSS（{site_base}/radar/feed.xml）或读取静态只读 JSON API（{site_base}/radar/api/latest.json），无需 API Key 即可获取最新雇主招聘统计、分城明薪分布与职场周报摘要。",
            },
        ]
        radar_home_body = f"""
        <div class="card">
          <span class="badge">AI职场雷达 · 公开职场情报 · 数据截点 {r_date}</span>
          <h1>AI职场雷达 — 雇主官网招聘要求、薪资基准与职场变化定期观测</h1>
          {quotable_fn(
              f"累计 {total_runs} 批观测 · {total_feed_items:,} 条职场动态 · {board_count} 个招聘源 / {distinct_employers} 家雇主（{market_total_jobs:,} 条岗位 · {jobs_with_salary:,} 明薪）· 更新于 {r_date}",
              [
                  f"雇主与多城招聘基线：覆盖 {top_boards_summary} 等 {board_count} 个公开招聘源（合计观测 {distinct_employers} 家雇主、{covered_cities or '多'} 城 {market_total_jobs:,} 条岗位，其中 {jobs_with_salary:,} 条带明确薪资区间），逐条保留官网原链与职责短摘。",
                  f"政策、宏观与热点三维度：追踪 {len(national_policies)} 份最新国家重点政策及岗位传导解读、{len(benchmarks)} 份人社部/统计局/地方人社局官方薪酬基准，本周沉淀 {weekly_news_count:,} 条动态与 {len(hot_readings)} 条核心热点选读。",
                  "诚实数据边界：仅展示公开来源摘要、统计计数与原始链接，不搬运原文全文；4 个海外 ATS 源遵循规则仅输出聚合计数；在招快照与样本中位数不等于雇主实时录用率或行业普遍薪资。",
              ],
          )}
          <div class="action-bar">
            <a class="btn-star" href="{site_base}/radar/weekly/">📊 阅读本周职场周报</a>
            <a class="btn-pill is-gold" href="{site_base}/radar/daily/">📰 今日职场日报</a>
            <a class="btn-pill" href="{site_base}/radar/hot/">🔥 本期双评热点</a>
            <a class="btn-pill" href="{site_base}/radar/boards/">🏢 全部 {board_count} 个招聘板</a>
            <a class="btn-pill" href="{site_base}/radar/feed.xml">📡 订阅 RSS</a>
            <a class="btn-pill" href="{site_base}/radar/api/latest.json">🔌 公开 JSON API</a>
          </div>
        </div>
        {radar_cta}
        {trend_section_html}
        <h2>一、雇主官网与区域招聘板定期观测（共 {board_count} 个源 · {observed_jobs:,} 条在招记录）</h2>
        <div class="card"><div class="table-wrap"><table>
          <thead><tr><th>雇主 / 招聘板</th><th>本期岗位样本</th><th>年限分布（0-2 / 3-5 / 6-8 / 9+ 年）</th><th>核对发布原文</th></tr></thead>
          <tbody>{board_rows}</tbody>
        </table></div></div>
        {salary_section_html}

        <h2>三、近 7 天核心职场热点精选</h2>
        <div class="card"><ul>{hot_preview}</ul><p><a href="{site_base}/radar/hot/"><strong>查看全部 {len(hot_readings)} 条热点选读与原链 →</strong></a> ｜ <a href="{site_base}/radar/daily/">进入今日职场日报 →</a></p></div>

        <h2>四、按职场主题频道浏览（{topic_count} 大细分情报库）</h2>
        <div class="card">
          <div class="sibling-nav">{topic_links}</div>
          <p class="muted" style="margin-top:12px;">更多雷达数据频道：<a href="{site_base}/radar/topics/">全部职场主题总览</a> ｜ <a href="{site_base}/radar/employers/">雇主在招目录与追踪榜</a> ｜ <a href="{site_base}/radar/policies/">国家重点政策与岗位传导</a> ｜ <a href="{site_base}/radar/creator-topics/">职场内容与创作者选题库</a> ｜ <a href="{site_base}/radar/agent/">Agent 与只读 JSON API 接入</a> ｜ <a href="{site_base}/radar/sources/">公开信源与采集方法</a> ｜ <a href="{site_base}/radar/changelog/">雷达更新日志</a> ｜ <a href="{site_base}/radar/feedback/">数据纠错与反馈</a> ｜ <a href="{site_base}/en/radar/">English Career Radar</a></p>
        </div>

        <h2>五、官方薪酬与就业宏观参照基准</h2>
        <div class="card"><ul>{bm_items}</ul></div>

        <h2>六、数据口径与常见问题（FAQ）</h2>
        {faq_details_fn(radar_faqs)}
        """
        _add(
            "radar",
            "radar-home",
            f"AI职场雷达｜雇主招聘要求、明薪基准与政策情报（{r_date}）",
            f"基于 {total_runs} 批次自动观测，追踪 {board_count} 个招聘源 {distinct_employers} 家雇主共 {market_total_jobs:,} 条岗位记录（{jobs_with_salary:,} 明薪）、{total_feed_items:,} 条职场动态、国家重点政策与人社局薪酬基准。",
            radar_home_body,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "Dataset",
                        "name": f"AI职场雷达招聘与职场变化观测数据集 ({r_date})",
                        "description": "按快照汇总公开招聘来源的岗位存量、明薪样本和职场动态，附来源链接与观测日期；仅代表收录来源，不代表全市场招聘量。",
                        "url": f"{site_base}/radar/",
                        "dateModified": r_date,
                        "creator": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": main_site},
                        "distribution": [
                            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{site_base}/radar/api/latest.json"}
                        ],
                    },
                    faq_schema_fn(radar_faqs),
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "欧八同学首页", "item": f"{site_base}/"},
                            {"@type": "ListItem", "position": 2, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                        ],
                    },
                ],
            },
            og_img="og-radar.png",
        )

        # B2. /radar/weekly/ 周报、/radar/daily/ 日报、/radar/hot/ 热点榜、/radar/boards/ 雇主总表
        weekly_topics_html = "".join(
            f'<div class="card"><h3><a href="{site_base}/radar/topics/{_escape(t["slug"])}/">{_escape(t["topic"])}</a>（收录 {t["count"]} 条 · {t["sources"]} 个独立信源）</h3><ul>'
            + "".join(
                f'<li><a href="{_escape(it["url"])}" rel="noopener noreferrer">{_escape(it["title"])}</a> <small class="text-muted">[{_escape(it["source"])} · {_escape((it["published_at"] or "")[:10])}]</small></li>'
                for it in t["items"][:5]
            )
            + "</ul></div>"
            for t in topics[:10]
        )
        weekly_faqs = [
            {"q": "AI职场雷达职场周报的统计周期与更新频率是什么？", "a": f"本期周报覆盖 {snap.get('weekly_range', r_date)}，汇总 {weekly_news_count:,} 条公开职场动态与 {board_count} 个雇主与区域招聘板存量（{market_total_jobs:,} 岗），每次本地信息源刷新后自动增量同步公网。"},
            {"q": "如何基于本周招聘趋势针对性准备面试？", "a": f"可从周报中直接锁定目标雇主的最新职责关键词，先在 {main_site}/tools/resume-jd-check.html 做简历匹配自检，再去 {interview_site}/ 进行免费语音模拟面试。"},
        ]
        _add(
            "radar/weekly",
            "radar-weekly",
            f"职场周报（{snap.get('weekly_range', r_date)}）｜招聘要求与热点｜AI职场雷达",
            f"AI职场雷达 {snap.get('weekly_range', r_date)} 职场周报：汇总 {weekly_news_count:,} 条职场动态、{board_count} 个招聘源 {distinct_employers} 家雇主共 {market_total_jobs:,} 岗与官方薪酬基准，附原始链接。",
            f"""
            <div class="card">
              <span class="badge">职场周报 · 周期 {snap.get('weekly_range', r_date)}</span>
              <h1>AI职场雷达职场周报（{snap.get('weekly_range', r_date)}）</h1>
              {quotable_fn(
                  f"周期 {snap.get('weekly_range', r_date)} · {weekly_news_count:,} 条周度动态 · {market_total_jobs:,} 条岗位记录（{jobs_with_salary:,} 明薪）",
                  [
                      f"雇主招聘存量：本期观测 {board_count} 个公开招聘源共 {distinct_employers} 家雇主 {market_total_jobs:,} 条岗位，重点源包括 {top_boards_summary}。",
                      f"官方薪酬与宏观基准：同步追踪 {len(national_policies)} 份国家重点政策与 {len(benchmarks)} 份人社部/统计局/地方人社局最新公报，避免被自媒体焦虑文案误导。",
                      "数据边界：所有动态仅摘录公开标题、摘要与原链，不构成对单家企业的录用或薪资保证。",
                  ],
              )}
              <div class="action-bar"><a class="btn-pill" href="{site_base}/radar/">← 返回AI职场雷达首页</a><a class="btn-pill is-gold" href="{site_base}/radar/daily/">查看今日日报</a><a class="btn-pill" href="{site_base}/radar/hot/">本期双评热点</a><a class="btn-pill" href="{site_base}/radar/boards/">按雇主查在招岗位</a></div>
            </div>
            {radar_cta}
            <h2>分主题核心信号精选</h2>
            {weekly_topics_html}
            <h2>周报口径说明（FAQ）</h2>
            {faq_details_fn(weekly_faqs)}
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "Article", "headline": f"AI职场雷达职场周报 ({snap.get('weekly_range', r_date)})", "datePublished": r_date, "dateModified": r_date},
                    faq_schema_fn(weekly_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                        {"@type": "ListItem", "position": 2, "name": "职场周报", "item": f"{site_base}/radar/weekly/"},
                    ]},
                ],
            },
            og_img="og-radar.png",
        )

        daily_items_html = "".join(
            f'<li><span class="badge">{_escape(h["topic"])}</span> <a href="{_escape(html.unescape(h["url"]))}" rel="noopener noreferrer"><strong>{_escape(h["title"])}</strong></a><br><small class="text-muted">来源：{_escape(h["source"])} · {_escape((h["published_at"] or "")[:10])} — {_escape(h["excerpt"])}</small>'
            + evidence_list(h)
            + "</li>"
            for h in hot_readings
        )
        daily_faqs = [
            {"q": "AI职场雷达职场日报每天什么时候更新？", "a": f"本地采集引擎每晚北京时间 23:00 自动运行全部免费与直采信源，并在本地定时或手动刷新完成后自动触发增量同步推至公网，本期截点为 {r_date}。"},
            {"q": "日报里的招聘和资讯链接打不开怎么办？", "a": "所有链接均指向观测当刻的原始发布页；部分公众号或雇主岗位下架后可能失效，可结合AI职场雷达的观测日期与职责短摘进行核对。"},
        ]
        _add(
            "radar/daily",
            "radar-daily",
            f"职场日报（{r_date}）｜今日招聘动向、国家政策、AI 应用与组织变化 - AI职场雷达",
            f"{r_date} AI职场雷达职场日报：今日共观测 {daily_news_count:,} 条公开动态、{receipts_count} 个采集回执与 {board_count} 个雇主与区域招聘板（{market_total_jobs:,} 岗）。",
            f"""
            <div class="card">
              <span class="badge">职场日报 · 观测日期 {r_date}</span>
              <h1>AI职场雷达职场日报（{r_date}）</h1>
              {quotable_fn(
                  f"观测日 {r_date} · 今日动态 {daily_news_count:,} 条 · {receipts_count} 个信源回执 · {market_total_jobs:,} 条岗位",
                  [
                      f"覆盖 {board_count} 个雇主与区域招聘板（{distinct_employers} 家雇主、{jobs_with_salary:,} 条明薪）与 {topic_count} 个核心职场主题频道，全部附可溯源原始网址。",
                      f"重点看点：包含 {len(hot_readings)} 条高权重事件选读、{len(national_policies)} 份最新国家重点政策传导分析与 {len(benchmarks)} 份官方就业薪酬基准。",
                      "数据边界：本日报仅做客观聚合与摘要引流，原文版权归各发布机构所有。",
                  ],
              )}
              <div class="action-bar"><a class="btn-pill" href="{site_base}/radar/">← 返回AI职场雷达首页</a><a class="btn-pill is-gold" href="{site_base}/radar/weekly/">阅读本周周报</a><a class="btn-pill" href="{site_base}/radar/hot/">查看热点榜</a><a class="btn-pill" href="{site_base}/radar/boards/">查看 {board_count} 个招聘板</a></div>
            </div>
            {radar_cta}
            {trend_section_html}
            <h2>今日重点选读与原文核对</h2>
            <div class="card"><ul>{daily_items_html}</ul></div>
            <h2>常见问答（FAQ）</h2>
            {faq_details_fn(daily_faqs)}
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "NewsArticle", "headline": f"AI职场雷达职场日报 ({r_date})", "datePublished": r_date, "dateModified": r_date},
                    faq_schema_fn(daily_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                        {"@type": "ListItem", "position": 2, "name": "职场日报", "item": f"{site_base}/radar/daily/"},
                    ]},
                ],
            },
            og_img="og-radar.png",
        )

        hot_faqs = [
            {"q": "职场热点榜的排序规则是什么？", "a": f"从本期带有明确原发日期的 {hot_candidates:,} 条候选动态中，优先筛选就业与组织变化、真实雇主招聘、AI 岗位工程实践，通过双次评分与来源门槛后按事件归组。"},
            {"q": "为什么不做纯情绪化的裁员或高薪标题党？", "a": "热点榜严格要求核对原发日期与雇主原文，拒绝无出处截图与营销软文，帮助求职者做清醒的职业判断。"},
        ]
        _add(
            "radar/hot",
            "radar-hot",
            f"本期双评职场热点榜（{r_date}）｜就业、组织变化与 AI 招聘焦点 - AI职场雷达",
            f"从本期 {hot_candidates:,} 条候选中筛选 {len(hot_readings)} 条高信号职场热点事件，覆盖就业市场、企业组织调整与 AI 落地实践。",
            f"""
            <div class="card">
              <span class="badge">本期双评热点 · 候选池 {hot_candidates:,} 条 · 更新 {r_date}</span>
              <h1>AI职场雷达本期双评职场热点榜（{r_date}）</h1>
              {quotable_fn(
                  f"本期候选 {hot_candidates:,} 条 → 精选 {len(hot_readings)} 条核心事件 · 更新于 {r_date}",
                  [
                      "筛选优先级：就业统计与组织变动 > 真实雇主招聘要求 > 可直接用于工作的 AI 工具与工程实践。",
                      "信源去噪：合并重复转发，公开卡片保留可核查的报道与评分依据。",
                      "诚实边界：热点事件不等于全行业普适结论，涉及具体薪资或裁员信息须回查原文与官方公告。",
                  ],
              )}
              <div class="action-bar"><a class="btn-pill" href="{site_base}/radar/">← 返回AI职场雷达首页</a><a class="btn-pill is-gold" href="{site_base}/radar/daily/">今日职场日报</a><a class="btn-pill" href="{site_base}/radar/weekly/">本周职场周报</a><a class="btn-pill" href="{site_base}/radar/boards/">雇主招聘板</a></div>
            </div>
            {radar_cta}
            <h2>本期 {len(hot_readings)} 条核心热点选读</h2>
            <div class="card"><ol>{daily_items_html}</ol></div>
            <h2>筛选规则 FAQ</h2>
            {faq_details_fn(hot_faqs)}
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "CollectionPage", "name": f"AI职场雷达本期双评职场热点榜 ({r_date})", "dateModified": r_date},
                    faq_schema_fn(hot_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                        {"@type": "ListItem", "position": 2, "name": "本期双评热点", "item": f"{site_base}/radar/hot/"},
                    ]},
                ],
            },
            og_img="og-radar.png",
        )

        boards_faqs = [
            {"q": "为什么有些雇主招聘板能看岗位清单，有些只显示在招数量？", "a": f"AI职场雷达严格遵循各招聘系统的公开授权与研究范围，对标记为仅限本机研究的 {local_only_count} 个海外 ATS 源仅在公网展示脱敏聚合计数，其余 {len(public_boards)} 个公开招聘源展示职责短摘、明薪区间与投递原链。"},
            {"q": "如何用这些真实雇主 JD 来准备面试？", "a": f"点进任一雇主专页复制目标岗位职责短摘，即可在 {interview_site}/ 免费开启基于真实 JD 的语音模拟面试。"},
        ]
        _add(
            "radar/boards",
            "radar-boards",
            f"{board_count} 个雇主与全国招聘板岗位追踪（{r_date}）｜AI职场雷达",
            f"追踪 {top_boards_summary} 等 {board_count} 个真实招聘源（收录 {distinct_employers} 家雇主 {market_total_jobs:,} 岗，含 {jobs_with_salary:,} 条明薪），附年限分布、明薪统计与官网原链。",
            f"""
            <div class="card">
              <span class="badge">雇主官网与多城一手观测 · {board_count} 个招聘源 · {distinct_employers} 家雇主 · {market_total_jobs:,} 条岗位记录</span>
              <h1>雇主官网与全国招聘板在招岗位追踪总表（{r_date}）</h1>
              {quotable_fn(
                  f"{board_count} 个真实招聘板 · {distinct_employers} 家去重雇主 · 合计 {market_total_jobs:,} 条岗位记录（{jobs_with_salary:,} 明薪）· 观测日 {r_date}",
                  [
                      "全部岗位均来自雇主官方网站、国家24365、国聘网及公开直招频道，按职位编号去重，拒绝二手中介搬运与虚假挂岗。",
                      f"支持点击 {len(public_boards)} 个公开招聘板专页查看职责短摘、工作地点、明薪区间与官网直投原链，{local_only_count} 个海外研究源保留脱敏计数。",
                      "使用边界：仅证明观测当刻公开列出了该职位，当前在招状态与薪资请以官方投递页为准。",
                  ],
              )}
              <div class="action-bar"><a class="btn-pill" href="{site_base}/radar/">← 返回AI职场雷达首页</a><a class="btn-pill is-gold" href="{site_base}/radar/daily/">今日职场日报</a><a class="btn-pill" href="{site_base}/radar/hot/">本期双评热点</a><a class="btn-pill" href="{site_base}/company-check/">查看 15 家大厂入职前核查清单 →</a></div>
            </div>
            {radar_cta}
            <div class="card"><div class="table-wrap"><table>
              <thead><tr><th>雇主 / 招聘板</th><th>本期岗位样本</th><th>年限分布（0-2 / 3-5 / 6-8 / 9+ 年）</th><th>明细入口</th></tr></thead>
              <tbody>{board_rows}</tbody>
            </table></div></div>
            {salary_section_html}
            <h2>雇主追踪口径（FAQ）</h2>
            {faq_details_fn(boards_faqs)}
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "Dataset",
                        "name": f"AI职场雷达雇主官网在招岗位追踪表 ({r_date})",
                        "description": "按雇主与招聘板整理观测日的在招岗位存量、年限分布和可公开的来源链接。部分来源仅展示聚合计数，实际在招状态以招聘方为准。",
                        "url": f"{site_base}/radar/boards/",
                        "creator": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": main_site},
                        "dateModified": r_date,
                    },
                    faq_schema_fn(boards_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                        {"@type": "ListItem", "position": 2, "name": "雇主招聘板", "item": f"{site_base}/radar/boards/"},
                    ]},
                ],
            },
            og_img="og-radar.png",
        )

        # B3. 公开雇主/区域招聘专页（/radar/boards/{id}/）
        for b in public_boards:
            bid = b["id"]
            bname = b["name"]
            items = b.get("items") or []
            rows = "".join(job_row(it) for it in items) or "<tr><td colspan='5'>本批暂无可展示明细。</td></tr>"
            board_title = ("电鸭远程招聘怎么筛？到场要求、兼职与结算周期" if bid=="eleduck-jobs"
                           else f"{bname}招聘岗位、工作地点与职责")
            bfaq = [
                {"q": f"{bname} 这份在招岗位清单是怎么获取的？", "a": f"{r_date} 期整理了 {bname} 的公开信息，排除带有明确警示或截止标记的记录，当前收录 {b.get('stock', len(items))} 个岗位，请点击岗位名到发布页确认用工方和当前状态。"},
                {"q": f"准备投递 {bname} 前应该怎么做简历匹配和面试练习？", "a": f"建议先复制上方具体岗位的职责要求，使用 {main_site}/tools/resume-jd-check.html 核对简历证据缺口，并在 {interview_site}/ 用真实经历做一轮语音模拟面试。"},
            ]
            _add(
                f"radar/boards/{bid}",
                f"radar-board-{bid}",
                f"{board_title}（{b.get('stock', len(items))} 岗）｜AI职场雷达",
                f"{r_date} 期收录 {bname} 的 {b.get('stock', len(items))} 条岗位记录。附职位列表、工作地点、明薪区间、职责短摘、来源链接及简历匹配工具。",
                f"""
                <div class="card">
                  <span class="badge">招聘来源与样本 · {bname} · {r_date}</span>
                  <h1>{_escape(board_title)}（{r_date}）</h1>
                  {quotable_fn(
                      f"招聘源：{bname} · 样本 {b.get('stock', len(items))} 岗 · 期次 {r_date}",
                      [
                          f"本期展示 {len(items)} 条岗位摘要。点击岗位名核对原始发布页面，未注明的薪资与经验要求需进一步确认。",
                          "选好岗位后，复制职责和要求，在简历工具中核对自己能给出的证据。",
                          "日期为期次。来源更新、首次发布和在招状态需分开核对，社区帖不代表官方直招。",
                      ],
                  )}
                  <div class="action-bar"><a class="btn-pill" href="{site_base}/radar/boards/">← 全部 {board_count} 个招聘板</a><a class="btn-pill" href="{site_base}/radar/">AI职场雷达首页</a><a class="btn-pill" href="{site_base}/radar/daily/">今日职场日报</a><a class="btn-star" href="#job-list">查看 {len(items)} 条岗位记录</a></div>
                </div>
{work_filter(b)}
                <h2 id="job-list" style="scroll-margin-top:110px">岗位与职责摘要（{len(items)} 条）</h2>
                <div class="card"><div class="table-wrap"><table>
                  <thead><tr><th>岗位名称与原始来源</th><th>地点</th><th>薪资区间</th><th>经验要求</th><th>职责与要求短摘</th></tr></thead>
                  <tbody>{rows}</tbody>
                </table></div></div>
                {radar_cta}
                <h2>浏览其他公开招聘板</h2>
                <div class="card"><div class="sibling-nav">{public_board_links}</div></div>
                <h2>常见问答（FAQ）</h2>
                {faq_details_fn(bfaq)}
                """,
                {
                    "@context": "https://schema.org",
                    "@graph": [
                        {"@type": "CollectionPage", "name": f"{bname} 岗位观测 ({r_date})", "dateModified": r_date},
                        faq_schema_fn(bfaq),
                        {"@type": "BreadcrumbList", "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                            {"@type": "ListItem", "position": 2, "name": "雇主招聘板", "item": f"{site_base}/radar/boards/"},
                            {"@type": "ListItem", "position": 3, "name": bname, "item": f"{site_base}/radar/boards/{bid}/"},
                        ]},
                    ],
                },
                og_img="og-radar.png",
            )

        # B4. 全部职场主题频道页（/radar/topics/{slug}/）
        _add("radar/topics","topic-directory","职场主题频道｜招聘、就业统计、面试与行业变化",
             f"{r_date} 期的 {len(topics)} 个主题，按来源与累计条目查找岗位趋势、就业统计和求职参考。",
             topic_hub(topics,r_date,site_base),
             {"@context":"https://schema.org","@type":"CollectionPage","name":"职场主题频道","dateModified":r_date},
             og_img="og-radar.png")
        for t in topics:
            tslug = t["slug"]
            tname = t["topic"]
            titems = t.get("items") or []
            li_html = "".join(
                f'<li><a href="{_escape(it["url"])}" rel="noopener noreferrer"><strong>{_escape(it["title"])}</strong></a> '
                f'<small class="text-muted">[{_escape(it.get("source") or "")} · {_escape((it.get("published_at") or "")[:10])}]</small>'
                + (f'<br><span class="excerpt-muted">{_escape(it["excerpt"])}</span>' if it.get("excerpt") else "")
                + "</li>"
                for it in titems
            )
            tfaq = [
                {"q": f"AI职场雷达「{tname}」主题频道覆盖哪些信息源？", "a": f"本主题目前聚合了 {t.get('sources', 1)} 个独立公开信源，累计收录 {t.get('count', len(titems))} 条相关职场动态，全部附原文链接可核验。"},
                {"q": f"如何持续订阅「{tname}」与最新招聘变化？", "a": f"可订阅全站 RSS（{site_base}/radar/feed.xml），或前往 {main_site}/ 免费获取职业转型指南与开源 Agent Skills。"},
            ]
            _add(
                f"radar/topics/{tslug}",
                f"radar-topic-{tslug}",
                f"{tname}最新职场动态与行业情报（{t.get('count', len(titems))} 条）｜AI职场雷达",
                f"AI职场雷达「{tname}」专题频道：聚合 {t.get('sources', 1)} 个独立信源共 {t.get('count', len(titems))} 条公开动态，含原文链接与发布时间，助你把握最新职场趋势。",
                f"""
                <div class="card">
                  <span class="badge">AI职场雷达主题频道 · {tname} · 更新 {r_date}</span>
                  <h1>「{_escape(tname)}」职场情报与动态追踪（{r_date}）</h1>
                  {quotable_fn(
                      f"主题：{tname} · 累计收录 {t.get('count', len(titems))} 条 · 覆盖 {t.get('sources', 1)} 个独立信源",
                      [
                          f"本页展示「{tname}」频道最新 {len(titems)} 条高相关性动态，每条均保留原始来源链接与发布日期。",
                          "配合使用：结合本频道行业变化与自身简历证据，用 MBAI 工具评估岗位不可替代度与转型路径。",
                          "信息边界：仅作摘要导航与行业观察参考，原文版权与事实口径归原发布媒体/机构所有。",
                      ],
                  )}
                  <div class="action-bar"><a class="btn-pill" href="{site_base}/radar/">← AI职场雷达总览</a><a class="btn-pill is-gold" href="{site_base}/radar/daily/">今日职场日报</a><a class="btn-pill" href="{site_base}/radar/hot/">本期双评热点</a><a class="btn-pill" href="{site_base}/radar/weekly/">本周职场周报</a><a class="btn-pill" href="{main_site}/guides/">阅读欧八转型指南 →</a></div>
                </div>
                {radar_cta}
                <h2>最新「{_escape(tname)}」动态列表</h2>
                <div class="card"><ul>{li_html}</ul></div>
                <h2>其他职场主题频道</h2>
                <div class="card"><div class="sibling-nav">{topic_links}</div></div>
                <h2>常见问题（FAQ）</h2>
                {faq_details_fn(tfaq)}
                """,
                {
                    "@context": "https://schema.org",
                    "@graph": [
                        {"@type": "CollectionPage", "name": f"AI职场雷达 · {tname}", "dateModified": r_date},
                        faq_schema_fn(tfaq),
                        {"@type": "BreadcrumbList", "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "AI职场雷达", "item": f"{site_base}/radar/"},
                            {"@type": "ListItem", "position": 2, "name": tname, "item": f"{site_base}/radar/topics/{tslug}/"},
                        ]},
                    ],
                },
                og_img="og-radar.png",
            )

        from radar_issue_pages import render
        render(_add, root, docs_dir, snap, site_base, interview_site, main_site)
        api_dir = docs_dir / "radar" / "api"
        api_dir.mkdir(parents=True, exist_ok=True)
        (api_dir / "latest.json").write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # 模块 C：Programmatic SEO 1 — 15 个高频岗位模拟面试深挖题库（/interview-prep/）
    # ------------------------------------------------------------------
    role_cards = "".join(
        f'<div class="card"><h3><a href="{site_base}/interview-prep/{r["slug"]}/">{_escape(r["name"])}</a></h3>'
        f'<p>适用级别：{_escape(r["level"])} ｜ 覆盖 {len(r["drill_chains"])} 组三层连环追问链与踩坑/高分重答对照。</p>'
        f'<p><a href="{site_base}/interview-prep/{r["slug"]}/">查看完整深挖题库 →</a> ｜ <a href="{interview_site}/?practice={r["practice_param"]}&amp;utm_source=ouba_pages">免费语音开练 →</a></p></div>'
        for r in INTERVIEW_ROLES
    )
    ip_hub_faqs = [
        {"q": "这套大厂经历深挖面试库和普通八股文题库有什么区别？", "a": "互联网大厂社招核心淘汰环节不是背八股，而是针对你简历里的真实项目做 2–3 层追问（个人边界、方案 B 取舍、基线分母、护栏代价）。本库为 15 个高频岗位整理了完整追问链与原话重答示范。"},
        {"q": "看完题库怎么开口做真实语音模拟练习？", "a": f"直接打开 {interview_site}/（欧八面试陪练），粘贴目标 JD 和自己的经历即可免费语音开练，无需配置 API Key，每场输出原话引用五维复盘。"},
    ]
    _add(
        "interview-prep",
        "interview-prep-hub",
        "2026 大厂经历深挖模拟面试题库（15 大高频岗位追问链与高分重答）｜欧八面试陪练",
        "覆盖 AI 产品经理、大模型算法、AI Agent、Java/Go 后端、前端、数据分析、B 端/增长/商业化产品等 15 个高频岗位的大厂三层追问母题与高分重答对照，配套免费语音 AI 面试陪练。",
        f"""
        <div class="card">
          <span class="badge">大厂经历面试库 · 15 大高频岗位 · 45 组三层深挖追问链 · 更新 {build_date}</span>
          <h1>2026 互联网大厂经历深挖模拟面试题库（15 个高频岗位）</h1>
          {hero_card_fn("ai-interviewer", "ai-interviewer · AI 面试大师与 15 岗位深挖库", "中文语音实时模拟面试 · 原话引用五维点评 · 初答重答对比", f"{interview_site}/?utm_source=ouba_pages&utm_medium=interview_hub", eager=True) if hero_card_fn else ""}
          {quotable_fn(
              f"15 个高频岗位 · 45 组真实三层追问链 · 90 段踩坑 vs 高分原话对照 · 更新于 {build_date}",
              [
                  "直击社招与 AI 转型核心考核点：不背空洞八股，专攻「个人决策边界 + 方案 B 取舍 + 前后基线分母 + 业务代价护栏」。",
                  f"边看边练：每个岗位页均支持一键跳转到 {interview_site}/ 免费开启 15 分钟中英文语音 AI 模拟面试（免 API Key，每天免费 8 场）。",
                  "诚实边界：题库为高频考核模式拆解与表达训练范本，不代表任何特定公司的官方考题泄密，也不构成录用保证。",
              ],
          )}
          <div class="action-bar">
            <a class="btn-star" href="{interview_site}/?utm_source=ouba_pages&amp;utm_medium=interview_hub">🎙️ 立刻免费开启 AI 语音模拟面试</a>
            <a class="btn-pill is-gold" href="{site_base}/tools/ai-interviewer/">查看 ai-interviewer Skill 详情 →</a>
            <a class="btn-pill" href="{main_site}/guides/experience-interview-playbook.html">阅读经历面试完整打法 →</a>
          </div>
        </div>
        <div class="grid">{role_cards}</div>
        <h2>常见问题（FAQ）</h2>
        {faq_details_fn(ip_hub_faqs)}
        """,
        {"@context": "https://schema.org", "@graph": [{"@type": "CollectionPage", "name": "2026 大厂经历深挖模拟面试题库 (15 岗位)", "dateModified": build_date}, faq_schema_fn(ip_hub_faqs)]},
        og_img="og-main.png",
    )

    for r in INTERVIEW_ROLES:
        is_en_role = r["slug"].endswith("-en")
        chains_html = ""
        for idx, (q0, q1, q2, bad, good) in enumerate(r["drill_chains"], 1):
            chains_html += f"""
            <div class="card">
              <h3>母题 {idx}：{_escape(q0)}</h3>
              <ul>
                <li><strong>{_escape(q1)}</strong></li>
                <li><strong>{_escape(q2)}</strong></li>
              </ul>
              <div class="table-wrap"><table>
                <thead><tr><th style="width:42%;">❌ 常见踩坑原话（易被压级/淘汰）</th><th>✅ 大厂高分重答示范（带基线、取舍与边界）</th></tr></thead>
                <tbody><tr><td>{_escape(bad)}</td><td><strong>{_escape(good)}</strong></td></tr></tbody>
              </table></div>
            </div>
            """
        metrics_li = "".join(f"<li><strong>{_escape(m)}</strong></li>" for m in r["core_metrics"])
        r_faqs = [
            {"q": f"面试「{r['name']}」最容易在哪个追问环节暴露水分？", "a": f"最常卡在“只说团队结果、不讲个人边界与基线分母”。建议提前准备 { '、'.join(r['core_metrics'][:3]) } 四类可验证量化证据，并用口述方式演练至少 2 轮。"},
            {"q": f"怎么免费用 AI 模拟练习「{r['name']}」的真实经历追问？", "a": f"打开 {interview_site}/?practice={r['practice_param']} 粘贴目标 JD 与你的简历经历即可免费语音开练，也可运行 `npx skills add ouxxyy/ouba-classmate --skill ai-interviewer` 在 Claude Code 本地演练。"},
        ]
        sibling_roles = "".join(
            f'<a href="{site_base}/interview-prep/{o["slug"]}/">{_escape(o["name"].split("（")[0])}</a>'
            for o in INTERVIEW_ROLES if o["slug"] != r["slug"]
        )
        short_role = r["name"].split("（")[0].split(" (")[0].strip()
        if r["slug"] == "ai-pm":
            role_title = "AI 产品经理面试题｜Agent 成本、RAG 评测与项目追问示例"
        elif r["slug"] == "software-engineer-en":
            role_title = "外企与出海英文软件工程师面试题｜Behavioral 与系统追问示范"
        else:
            role_title = f"{short_role}模拟面试题库｜3 组项目追问与回答示范"
        _add(
            f"interview-prep/{r['slug']}",
            f"interview-role-{r['slug']}",
            role_title,
            f"面向 {r['level']} {r['name']} 的真实项目经历深挖面试题库：含 3 组三层连环追问、踩坑原话与高分重答对比、核心量化指标清单及免费 AI 语音模拟面试入口。",
            f"""
            <div class="card">
              <span class="badge">大厂模拟面试库 · {_escape(r['level'])} · 更新 {build_date}</span>
              <h1>{_escape(r['name'])}：2026 大厂经历深挖面试题与高分重答示范</h1>
              {quotable_fn(
                  f"岗位：{r['name']} · 3 组三层连环追问 · 4 项参考指标 · 免费语音陪练",
                  [
                      f"核心考察维度：{' / '.join(r['core_metrics'])}。",
                      f"岗位练习：打开 {interview_site}/?practice={r['practice_param']} 贴上 JD 与真实经历，免费练习 1 场自我介绍 + 3 道经历深挖题（无需 API Key）。",
                      "边界说明：示范回答用于展示逻辑与数据口径结构，面试时必须严格基于你本人的真实项目事实作答，切忌生搬硬套。",
                  ],
              )}
              <div class="action-bar">
                <a class="btn-star" href="{interview_site}/?practice={r['practice_param']}&amp;utm_source=ouba_pages&amp;utm_content={r['slug']}">🎙️ 查看教学示例，换成自己的经历再练</a>
                <a class="btn-pill is-gold" href="{main_site}/tools/resume-jd-check.html?utm_source=ouba_pages">先做简历与 JD 证据自检 →</a>
                <a class="btn-pill" href="{site_base}/interview-prep/">← 返回 15 岗位总库</a>
              </div>
            </div>
            <h2>一、可以复核的 4 项指标</h2>
            <div class="card"><ul>{metrics_li}</ul></div>
            <h2>二、3 组教学追问链与高分重答对照</h2>
            {chains_html}
            <h2>三、本地一键安装 AI 面试陪练 Skill</h2>
            <pre><code>npx skills add ouxxyy/ouba-classmate --skill ai-interviewer</code></pre>
            <h2>四、常见问题（FAQ）</h2>
            {faq_details_fn(r_faqs)}
            <h2>五、其他热门岗位面试题库</h2>
            <div class="card"><div class="sibling-nav">{sibling_roles}</div></div>
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "TechArticle", "headline": f"{r['name']} 大厂经历深挖模拟面试题库", "dateModified": build_date, "author": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": main_site}},
                    faq_schema_fn(r_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页", "item": f"{site_base}/"},
                        {"@type": "ListItem", "position": 2, "name": "大厂模拟面试库", "item": f"{site_base}/interview-prep/"},
                        {"@type": "ListItem", "position": 3, "name": r["name"], "item": f"{site_base}/interview-prep/{r['slug']}/"},
                    ]},
                ],
            },
            lang="en" if is_en_role else "zh-CN",
            og_img="og-en.png" if is_en_role else "og-main.png",
        )

    # ------------------------------------------------------------------
    # 模块 D：Programmatic SEO 2 — 15 家热门互联网/AI 公司入职前客观核查清单（/company-check/）
    # ------------------------------------------------------------------
    comp_cards = "".join(
        f'<div class="card"><h3><a href="{site_base}/company-check/{slug}/">{_escape(cname)} 入职前核查清单</a></h3>'
        f'<p>赛道：{_escape(sector)}</p><p>{_escape(focus)}</p>'
        f'<p><a href="{site_base}/company-check/{slug}/">查看 4 态核查项与面试反问清单 →</a></p></div>'
        for slug, cname, sector, focus in COMPANIES_CHECK
    )
    cc_hub_faqs = [
        {"q": "入职前查公司（Offer 背调）怎么做到客观不轻信匿名情绪帖？", "a": "采用 sherlock-company 的四态证据法：把所有信息严格拆分为「已证实事实（财报/工商/官网）」「有线索」「说法冲突」「还不知道」，只把未证实项转化为给 HR 与用人经理的礼貌反问。"},
        {"q": "如何用 AI 自动整理某家公司的四态核查档案？", "a": f"可直接使用在线清单 {main_site}/tools/company-check.html，或在 Claude Code 运行 `npx skills add ouxxyy/ouba-classmate --skill sherlock-company` 输出离线 HTML 档案。"},
    ]
    _add(
        "company-check",
        "company-check-hub",
        "2026 入职前查公司与 Offer 核验指南（15 家企业清单）｜欧八同学",
        "面向准备接 Offer 的互联网与 AI 求职者：覆盖字节、腾讯、阿里、美团、拼多多、小红书、快手、华为、米哈游、Kimi、智谱、MiniMax 等 15 家企业的四态客观核查框架与面试反问清单。",
        f"""
        <div class="card">
          <span class="badge">Offer 前公司背调库 · 15 家热门企业 · 四态客观核验框架 · 更新 {build_date}</span>
          <h1>2026 入职前查公司指南：15 家热门互联网与 AI 公司 Offer 核查清单</h1>
          {hero_card_fn("sherlock-company", "sherlock-company · 公司调查大师与 15 企业核查库", "签约主体穿透 · 四态证据档案（已证实/线索/冲突/未知）· 6 条 HR 必反问", f"{site_base}/tools/sherlock-company/", eager=True) if hero_card_fn else ""}
          {quotable_fn(
              f"15 家主流科技与 AI 企业 · 四态证据核验法 · 每家附 6 条必问 HR/业务反问题 · 更新于 {build_date}",
              [
                  "拒绝盲听匿名吐槽：按「已证实 / 有线索 / 说法冲突 / 还不知道」四态拆解团队稳定性、合同主体、薪资兑现与晋升空间。",
                  f"在线+本地双工具：免费网页核查清单 {main_site}/tools/company-check.html ＋ 开源 Skill `sherlock-company` 自动产出离线 HTML 背调档案。",
                  "合规与客观边界：本栏目仅提供公开调研维度与面试核实问题清单，不发布未经证实的负面评价或商业定性。",
              ],
          )}
          <div class="action-bar">
            <a class="btn-star" href="{main_site}/tools/company-check.html?utm_source=ouba_pages&amp;utm_medium=company_hub">🔍 打开免费在线 Offer 疑点核查器</a>
            <a class="btn-pill is-gold" href="{site_base}/tools/sherlock-company/">查看 sherlock-company Skill →</a>
            <a class="btn-pill" href="{site_base}/radar/boards/">查看招聘来源及岗位列表 →</a>
          </div>
        </div>
        <div class="grid">{comp_cards}</div>
        <h2>常见问题（FAQ）</h2>
        {faq_details_fn(cc_hub_faqs)}
        """,
        {"@context": "https://schema.org", "@graph": [{"@type": "CollectionPage", "name": "2026 热门互联网与 AI 公司入职前客观核查清单", "dateModified": build_date}, faq_schema_fn(cc_hub_faqs)]},
        og_img="og-main.png",
    )

    for slug, cname, sector, focus in COMPANIES_CHECK:
        short_cn = cname.split("（")[0]
        c_faqs = [
            {"q": f"接 {short_cn} Offer 前最应该优先核实哪 3 件事？", "a": f"优先核实：① 具体落地业务线的预算与盈利/战略优先级；② 书面 Offer 的签约主体、基本月薪、年终/期权兑现条款与竞业范围；③ 直属团队过去 12 个月的岗位流动与试用期明确交付目标。"},
            {"q": f"怎么礼貌地向 {short_cn} HR 或面试官核实敏感信息而不引起反感？", "a": "把“打听负面”换成“对齐成功标准”，例如问：“如果我入职前 90 天要把这个岗位做好，团队最看重哪两项产出？目前该业务线今年的核心增长目标是什么？”"},
        ]
        sibs = "".join(f'<a href="{site_base}/company-check/{s}/">{_escape(n.split("（")[0])}</a>' for s, n, _, _ in COMPANIES_CHECK if s != slug)
        _add(
            f"company-check/{slug}",
            f"company-check-{slug}",
            ("米哈游 Offer 怎么看？项目组、试用期与签约主体的 6 个反问" if slug=="mihoyo" else f"入职前怎么查{short_cn}？{short_cn} Offer 核验与面试反问清单｜sherlock-company"),
            f"准备入职{cname}前的客观核查清单：涵盖公开业务线验证、签约主体与薪资结构核对、试用期考核对齐与 6 条高情商面试反问，配合 sherlock-company 开源工具使用。",
            f"""
            <div class="card">
              <span class="badge">四态 Offer 核验清单 · {_escape(sector)} · 更新 {build_date}</span>
              <h1>入职前怎么查{_escape(short_cn)}？2026 Offer 客观核查与反问清单</h1>
              {quotable_fn(
                  f"核查对象：{cname} · 4 维证据表 · 6 条必问反问题 · 客观中立框架",
                  [
                      focus,
                      f"免费工具联动：可在 {main_site}/tools/company-check.html 勾选疑点生成定制反问话术，或运行 `npx skills add ouxxyy/ouba-classmate --skill sherlock-company`。",
                      "客观边界说明：本页不评价企业好坏、不传播未经核实的匿名爆料，仅提供结构化自查框架供求职者自主核验公开信息。",
                  ],
              )}
              <div class="action-bar">
                <a class="btn-star" href="{main_site}/tools/company-check.html?utm_source=ouba_pages&amp;utm_content={slug}">✅ 在线勾选我的 Offer 疑点</a>
                <a class="btn-pill is-gold" href="{interview_site}/?utm_source=ouba_pages&amp;utm_content=comp_{slug}">先模拟一轮高阶面与反问 →</a>
                <a class="btn-pill" href="{site_base}/company-check/">← 返回 15 家企业总表</a>
              </div>
            </div>
            <h2>一、{_escape(short_cn)} Offer 签署前四态核验矩阵</h2>
            <div class="card"><div class="table-wrap"><table>
              <thead><tr><th>核查维度</th><th>查哪里（权威公开信源）</th><th>重点核对问题（写入待核实清单）</th></tr></thead>
              <tbody>
                <tr><td><strong>1. 业务线与预算水位</strong></td><td>最新财报/官方新闻稿、官网社招岗位密度（可对照 <a href="{site_base}/radar/boards/">AI职场雷达</a>）</td><td>所在二级部门是现金牛/战略重点还是尝试期新业务？岗位属于 HC 扩编还是离职补坑？</td></tr>
                <tr><td><strong>2. 签约主体与合规条款</strong></td><td>国家企业信用信息公示系统、书面 Offer 附件</td><td>劳动合同签约主体是否为核心实体而非外包/劳务派遣？竞业协议触发范围与补偿标准是否写明？</td></tr>
                <tr><td><strong>3. 薪资与奖金兑现口径</strong></td><td>Offer Letter 书面条款 + HR 邮件确认</td><td>Base 月薪占比多少？所谓“16薪/期权/签字费”的考核挂钩比例、归属期与回购条件是什么？</td></tr>
                <tr><td><strong>4. 团队节奏与试用期目标</strong></td><td>终面业务负责人反问 + 在职/离职多方交叉验证</td><td>入职前 90 天要交付哪 2 个具体里程碑？团队日常跨时区或上线保障节奏与个人生活边界是否匹配？</td></tr>
              </tbody>
            </table></div></div>
            <h2>二、可直接发给 HR / 业务负责人的 6 条高情商核实提问</h2>
            <div class="card"><ol>
              <li>“这个岗位对应的核心业务线，未来 12 个月最关键的 1–2 个里程碑目标是什么？”</li>
              <li>“目前这个 HC 是业务增长新增，还是填补原有人员变动？团队现在的人员结构大概是怎样的？”</li>
              <li>“如果我入职前 90 天做得超出预期，具体在哪些产出指标上会体现出来？”</li>
              <li>“书面 Offer 里的绩效奖金和长期激励，通常在什么档位绩效下能拿到基准值？归属节奏怎么算？”</li>
              <li>“方便确认一下最终签约的法律主体名称，以及社保公积金缴纳基数口径吗？”</li>
              <li>“团队目前的日常协作方式和上线高峰期节奏大概是怎样的，方便我提前调整预期？”</li>
            </ol></div>
            <h2>三、一键用 Claude Code / Codex 自动生成离线核查档案</h2>
            <pre><code>npx skills add ouxxyy/ouba-classmate --skill sherlock-company</code></pre>
            <h2>四、常见问题（FAQ）</h2>
            {faq_details_fn(c_faqs)}
            <h2>五、其他热门企业入职核查清单</h2>
            <div class="card"><div class="sibling-nav">{sibs}</div></div>
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "HowTo", "name": f"入职前核查 {short_cn} Offer 的四个步骤", "dateModified": build_date},
                    faq_schema_fn(c_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页", "item": f"{site_base}/"},
                        {"@type": "ListItem", "position": 2, "name": "入职前查公司", "item": f"{site_base}/company-check/"},
                        {"@type": "ListItem", "position": 3, "name": short_cn, "item": f"{site_base}/company-check/{slug}/"},
                    ]},
                ],
            },
            og_img="og-main.png",
        )

    # ------------------------------------------------------------------
    # 模块 E：Programmatic SEO 3 — 15 套可灵/即梦/Veo/Sora 爆款分镜 Prompt 模板（/storyboard-prompts/）
    # ------------------------------------------------------------------
    sb_cards = "".join(
        f'<div class="card"><span class="badge">{_escape(model)}</span><h3><a href="{site_base}/storyboard-prompts/{slug}/">{_escape(title)}</a></h3>'
        f'<p>适用场景：{_escape(scene)} ｜ 核心运镜：{_escape(cam)}</p>'
        f'<p><a href="{site_base}/storyboard-prompts/{slug}/">复制中英文七要素 Prompt →</a></p></div>'
        for slug, title, model, scene, cam, _ in STORYBOARD_TEMPLATES
    )
    sb_hub_faqs = [
        {"q": "这套可灵 Kling、即梦 Seedance、Veo 3、Sora 2 分镜模板可以直接复制使用吗？", "a": "可以。全部 15 套模板均按「主体 + 动作 + 场景 + 景别/运镜 + 光影色调 + 质感参数 + 时长节奏」七要素编写，可直接粘贴进对应视频模型生成，也可安装 storyboard-scavenger Skill 根据你的剧本自动拆解。"},
        {"q": "如何把长脚本或参考图自动拆成完整多镜头分镜表？", "a": "运行 `npx skills add ouxxyy/ouba-classmate --skill storyboard-scavenger` 即可在 Claude Code / Cursor / Codex 中自动把一句话创意拆解为可灵、即梦、Veo、Sora 专用分镜脚本。"},
    ]
    _add(
        "storyboard-prompts",
        "storyboard-prompts-hub",
        "2026 可灵/即梦/Veo/Sora 分镜提示词模板（15 套）｜欧八同学",
        "精选 15 套商业实战 AI 视频分镜与 Prompt 模板，覆盖可灵 Kling、即梦 Seedance 2.0、Google Veo 3、OpenAI Sora 2，含七要素拆解、运镜参数与开源 storyboard-scavenger Skill 一键安装。",
        f"""
        <div class="card">
          <span class="badge">AI 视频分镜 Prompt 库 · 覆盖 Kling / Seedance 2.0 / Veo 3 / Sora 2 · 更新 {build_date}</span>
          <h1>2026 可灵 / 即梦 Seedance 2.0 / Veo 3 / Sora 2 分镜与提示词模板库（15 套）</h1>
          {hero_card_fn("storyboard-scavenger", "storyboard-scavenger · AI 视频七要素分镜与 38 种运镜库", "适配可灵 Kling / 即梦 Seedance 2.0 / Veo 3 / Sora 2 · 15 套实战分镜直接复制", "https://github.com/ouxxyy/storyboard-scavenger", eager=True) if hero_card_fn else ""}
          {quotable_fn(
              f"15 套商业实战模板 · 4 大主流视频模型 · 七要素标准分镜结构 · MIT 开源 Skill 驱动 · 更新于 {build_date}",
              [
                  "全部模板可直接复制：覆盖竖屏短剧、电商产品主图、古风武侠、赛博朋克、人物微表情、音乐 MV、科技发布片、3D 微缩解说与口播 B-Roll。",
                  "一键自动化拆解：运行 `npx skills add ouxxyy/ouba-classmate --skill storyboard-scavenger`，把任意创意、歌词或参考图秒拆为多镜头分镜。",
                  "诚实边界：不同视频模型版本对中文/英文词序敏感度略有差异，实际出片受平台抽卡随机性与模型配额影响，建议按场景微调主体词。",
              ],
          )}
          <div class="action-bar">
            <a class="btn-star" data-action="star" href="https://github.com/ouxxyy/storyboard-scavenger">★ Star storyboard-scavenger 源码仓</a>
            <a class="btn-pill is-gold" href="{site_base}/tools/storyboard-scavenger/">查看 Skill 安装指南 →</a>
            <a class="btn-pill" href="{main_site}/">访问欧八同学主页 →</a>
          </div>
        </div>
        <div class="grid">{sb_cards}</div>
        <h2>常见问题（FAQ）</h2>
        {faq_details_fn(sb_hub_faqs)}
        """,
        {"@context": "https://schema.org", "@graph": [{"@type": "CollectionPage", "name": "可灵/即梦/Veo/Sora AI 视频分镜提示词模板库", "dateModified": build_date}, faq_schema_fn(sb_hub_faqs)]},
        og_img="og-main.png",
    )

    for slug, title, model, scene, cam, prompt_text in STORYBOARD_TEMPLATES:
        s_faqs = [
            {"q": f"在 {model} 里使用这套「{scene}」分镜提示词要注意什么？", "a": f"务必把“主体动作”与“运镜指令（{cam}）”放在提示词前半段，避免在同一 5 秒镜头里塞入超过 2 个复杂动作导致画面崩坏。"},
            {"q": "怎样用 AI 自动批量生成同风格多镜头分镜脚本？", "a": "在 Claude Code 或 Codex 中运行 `npx skills add ouxxyy/ouba-classmate --skill storyboard-scavenger`，输入你的故事梗概即可自动输出全套七要素分镜表。"},
        ]
        sibs = "".join(f'<a href="{site_base}/storyboard-prompts/{s}/">{_escape(t[:18])}</a>' for s, t, _, _, _, _ in STORYBOARD_TEMPLATES if s != slug)
        short_sb = title.split("（")[0].strip()
        _add(
            f"storyboard-prompts/{slug}",
            f"storyboard-{slug}",
            f"{short_sb}｜七要素分镜与运镜 Prompt",
            f"针对 {model} 优化的「{scene}」七要素分镜脚本与可直接复制的电影级 Prompt，附运镜参数（{cam}）与开源 storyboard-scavenger Skill 一键安装命令。",
            f"""
            <div class="card">
              <span class="badge">{_escape(model)} · {_escape(scene)} · 更新 {build_date}</span>
              <h1>{_escape(title)}</h1>
              {quotable_fn(
                  f"适配模型：{model} · 场景：{scene} · 核心运镜：{cam}",
                  [
                      "遵循七要素电影分镜结构：主体设定 + 单一明确动作 + 环境前景 + 镜头焦段运镜 + 光影对比 + 胶片质感 + 节奏时长。",
                      "支持在 Claude Code / Cursor / Codex 安装 `storyboard-scavenger` Skill，输入一句话创意自动扩展为 6–12 个连贯镜头。",
                      "效果边界：AI 视频生成存在抽卡随机性，若人物一致性偏移请配合首尾帧参考图或固定种子微调。",
                  ],
              )}
              <div class="action-bar"><a class="btn-star" href="https://github.com/ouxxyy/storyboard-scavenger">★ 获取完整分镜 Skill 源码</a><a class="btn-pill" href="{site_base}/storyboard-prompts/">← 返回 15 套模板总库</a></div>
            </div>
            <h2>一、直接可复制 Prompt（点击全选复制）</h2>
            <pre><code>{_escape(prompt_text)}</code></pre>
            <h2>二、七要素分镜拆解与调优参数</h2>
            <div class="card"><div class="table-wrap"><table>
              <thead><tr><th>分镜要素</th><th>推荐设定</th><th>避坑提示</th></tr></thead>
              <tbody>
                <tr><td><strong>适配模型</strong></td><td>{_escape(model)}</td><td>单镜头控制在 5–10 秒，复杂情节拆分为多镜切分</td></tr>
                <tr><td><strong>适用场景</strong></td><td>{_escape(scene)}</td><td>开头前 1.5 秒给出强视觉钩子或情绪动作</td></tr>
                <tr><td><strong>核心运镜</strong></td><td>{_escape(cam)}</td><td>不要同时叠加“推+摇+环绕”三种冲突运镜</td></tr>
                <tr><td><strong>光影与质感</strong></td><td>主光/轮廓光分离 + 浅景深 + 24fps 电影胶片感</td><td>避免堆砌过多互相矛盾的画风修饰词</td></tr>
              </tbody>
            </table></div></div>
            <h2>三、一行安装 AI 自动分镜 Skill（支持可灵 / 即梦 / Veo / Sora）</h2>
            <pre><code>npx skills add ouxxyy/ouba-classmate --skill storyboard-scavenger</code></pre>
            <h2>四、常见问题（FAQ）</h2>
            {faq_details_fn(s_faqs)}
            <h2>五、更多 AI 视频分镜模板</h2>
            <div class="card"><div class="sibling-nav">{sibs}</div></div>
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "HowTo", "name": title, "dateModified": build_date},
                    faq_schema_fn(s_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页", "item": f"{site_base}/"},
                        {"@type": "ListItem", "position": 2, "name": "AI 视频分镜库", "item": f"{site_base}/storyboard-prompts/"},
                        {"@type": "ListItem", "position": 3, "name": title, "item": f"{site_base}/storyboard-prompts/{slug}/"},
                    ]},
                ],
            },
            og_img="og-main.png",
        )

    # ------------------------------------------------------------------
    # 模块 F：Programmatic SEO 4 — 10 个高频岗位简历 vs JD 证据拆解自检页（/resume-check/）
    # ------------------------------------------------------------------
    rc_cards = "".join(
        f'<div class="card"><h3><a href="{site_base}/resume-check/{slug}/">{_escape(title)}</a></h3>'
        f'<p>岗位：{_escape(role)} ｜ 覆盖 4 大 JD 硬核要求与踩坑/高分改写对照。</p>'
        f'<p><a href="{site_base}/resume-check/{slug}/">查看简历证据自检表 →</a> ｜ <a href="{main_site}/tools/resume-jd-check.html?utm_source=ouba_pages">在线测匹配分 →</a></p></div>'
        for slug, title, role, _, _, _ in RESUME_CHECKS
    )
    rc_hub_faqs = [
        {"q": "如何判断自己的简历是不是写成了“流水账职责清单”？", "a": "最简单的标准是看每条经历有没有同时包含「个人独立动作 + 改版前后基线分母 + 可验证结果/代价指标」。缺少任一项都会在简历初筛和一面深挖中被压级。"},
        {"q": "有没有不上传个人隐私、能在本地跑的简历 JD 匹配工具？", "a": "有。运行 `npx skills add ouxxyy/ouba-classmate --skill jd-resume-match` 或启动本地 stdio MCP Server `jd-resume-match-mcp`，全程 0 网络上传、按原文行号 L1..Ln 确定性复算得分。"},
    ]
    _add(
        "resume-check",
        "resume-check-hub",
        "2026 简历与 JD 匹配自检模板库（10 大互联网与 AI 高频岗位证据改写范本）｜欧八同学",
        "针对 AI 产品经理、后端、前端、算法、数据分析、B 端/增长产品、测试开发、运营与应届生的简历 vs JD 证据拆解清单，含弱句改强句对照与零上传本地 MCP 算分工具。",
        f"""
        <div class="card">
          <span class="badge">简历 JD 匹配自检库 · 10 大高频岗位 · 原文证据反幻觉方法 · 更新 {build_date}</span>
          <h1>2026 互联网与 AI 岗位简历 vs JD 证据匹配自检库（10 大岗位）</h1>
          {hero_card_fn("jd-resume-match", "jd-resume-match · AI 简历优化大师与 10 岗位证据自检库", "逐行号 L1..Ln 证据对齐 · 确定性公式复算 · 本地零上传 stdio MCP Server", f"{site_base}/tools/jd-resume-match/", eager=True) if hero_card_fn else ""}
          {quotable_fn(
              f"10 大高频岗位 · 40 条 JD 硬核核查项 · 零上传本地 MCP 确定性算分 · 更新于 {build_date}",
              [
                  "拒绝大模型编造不存在的项目经历：只教你把真实做过的事用“动作 + 基线分母 + 业务结果/护栏”结构化对齐目标 JD。",
                  f"在线免费自检：{main_site}/tools/resume-jd-check.html ｜ 开源本地 MCP：`jd-resume-match-mcp`（0 网络上传）。",
                  "诚实边界：本工具聚焦内容证据审核与 JD 匹配复算，不做视觉 PDF 简历排版（横评 D3=0/2），也不是某家招聘网站的官方 ATS 分数。",
              ],
          )}
          <div class="action-bar">
            <a class="btn-star" href="{main_site}/tools/resume-jd-check.html?utm_source=ouba_pages&amp;utm_medium=resume_hub">📝 免费在线测我的简历与 JD 匹配度</a>
            <a class="btn-pill is-gold" href="{site_base}/tools/jd-resume-match/">查看 jd-resume-match 本地 MCP →</a>
            <a class="btn-pill" href="{site_base}/#career-radar">30 秒在线水分体检 →</a>
          </div>
        </div>
        <div class="grid">{rc_cards}</div>
        <h2>常见问题（FAQ）</h2>
        {faq_details_fn(rc_hub_faqs)}
        """,
        {"@context": "https://schema.org", "@graph": [{"@type": "CollectionPage", "name": "2026 互联网与 AI 岗位简历 vs JD 证据自检库", "dateModified": build_date}, faq_schema_fn(rc_hub_faqs)]},
        og_img="og-main.png",
    )

    for slug, title, role, reqs, weak_ex, strong_ex in RESUME_CHECKS:
        reqs_rows = "".join(
            f"<tr><td><strong>JD 核心要求 {i}</strong></td><td>{_escape(req)}</td><td>核对简历中是否标明了具体项目行号（L1..Ln）与量化前后基线</td></tr>"
            for i, req in enumerate(reqs, 1)
        )
        rc_faqs = [
            {"q": f"投递「{role}」时，简历里没有 100% 吻合 JD 的经历怎么办？", "a": "绝不要让 AI 编造经历！应通过 jd-resume-match 把缺口清晰标为“待补证据”，优先用可迁移的底层能力证据补位，同时针对缺口提前准备面试解释口径。"},
            {"q": f"怎样自动检查我的「{role}」简历和目标 JD 的匹配得分？", "a": f"可直接在 {main_site}/tools/resume-jd-check.html 免费自检，或在本地运行 `npx skills add ouxxyy/ouba-classmate --skill jd-resume-match` 生成带行号引用的离线 HTML 报告。"},
        ]
        sibs = "".join(f'<a href="{site_base}/resume-check/{s}/">{_escape(rl)}</a>' for s, _, rl, _, _, _ in RESUME_CHECKS if s != slug)
        _add(
            f"resume-check/{slug}",
            f"resume-check-{slug}",
            f"{title}｜欧八同学",
            f"面向「{role}」求职者的简历与 JD 匹配核查表：拆解 4 大高频 JD 硬核要求、弱主语踩坑句 vs 高证据改写示范及免费本地零上传算分工具。",
            f"""
            <div class="card">
              <span class="badge">简历 JD 自检 · {_escape(role)} · 更新 {build_date}</span>
              <h1>{_escape(title)}</h1>
              {quotable_fn(
                  f"目标岗位：{role} · 4 项核心 JD 核查维度 · 按原文行号复核证据",
                  [
                      f"核心对齐要求：{' / '.join(reqs)}。",
                      f"免费在线工具：{main_site}/tools/resume-jd-check.html ｜ 本地零上传 MCP：`uvx --from 'git+https://github.com/ouxxyy/jd-resume-match#subdirectory=mcp' jd-resume-match-mcp --self-test`。",
                      "边界说明：改写示范仅供结构参考，所有数值与个人职责必须严格来源于你本人的真实履历；不做视觉 PDF 排版。",
                  ],
              )}
              <div class="action-bar">
                <a class="btn-star" href="{main_site}/tools/resume-jd-check.html?utm_source=ouba_pages&amp;utm_content={slug}">📝 免费在线测我的简历匹配度</a>
                <a class="btn-pill is-gold" href="{interview_site}/?utm_source=ouba_pages&amp;utm_content=rc_{slug}">改完立刻做一场模拟面试 →</a>
                <a class="btn-pill" href="{site_base}/resume-check/">← 返回 10 岗位简历库</a>
              </div>
            </div>
            <h2>一、{_escape(role)} JD 高频核心证据核查表</h2>
            <div class="card"><div class="table-wrap"><table>
              <thead><tr><th>序号</th><th>高频 JD 核心要求</th><th>证据自检标准</th></tr></thead>
              <tbody>{reqs_rows}</tbody>
            </table></div></div>
            <h2>二、水分弱句 vs 强证据改写对比</h2>
            <div class="card"><div class="table-wrap"><table>
              <thead><tr><th style="width:42%;">❌ 容易被筛掉的弱主语流水账</th><th>✅ 带个人边界与前后基线的强证据写法</th></tr></thead>
              <tbody><tr><td>{_escape(weak_ex)}</td><td><strong>{_escape(strong_ex)}</strong></td></tr></tbody>
            </table></div></div>
            <h2>三、本地零上传自动化匹配命令</h2>
            <pre><code>npx skills add ouxxyy/ouba-classmate --skill jd-resume-match</code></pre>
            <h2>四、常见问题（FAQ）</h2>
            {faq_details_fn(rc_faqs)}
            <h2>五、其他热门岗位简历自检表</h2>
            <div class="card"><div class="sibling-nav">{sibs}</div></div>
            """,
            {
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "HowTo", "name": title, "dateModified": build_date},
                    faq_schema_fn(rc_faqs),
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页", "item": f"{site_base}/"},
                        {"@type": "ListItem", "position": 2, "name": "简历 JD 自检库", "item": f"{site_base}/resume-check/"},
                        {"@type": "ListItem", "position": 3, "name": role, "item": f"{site_base}/resume-check/{slug}/"},
                    ]},
                ],
            },
            og_img="og-main.png",
        )

    return urls, llms_entries
