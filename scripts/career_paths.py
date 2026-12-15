"""Contextual next steps shared by permanent editions and the live radar."""
from html import escape

SUITE = 'https://github.com/ouxxyy/ouba-classmate'
ADVICE = 'https://albertou.redboook.cn/'


def choices(surface, question, account, decision, *, sample='', repo='ouba-classmate',
            consult=False, hidden=False, benefit='下次投递时，按 JD 逐条核对项目证据，再练面试追问。'):
    qr = '/assets/gzh-qr.jpg' if consult else '/assets/wechat-qr.jpg'
    url = f'https://github.com/ouxxyy/{repo}'
    star = '去 GitHub 用 Star 收藏' + ('开源合集' if url == SUITE else '这个项目')
    author = ('<p>9 年网易、搜狐大厂产品经理｜跳槽换行 7 次、涨薪 10 倍。关注即可免费领取 AI 案例与开源求职 Skill 合集更新推送。</p>'
              if surface == 'home' else '')
    if consult:
        contact = '<button type="button" data-modal="contact" data-title="加微信前，先想好一个取舍">查看微信号与提问示例</button>'
    else:
        contact = (f'<a href="{ADVICE}?utm_source=radar&amp;utm_medium=public_site&amp;utm_content={surface}#wechat-advice" '
                   'data-consult-handoff>看咨询边界和微信号 ↗</a>')
    return f'''<aside class="career-paths" data-surface="{surface}" aria-label="下一步"{' hidden' if hidden else ''}>
      <div class="cp-reason"><strong>{escape(question)}</strong> {sample}</div>
      <div class="cp-options">
        <details class="cp-account"><summary data-action="official"><span>公众号 · 欧八同学</span>{escape(account)}</summary>
          <div class="cp-reveal"><img data-official-qr loading="lazy" width="156" height="156" src="{qr}" alt="欧八同学微信公众号二维码">
          <p>微信搜公众号「<b>欧八同学</b>」，也可扫码或长按识别。</p>
          <button type="button" data-account-copy>复制公众号名称</button><small role="status"></small>{author}</div>
        </details>
        <div><p>{escape(benefit)}Star 只做收藏，使用无需点星。</p><a data-action="star" href="{url}" target="_blank" rel="noopener noreferrer">{star} ↗</a></div>
        <div><p>{escape(decision)} 1 对 1 咨询 399 元/小时。</p>{contact}</div>
      </div>
    </aside>'''


def radar_paths(surface):
    return choices(surface, '这条消息值得你换工作吗？', '看招聘原文怎么读，哪些要求值得为转岗补项目。',
                   '两个岗位只能选一个？带上岗位要求，和欧八梳理各自的准备成本。',
                   sample='先核实岗位是否在招，再看<a href="/resume-check/ai-pm-transition/">一条 JD 怎样对应一段经历</a>。')


def tool_paths(path):
    first = path.split('/')[0]
    if first not in {'resume-check', 'interview-prep', 'company-check', 'tools', 'benchmark'}:
        return ''
    slug = path.partition('/')[2] if first == 'tools' else ''
    if slug and slug not in {'job-search', 'jd-resume-match', 'sherlock-company', 'ai-interviewer', 'mbai'}:
        return ''
    if first == 'company-check' or slug == 'sherlock-company':
        return choices('offer', '口头约定能写进 Offer 吗？', '看谈薪复盘，区分固定收入、奖金和兑现条件。',
                       '拿到两份报价却难取舍？带上脱敏后的薪资结构，梳理该核实的风险。',
                       benefit='留一份公司核查清单，下次面试可复用试用期和奖金反问。')
    if first == 'interview-prep' or slug == 'ai-interviewer':
        return choices('interview', '能说清哪一步是你决定的吗？', '看真实工作怎么拆成面试里能回答的取舍题。',
                       '卡在选哪段项目？带上面试追问，找出最值得补的证据。')
    return choices('job_tools', '先找一条可以举证的岗位要求', '看 AI 转岗案例，判断哪些经验能迁移、哪些还要补。',
                   '不确定该投哪个方向？带两条目标 JD，梳理现有优势和准备顺序。')
