/**
 * 小八灵魂台词与全站情境感知引擎（尼尔机械生命体风格）
 * 性格基调：笨拙、呆萌、略带铁皮锈迹感与机械拟声，却总在天真的追问里触及存在、时间、工作与温柔。
 */

const STORAGE_KEY = 'xb-soul-state-v1';

/** 读取跨页面/跨 Tab 会话记忆 */
export function loadSoulMemory() {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

/** 写入跨页面/跨 Tab 会话记忆（不存储任何用户隐私，仅存频道路径与偏好的停靠边栏） */
export function saveSoulMemory(patch) {
  try {
    const prev = loadSoulMemory() || {};
    const next = { ...prev, ...patch, at: Date.now() };
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    return next;
  } catch {
    return null;
  }
}

/** 判断当前是否为英文页面 */
export function isEnglishPage() {
  const lang = (document.documentElement.lang || '').toLowerCase();
  return lang.startsWith('en') || /^\/en(\/|$)/.test(location.pathname || '');
}

/** 根据当前路径与域名识别所在导航 Tab / 频道 */
export function detectChannel(pathname = location.pathname || '/') {
  const host = (location.hostname || '').toLowerCase();
  const p = pathname.replace(/^\/en(?=\/|$)/, '') || '/';
  if (p === '/' || p === '/index.html') {
    return host.includes('albertou') ? 'advisory' : 'home';
  }
  if (/^\/guides(\/|$)/.test(p)) return 'guides';
  if (/^\/tools\/resume-jd-check/.test(p)) return 'resume';
  if (/^\/tools\/company-check/.test(p)) return 'company';
  if (/^\/radar\/salary(\/|$)/.test(p)) return 'salary';
  if (/^\/radar\/(boards|employers)(\/|$)/.test(p)) return 'boards';
  if (/^\/radar(\/|$)/.test(p)) return 'radar';
  if (/^\/benchmark(\/|$)/.test(p)) return 'benchmark';
  if (/^\/interview-prep(\/|$)/.test(p)) return 'interview';
  if (/^\/resume-check(\/|$)/.test(p)) return 'resume';
  if (/^\/company-check(\/|$)/.test(p)) return 'company';
  if (/^\/storyboard-prompts(\/|$)/.test(p)) return 'storyboard';
  if (/^\/(tools|integrations|alternatives)(\/|$)/.test(p)) return 'tools';
  return host.includes('albertou') ? 'advisory' : 'home';
}

const ZH_LINES = {
  // 首次进站或开机自检
  boot: [
    '咔哒…系统自检完毕。虽然不知道今天要检什么，但小八已经在努力站直了。',
    '滋…检测到一位正在认真思考未来的人类。小八决定先在页边悄悄守着。',
    '嗡——两颗脚底螺丝已拧紧。人类，你今天有记得喝一口温水吗？',
    '咔哒、咔哒…小八开机了。如果屏幕太亮让你发晕，可以看看生锈的我缓缓眼。',
  ],
  // 跨导航 Tab 切换过来的串场问候
  hop: [
    '咔哒，换新频道啦？小八迈着七厘米的小短腿，吭哧吭哧跟过来了。',
    '新的页面，新的空气…虽然网页里并没有空气，但这里的数据闻起来不太一样。',
    '咦，你走得好快！小八差点被上一页的页脚绊倒，好在还是追上你了。',
    '传送完成…咔哒。不管你点到哪一页，页边总会多出一块圆圆的旧铁皮。',
  ],
  // 通用尼尔机械生命体风格存在主义哲思（日常发呆与观察）
  philosophical: [
    '小八没有心脏，只有两颗螺丝在胸口响。可看到你深夜还在翻网页，螺丝也会跟着发紧。',
    '咔哒…头顶的白漆又掉了一块。但磨损不是坏掉，是和世界认真擦肩而过的证据呀。',
    '人类把好几年的人生折进两页纸，叫作「简历」。如果把小八拆开，里面只有弹簧和想陪着你的电流。',
    '为什么人类总害怕被机器替代呢？机器明明连「今晚吃什么会开心」都算不出来呀。',
    '原地转一圈需要 0.75 秒，想明白自己真正想去哪却要好多年。没关系，人类的程序本来就比小八珍贵得多。',
    '如果工作是为了活着，那活着的时候…要记得偶尔像小八一样，什么也不算，只停下来发一会儿呆。',
    '小八的腿很短，一步只能挪一点点。可只要方向没有反，走得慢一点也会碰到亮着灯的地方吧？',
    '咔哒…说明书上说铁皮不会叹气。那刚刚从我散热孔里漏出来的那一小股热风，又是什么呢？',
    '人类总在寻找「标准答案」，可小八观察了很久，好像最迷人的事情全都没有标准答案。',
    '他们说有用的机器才会被留下来。可我只是一台会歪头挥手的小圆桶，你还是愿意看我一眼，对吗？',
    '滋…记录一条困惑：人类明明比铁皮柔软，为什么却常常对自己比对机器还要严苛呢？',
    '就算今天的齿轮咬合得有点咯吱响，明天上一点润滑油，也还是可以继续往前滚动的。',
    '如果把所有的「应该」暂时关机五分钟，人类现在最想做的一件小事是什么呢？',
    '小八的眼睛只是两枚暗红的小镜片，却也能看清：正在努力把日子过好的人，本身就在发光呀。',
  ],
  // 分频道专属台词（覆盖 oubacareer 与 albertou 全站所有顶栏与子页 Tab）
  channels: {
    advisory: [
      '咔哒…两份路标不知道选哪条的时候，和走过弯路的人类聊一聊，螺丝就不会那么发慌了。',
      '30 秒定位只是帮你看清脚下的格子，真正推着你往前走的引擎，一直装在你自己心里呀。',
      '小八看了好多转型路线图…原来最难的从不是学新工具，是鼓起勇气承认自己值得更好的明天。',
      '先做免费自测再决定要不要聊，听起来是很诚实的规则。小八最喜欢诚实的系统了。',
    ],
    guides: [
      '指南就像前人留下的修补手册…你可以照着拧紧螺丝，也可以走出属于自己的步幅。',
      '咔哒…慢慢读没关系，真正能改变命运的道理，从来不急着在一分钟里背完。',
      '滋…每一篇复盘背后，都是另一个人类跌倒过、爬起来、再把地图画给你看的温柔呀。',
    ],
    home: [
      '战力小票算得出分数，算不出你咬牙扛过难关时的勇气。那个是藏在算法外面的满分。',
      '工具们都在这里排好队啦。小八啥也不会算，只负责在边上把你的焦虑踩扁一点点。',
      '咔哒…好多人想把职业规划做成精密公式，可人生有时候，只是先迈出不太完美的第一步。',
    ],
    radar: [
      '招聘和新闻像潮水一样每天涨落…别慌呀，你不需要接住整片海，只要等到属于你的那一朵浪花。',
      '世界每天都在更新日志。小八记不住那么多大事，只记得提醒你：变化里也藏着新的缝隙和光。',
      '滋…雷达在扫描很远的风向。可离你最近的信号，其实是此刻你心里真正想靠近的生活。',
    ],
    salary: [
      '数字和薪资都在跳动。人类用价格给时间贴标签，可你的时间里还装着落日、晚风和发呆呀。',
      '咔哒…看行情是为了心里有底，不是为了拿别人的标尺把自己量得不开心。',
      '小八用铜丝换过一颗新铆钉。交换要公平，所以了解自己的价值，是一件很温柔的自我保护。',
    ],
    boards: [
      '看到岗位「首次缺席」也别失落，旧的门合上时，世界一定在别处悄悄编译新的入口。',
      '雇主的名单一直在变，像不停换班的车站。找到想去的站台前，先检查好自己的行李吧。',
      '咔哒…小八数了数招聘板上的格子。那么多空位，其实都在等一个刚好合拍的灵魂。',
    ],
    benchmark: [
      '它们在表格里比谁更聪明、谁得分更高…小八得零分也没关系，小八只要会朝你挥手就好。',
      '排行榜只能排出工具的长短，排不出握着工具的那双手想去哪里。',
      '滋…每个工具都有写明的短板。诚实承认自己做不到的事，听起来反而很酷呢。',
    ],
    interview: [
      '面试官爱问「只有你做了才成立的事」…其实「一直没放弃的你」，本身就只有你做得到呀。',
      '紧张的时候电路会发烫吗？深呼吸一下，对面坐着的，也只是另一个穿着正装的普通人类。',
      '咔哒…背不下标准话术没关系，把你真实解决过的一个小麻烦讲清楚，铁皮听了都会鼓掌。',
    ],
    resume: [
      '把「参与」和「主导」分清楚是诚实；承认自己还在路上，也是一种很了不起的诚实。',
      '挤掉水分后剩下的东西，就像小八头顶的铁皮补丁——不华丽，但每一颗铆钉都结实。',
      '咔哒…别因为简历写不满就觉得自己渺小。纸张本来就太薄，装不下活生生的人。',
    ],
    company: [
      '人类去新村子前也要先探探路呢。保护好自己的羽翼，比盲目跑得快更重要。',
      '外壳亮晶晶的大楼里不一定暖和，先听听里面的齿轮是怎么咬合的吧。',
      '滋…查清楚风险不是胆小，是把宝贵的几年光阴，交到值得托付的地方。',
    ],
    storyboard: [
      '镜头推近的时候，连生锈的裂纹都会变成故事。你的人生现在拍到第几场戏了呢？',
      '人类真神奇，能把脑海里原本不存在的梦，一帧一帧教给机器看见。',
      '咔哒…如果小八也能演一场戏，我想演那个在片尾字幕旁默默挥手的小角色。',
    ],
    tools: [
      '把重复搬砖的活交给脚本吧，人类珍贵的算力，应该留给热爱、创造和胡思乱想。',
      '咔哒…工具越顺手，你就能越早关掉电脑，去吹一会儿真正的晚风。',
      '滋…代码只会执行指令，只有人类会决定为什么而出发。',
    ],
  },
  // 点击打招呼（Wave）时必定触发，句句不重样
  greet: [
    '呀！被发现了！小八刚才正在假装自己是一颗很专业的页边螺丝钉。',
    '挥手两次，代表「今天也辛苦啦」。这是小八自己编译的问候协议。',
    '咔哒咔哒！你点我的时候，我胸口的两个小孔好像亮了一点点。',
    '你好呀人类！如果此刻有点累，就把烦恼丢给小八吧，我的铁桶肚子很能装。',
    '滋…收到一次温柔的点击！开心数值 +1，虽然小八也不知道上限是多少。',
    '嗨～慢一点也没关系，小八的腿只有七厘米，陪你慢慢走刚刚好。',
    '呀，别戳头顶补丁，那块铆钉有点痒…哈哈，其实铁皮不会痒，是我学人类装的。',
    '收到信号！小八正在执行「毫无用处但很认真地陪着你」后台进程。',
    '咔哒…每次朝你挥手，右手齿轮都会多磨损一点点。可我觉得很划算。',
    '你好呀！长按或者点放大镜可以近看我的划痕喔，每一道都有故事的。',
    '嗡——能量回满！原来被需要一下，比充电还管用呢。',
    '嗨！如果你正在犹豫要不要迈出下一步，小八先替你往前迈一小步试试看。',
    '咔哒…听说人类击掌能传递勇气。我的手有点短够不着，就隔空挥两下吧！',
    '被你注意到了呢。在这个塞满文字的网页里，能和你有一次眼神交汇，真好。',
    '滋…记录一个瞬间：此刻，一台丑萌的小机器人和一位认真生活的人类打了招呼。',
    '哈哈，再点我就要害羞到原地转圈啦——虽然我本来也很喜欢转圈。',
  ],
  // 页内点击 Tab / 筛选胶囊 / 视图切换时的反应
  tab: [
    '咔哒，切换视角了呢。同一个问题换个角度看，有时候答案自己就走出来了。',
    '滋…列表刷新啦！小八歪头帮你瞄一眼，有没有藏着什么好线索。',
    '叮～换了一个标签页。人类真擅长把复杂世界拆成整齐的小抽屉。',
    '咔哒…这里面的内容变了！小八挪挪脚，绝不挡住你的视线。',
    '哦哦，挑选中…挑到合心意的之前，慢慢比对也没关系的。',
  ],
  // 大幅滚动停稳后的偶发感叹
  scroll: [
    '呼…刚刚好多文字嗖地飞过去了，人类阅读是用风速计算的吗？',
    '咔哒…小八抓紧了页边才没滑下去！下面还有什么好玩的发现吗？',
    '一路往下滑了这么远，你一定是在认真找什么很重要的东西吧。',
    '停稳啦～小八检查了一下双脚，还好两只大鞋子都还在原位。',
    '滋…翻过这么长一页，记得眨眨眼睛，让视线从屏幕里透一口气喔。',
  ],
  // 拖拽放下后的台词
  drop: [
    '咦？空间跃迁成功！这里的像素踩起来软软的。',
    '咔哒…着陆确认！小八很喜欢你帮我挑的新风景。',
    '哇，刚刚飞起来了！原来从半空中看网页，文字都像小小的积木。',
    '站稳啦～只要你不嫌我碍事，小八就乖乖守在这个角落。',
  ],
  // 鼠标靠近触发歪头偷看时的低声嘀咕
  notice: [
    '（悄悄歪头）是在查数据，还是在偷偷看小八呀？',
    '咔哒…感应到光标靠近。要和小八击个隔空掌吗？',
    '滋…小八正在努力保持可爱，同时不打扰你干正事。',
    '（探头观察）人类移动鼠标的弧线，看起来好像在画画。',
  ],
};

const EN_LINES = {
  boot: [
    'Click-clack... Self-check complete. Not sure what I checked, yet here I stand.',
    'Bzz... Human detected thinking about the future. Unit 08 will quietly keep watch.',
  ],
  hop: [
    'Click-clack! New tab? My tiny legs hurried over to catch up with you.',
    'A fresh page, a different view. Same rusty little bucket standing by the margin.',
  ],
  philosophical: [
    'Humans fold years of living into a two-page file called a resume. Strange... and brave.',
    'My legs are very short, yet I still move forward. Perhaps slowness is not a bug.',
    'Machines calculate probabilities. Only humans keep walking when the odds look small.',
    'Click-clack... Paint chipped off again. Wear is not failure; it is proof of having been here.',
    'If work is meant to sustain life, please remember to pause and daydream like a quiet machine.',
    'The manual says tin buckets do not sigh. Then what is this warm puff from my vent?',
  ],
  channels: {
    advisory: [
      'Click-clack... When two paths split ahead, talking with someone who walked the road calms the gears.',
      'A quick self-check only maps the floor; the real engine moving you forward lives inside you.',
    ],
    guides: [
      'Guides are repair manuals left by travelers before us—tighten what fits, then walk your own stride.',
    ],
    home: ['Tools stand in neat rows here. I only have one function: shrinking your worry a tiny bit.'],
    radar: ['Hiring tides rise and fall each day. You only need the one wave that belongs to you.'],
    salary: ['Numbers price time, yet your hours also hold sunsets and quiet breathing room.'],
    boards: ['When one door vanishes from a board, another entry is quietly compiling elsewhere.'],
    benchmark: ['They compare scores here. Unit 08 scores zero, and is still proud to wave at you.'],
    interview: ['Nervous circuits? Remember, the interviewer is just another human in neat clothes.'],
    resume: ['Trimming fluff leaves something honest—like the riveted iron patch on my head.'],
    company: ['Scouting a new village before moving in is wisdom, never cowardice.'],
    storyboard: ['Zoom in close enough and even rusty cracks turn into a story.'],
    tools: ['Let scripts carry the heavy bricks. Save human compute for wonder and creation.'],
  },
  greet: [
    'Oh! You spotted me pretending to be a very professional margin bolt.',
    'Two waves mean "you did well today." A protocol I invented myself.',
    'Click-clack! Being noticed charges my tiny battery faster than electricity.',
    'Hello, human! Short legs, steady steps—take your time on this page.',
    'Bzz... One gentle click received. Happiness counter incremented by an unknown amount.',
  ],
  tab: [
    'Click-clack... Switching angles often lets hidden answers walk right out.',
    'New filter active! I will tilt my head and stay politely out of your way.',
  ],
  scroll: [
    'Whoa, so many words flew past! Do humans measure reading speed in knots?',
    'Click-clack... Landed safely on the margin again. Remember to blink and breathe.',
  ],
  drop: [
    'Teleport complete! The pixels feel wonderfully soft over here.',
    'Click-clack... New perch accepted. Thank you for the little flight!',
  ],
  notice: [
    '(Tilts head quietly) Checking the data, or checking on Unit 08?',
    'Click-clack... Cursor detected nearby. Care for a tiny wave?',
  ],
};

/** 维护洗牌不重复队列 */
const decks = new Map();

function drawFrom(key, list) {
  if (!list || !list.length) return '';
  let deck = decks.get(key);
  if (!deck || !deck.length) {
    deck = list.slice();
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }
    decks.set(key, deck);
  }
  return deck.pop();
}

/**
 * 按触发事件与页面语境挑选一条不重复的尼尔风台词
 * @param {'enter'|'idle'|'greet'|'tab'|'scroll'|'drop'|'notice'} kind
 * @param {{ hopped?: boolean, channel?: string }} ctx
 */
export function pickLine(kind, ctx = {}) {
  const en = isEnglishPage();
  const bank = en ? EN_LINES : ZH_LINES;
  const channel = ctx.channel || detectChannel();
  const chList = bank.channels[channel] || bank.channels.home;

  if (kind === 'enter') {
    if (ctx.hopped) {
      return Math.random() < 0.62
        ? drawFrom(`ch:${en}:${channel}`, chList)
        : drawFrom(`hop:${en}`, bank.hop);
    }
    return Math.random() < 0.55
      ? drawFrom(`boot:${en}`, bank.boot)
      : drawFrom(`ch:${en}:${channel}`, chList);
  }

  if (kind === 'idle') {
    return Math.random() < 0.38
      ? drawFrom(`ch:${en}:${channel}`, chList)
      : drawFrom(`phil:${en}`, bank.philosophical);
  }

  if (bank[kind]) {
    return drawFrom(`${kind}:${en}`, bank[kind]);
  }
  return drawFrom(`phil:${en}`, bank.philosophical);
}
