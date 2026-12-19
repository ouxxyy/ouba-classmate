"""Task-specific, server-rendered examples for the product directory and learning pages."""
from html import escape

EXAMPLES={
 'job-search':('写着远程，需要到办公室吗？','把工作地点、到场频率和结算周期分开记录。某条招聘写“远程兼职，偶尔线下”，就不能直接列为完全远程。回到发布页核实条件，再准备投递。','/radar/boards/eleduck-jobs/','按到场要求筛选电鸭社区岗位'),
 'jd-resume-match':('JD 要求做过模型评测，简历怎么写？','“参与智能客服优化”没有说明你做了什么。若有记录，可写成“我按意图抽样，复核误分工单，调整退款规则后用同一批样本复测”。若未做过复测，把这项保留为证据缺口。','https://albertou.redboook.cn/tools/resume-jd-check.html?utm_source=ouba_pages&utm_medium=tool&utm_content=jd_resume','浏览器自检，无需先安装'),
 'ai-interviewer':('一次调用更便宜，为什么每张工单反而更贵？','试着按成功解决的工单数计算，把失败重试、人工接管和处理时间一并算入。打开教学示例可先看问题，再决定是否开始。','https://interview.redboook.cn/?practice=ai-pm-cost&utm_source=ouba_pages&utm_medium=tool','查看 AI 产品经理练习'),
 'sherlock-company':('拿到 Offer，怎么核实项目阶段？','把岗位原文、书面承诺和口头描述分开。记录“新增还是补位”“试用期交付给谁”“哪些奖金要满足额外条件”三个问题的回答和日期。','https://albertou.redboook.cn/tools/company-check.html?utm_source=ouba_pages&utm_medium=tool','勾选疑点，生成反问清单'),
 'storyboard-scavenger':('三个镜头怎么保持同一件商品？','固定杯身颜色、把手朝向和光源，分别描述景别与动作。把变化限制在镜头距离和水面波纹上。先看分镜对照再复制模板。','/storyboard-prompts/kling-ecommerce-product-hero/','看商品短片分镜'),
 'travel-art-album-skill':('旅行相册的前三页怎么排？','第 1 页用一张站台全景交代地点，第 2 页把车票与窗边细节并排，第 3 页留给抵达后的第一张街景。先确认三页色调，再处理整组照片。','#sample-book','预览三页排版样张'),
 'mbai':('一周里哪些工作可以交给 AI？','把周报草稿、客诉归因和版本决策分开。草稿按模板生成，归因需核对原始记录，版本取舍要明确谁承担结果。','https://albertou.redboook.cn/tools/ai-replaceability.html?utm_source=ouba_pages&utm_medium=tool','开始四题自评'),
 'codex-gif-video':('同一段动作怎么同时交付 GIF 和 MP4？','示例脚本用 3 秒表现一盏台灯亮起再熄灭。锁定机位，让最后一帧和首帧的亮度一致。GIF 适合直接循环，静音 MP4 可用于剪辑。导出后检查首尾衔接、时长与文件大小。','https://github.com/ouxxyy/codex-gif-video','查看项目示例与导出说明'),
 'Attention':('一天切换了多少次任务？','示例记录从写方案切到查文档，再回到写方案。按窗口有两次切换，若两者同属一个交付，按项目仍是零次。先设置分类，再解释曲线。','https://github.com/ouxxyy/Attention','查看本地仪表盘配置'),
 'postapp':('坐姿提醒需要哪些权限？','先检查摄像头权限和取景范围，试用时保持光线稳定。遇到误提醒，先检查摄像头高度和遮挡。结束后可以在浏览器权限设置中关闭摄像头访问。','https://github.com/ouxxyy/postapp','查看本地构建和加载步骤'),
 'mystery-skill':('准备接受新岗位，怎样找出判断中的反例？','假设“团队扩张一定能带来成长”。反例是团队同时拆分职责，自己的决策范围反而缩小。核实接下来 90 天要交付什么、可以独立决定什么，再调整判断。','https://github.com/ouxxyy/mystery-skill','阅读学习材料与使用边界')}
EXTRA=('mbai','codex-gif-video','Attention','postapp','mystery-skill')


def example(key):
    question,ex,url,label=EXAMPLES[key]
    ext=' target="_blank" rel="noopener noreferrer"' if url.startswith('https://github.com/') else ''
    return (f'<section class="quotable-summary"><h2>{escape(question)}</h2><p>{escape(ex)}</p>'
            f'<a class="btn-pill is-gold" data-umami-event="example-open" href="{escape(url)}"{ext}>{escape(label)}</a></section>')


def practice_notes(path):
    if path=='company-check/mihoyo':
        return """<section class="card"><h2>米哈游项目组反问示例</h2>
        <p>先在<a href="https://jobs.mihoyo.com/" data-umami-event="employer-source" rel="noopener noreferrer">米哈游招聘官网</a>核对职位名称、地点和岗位职责。公开介绍列出了多款游戏，不能单凭公司名称确定你将加入哪个项目。</p>
        <p>可以问面试官，“这个岗位负责上线项目的版本迭代，还是新项目验证？入职前三个月，我要交付哪两项成果，谁来验收？”</p>
        <p>把招聘页面、面试回答和书面约定分别保存。项目归属和考核没有确认时，标为待核实。</p></section>"""
    if path=='interview-prep/ai-pm':
        return """<section class="card"><h2>成本追问，先算一遍再回答</h2>
        <p>虚构练习中，两个版本各收到 100 张工单。A 版模型与人工共花 120 元，解决 80 张，每张 1.50 元。B 版模型省了 20 元，人工接管多花 30 元，仍解决 80 张，每张约 1.63 元。</p>
        <p>试着说清分母为什么是成功解决数，再补充重试成本和误判如何核对。<a href="/resume-check/ai-pm-transition/">把这次决策写成简历证据</a></p></section>"""
    if path=='resume-check/ai-pm-transition':
        return """<section class="card"><h2>从一条 JD 到一条可以核对的经历</h2><p>教学样例要求搭建评测集。“参与 AI 客服上线”只交代了项目背景。可先核对自己有没有做过样本抽取、标注复核或阈值调整。</p><p>若能提供记录，可以写“我按退款意图抽样，复核误分案例，和客服确认转人工规则”。没有做过的部分留空。</p><a href="/interview-prep/ai-pm/">接着练一次成本追问</a></section>"""
    if path=='storyboard-prompts/kling-ecommerce-product-hero':
        return """<section class="card"><h2>商品一致性对照 · 教学分镜</h2><p>容易漂移的写法是每个镜头只说“一个漂亮杯子”。把三镜共用的外观先写一次，逐镜只改变动作和尺度。</p><pre><code>固定物件为青蓝釉杯，右侧环形把手，杯口一圈白边，光从左侧进入。
镜头一，桌面中景，杯子保持静止。
镜头二，缓慢推近，水面出现一圈波纹。
镜头三，杯口近景，保留白边和右侧把手的位置。</code></pre><a href="/tools/codex-gif-video/">把循环镜头做成 GIF 或静音片段</a></section>"""
    if path in ('en/benchmark','benchmark'):
        en=path.startswith('en/')
        title='Check one reproducible example' if en else '复核一份可重算的样例'
        note=('The comparison covers 12 repositories. Only the maintainer’s resume scorer was run on the three synthetic cases.' if en else '12 个项目按公开资料对照，3 个合成案例只在维护者的简历核验工具上执行。先看虚构 JD 与简历原句，再到输出文件查同一案例编号。')
        root='https://github.com/ouxxyy/ouba-classmate/blob/main/benchmark/'
        return f'<div class="card"><h2>{title}</h2><p>{note}</p><a data-umami-event="benchmark-input" href="{root}cases/case-01-ai-pm.json" target="_blank" rel="noopener noreferrer">case-01-ai-pm.json</a> · <a data-umami-event="benchmark-output" href="{root}runs/v0.1-runs.json" target="_blank" rel="noopener noreferrer">v0.1-runs.json</a></div>'
    return ""


EXTRA_META = {
    'mbai': ('2026-12-17', '与泛用 AI 职业焦虑测试相比', '按工作任务拆解而非笼统打标签；不做心理或职业保证'),
    'codex-gif-video': ('2026-12-17', '与手动剪辑/通用文生图相比', '内置 69 种视觉风格并原生交付循环 GIF 与静音 MP4；不带配音'),
    'Attention': ('2026-12-17', '与云端时间追踪 SaaS 相比', '基于 ActivityWatch 全本地运行、数据不出本机；行为分数不是医学诊断'),
    'postapp': ('2026-12-17', '与云端姿态监测或硬件提醒相比', '摄像头画面仅本地检测不上传；需自行构建加载且不替代医学诊断'),
    'mystery-skill': ('2026-12-17', '与碎片化话术模板相比', '聚焦反例核查与沟通边界学习；仅供个人非商业学习且严禁操控用途'),
}


def extra_pages(add,discovery,site):
    for key in EXTRA:
        item=discovery[key]
        title,desc,repo=EXAMPLES[key][0],item['answer'],'https://github.com/ouxxyy/'+key
        updated, cmp_label, cmp_diff = EXTRA_META[key]

        title=title+'｜'+item['zh']
        body=f'''<article class="card"><span class="badge">{key} · 更新于 {updated}</span><h1>{escape(item['zh'])}</h1>
        <p>{escape(desc)}</p>{example(key)}{worksheet(key)}
        <section class="card"><h2>对比与适用边界（核查日期：{updated}）</h2>
        <div class="table-wrap"><table><thead><tr><th>对比维度</th><th>{escape(item['zh'])}</th><th>不适合的场景（边界）</th></tr></thead>
        <tbody><tr><td>{escape(cmp_label)}</td><td>{escape(cmp_diff)}</td><td>{escape(item['boundary'])}</td></tr></tbody></table></div></section>
        <details open><summary>开始前先确认这 2 件事</summary><p>{escape(item["boundary"])}</p>
        <p>先在示例上核对输出，再按项目说明决定是否使用个人材料。不同项目有单独的运行条件和许可。</p></details>
        <div class="action-bar"><a class="btn-star" data-umami-event="tool-repo" href="{repo}" target="_blank" rel="noopener noreferrer">查看 {key} 项目说明</a><a class="btn-pill" href="{site}/integrations/claude-code-codex-cursor/">多宿主集成指南</a><a class="btn-pill" href="/#core-tools">其他工具</a></div>
        <small>核查与更新日期：{updated} · 使用边界以项目说明与实际运行环境为准。</small></article>'''
        add('tools/'+key,'tools-'+key,title,desc,body,{'@context':'https://schema.org','@type':'WebPage','name':title,'description':desc,'dateModified':updated,'url':'https://oubacareer.com/tools/'+key+'/','about':{'@type':'SoftwareSourceCode','name':key,'codeRepository':repo}})


def topic_hub(topics,day,site):
    groups=''.join(f'<li><a href="{site}/radar/topics/{escape(t["slug"])}/">{escape(t["topic"])}</a> · {int(t["sources"])} 个来源 · 累计 {int(t["count"])} 条</li>' for t in topics)
    return f"""<article class="card"><h1>职场主题频道</h1><div class="quotable-summary"><p>{day} 期共整理 {len(topics)} 个主题。找职位先看招聘与内推，准备面试看面试经验，研究行业变化可从就业统计开始。</p></div>
    <ul>{groups}</ul><details><summary>统计边界与原始来源</summary><p>频道计数是累计收集的索引数，同一事件可能出现在多个主题。每页列出近期样本和出处，查看发布日期与适用地区后再使用。</p></details></article>"""


def work_filter(board):
    if board["id"]!="eleduck-jobs":return ""
    return """<section class="card"><h2>远程兼职需要到场吗？</h2>
    <p>“远程兼职，偶尔需要线下”仍有地点要求。先核对城市、到场频率和结算周期。下表根据标题及摘要区分条件，地点与远程方式需向发布者确认。社区转发不代表雇主已核实。</p>
    <label>到场条件 <select id="arrival-filter" class="btn-pill"><option value="">所有要求</option>
    <option>原帖注明远程</option><option>有线下或地点要求</option><option>到场要求待核</option></select></label></section>"""


def job_row(it):
    title=escape(it['title'])
    by=escape(it.get('employer') or '未披露')
    origin=escape(it.get('source_kind') or '招聘来源')
    mode=escape(it.get('work_mode') or '')
    details=[origin,by]
    if mode: details.append(mode)
    if it.get('published'):details.append('来源标注日期 '+escape(it['published']))
    elif it.get('updated'):details.append('来源更新 '+escape(it['updated'])+'，首发待核')
    else:details.append('首次发布待核')
    if it.get("observed"):details.append("观测 "+escape(it["observed"]))
    cols=''.join('<td>'+escape(it.get(k) or '待核实')+'</td>' for k in ('location','salary','experience','excerpt'))
    return f"""<tr data-arrival="{mode}"><td><a href="{escape(it['url'])}" rel="noopener noreferrer" data-umami-event="radar-job-source"><strong>{title}</strong></a><br><small class="text-muted">{' · '.join(details)}</small></td>{cols}</tr>"""

def worksheet(key):
    if key=='travel-art-album-skill':
        return """<section id="sample-book" class="card"><h2>三页排版样张</h2><p>这是一份不含个人照片的文字样张。逐页展开，按顺序确认节奏。</p>
        <details open><summary>01　抵达前</summary><p>雨停在站台。整页横图只留远处一道光，地名放在页脚。</p></details>
        <details><summary>02　车窗旁</summary><p>左侧放车票，右侧放窗上的雨滴。保留一行手写日期，先遮盖票上的姓名和证件号码。</p></details>
        <details><summary>03　第一条街</summary><p>竖图靠右，左侧留一句沿途笔记。打印预览检查装订边，再确认是否处理整组原片。</p></details></section>"""
    if key=='Attention':
        return """<section class="card"><h2>试算一次切换</h2><p>虚构的 40 分钟记录，09:00 写方案，09:15 查参考文档，09:20 回复消息，09:30 继续写方案。消息属于另一个项目。</p>
        <label><input id="one-project" type="checkbox" checked> 把参考文档归入写方案的项目</label>
        <p id="switch-count" aria-live="polite">按窗口切换 3 次，按项目切换 2 次。</p><p>相邻记录属于同一类时合并。这个小例子只演示分类对结果的影响，不读取电脑上的记录。</p></section>"""
    copy={
      'mbai':('周五复盘模板','任务：给一周客诉归类。\n可委托的环节：根据已知标签做初分。\n我要承担的判断：复核边界案例，决定哪些需要升级。\n下周保留的证据：典型误分与修订理由。'),
      'codex-gif-video':('可复制的 3 秒循环脚本','0–1 秒，固定机位，蓝色金属台灯缓慢亮起。\n1–2 秒，暖光照亮桌面的白纸，灯体保持静止。\n2–3 秒，亮度逐渐归零，末帧和首帧衔接。\n同一镜头交付循环 GIF 与静音 MP4，保持画幅不变。'),
      'postapp':('本地试用核查表','加载前：查看扩展申请的权限，确认使用场景。\n试用时：记录一段正常坐姿和一次前倾时的提醒差异。\n误报时：只改变光线或摄像头高度，重新比较。\n结束后：检查摄像头状态，按需禁用扩展并撤销权限。'),
      'mystery-skill':('一页反例练习','当前判断：团队扩大后，我可以独立负责新产品。\n支持证据：负责人明确了我负责的目标。\n可能的反例：新团队拆分职责，我只负责一小段流程。\n能改变决定的问题：跨部门意见不一致时，谁有最终决定权？\n何时复核：确认职责清单之后。')}
    if key not in copy:return ''
    title,text=copy[key]
    return '<section class="card"><h2>'+title+'</h2><pre><code>'+escape(text)+'</code></pre></section>'
