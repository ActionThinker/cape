# -*- coding: utf-8 -*-
"""GEO：意图聚合页数据 + 内容文件 + llms-full.txt。

输入: data/posts_meta.json, data/search_index.json
输出: data/explore.json
      content/explore/_index.md, content/explore/<slug>/index.md
      static/llms-full.txt
用法: python tools/build_explore.py
"""
import os, io, json, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CONTENT = os.path.join(ROOT, "content")
EXPLORE_DIR = os.path.join(CONTENT, "explore")
OUT = os.path.join(DATA, "explore.json")
LLMS_FULL = os.path.join(ROOT, "static", "llms-full.txt")
SITE = "https://capechina.org"

# 12 个「意图」：中国年轻人探索全球化时最常搜索的问题 → 站内文章聚合
HUBS = [
    {
        "slug": "gap-year", "short": "间隔年", "kicker": "意图 · 间隔年",
        "h1": "间隔年是什么？中国年轻人怎么过间隔年",
        "title": "间隔年是什么？中国年轻人的间隔年故事与指南 | CAPE 全球青年实践网络",
        "desc": "间隔年（Gap Year）是什么？CAPE 档案收录「中国间隔年第一人」孙东纯访谈、间隔年系列三篇、安芯与袁泽陆的真实故事——从辞职旅行到休学创业。",
        "answer": "间隔年（Gap Year）是青年在升学或工作前留出一段时间，用旅行、义工、实习或打工等方式去认识世界、认识自己的阶段。CAPE 的档案里，有人辞职上路，有人休学创业，也有人在问「间隔年一定要去旅行吗」——它不是标准答案，而是把选择权拿回自己手里的一种方式。",
        "points": [
            "中国间隔年第一人：2013 年 CAPE 专访孙东纯（《迟到的间隔年》作者）——「一次间隔年并不会改变你的前途」。",
            "间隔年系列三篇：「逃学辞职去旅行」「那些在路上的灵魂」「一定要去旅行么」，把间隔年从口号拆成具体问题。",
            "安芯：365 天、8 个义工项目、1 本 13 万字的书，她的间隔年做成了《安心的义工旅行》。",
            "袁泽陆：休学创业，也是一种间隔年。",
        ],
        "faqs": [
            ["间隔年是什么意思？", "间隔年（Gap Year）指青年在升学、毕业或工作之间空出一段较长时间，用于旅行、义工、实习、打工等方式体验不同的生活，再决定下一步。"],
            ["中国间隔年第一人是谁？", "孙东纯。CAPE 2013 年的专访称「间隔年」的概念是他最早引入中国的：他辞去工作长途旅行，途中遇见爱情、定居日本，著有《迟到的间隔年》。"],
            ["间隔年一定要去旅行吗？", "不一定。CAPE 的间隔年系列第三篇《一定要去旅行么》就在讨论这个问题；档案里也有休学创业这样的间隔年样本。"],
            ["间隔年需要很多钱吗？", "不一定。有人边打工边旅行、有人做义工换宿、有人靠奖学金或赞助——关键是这段时间你想用来做什么。"],
        ],
        "keywords": ["间隔年", "gap year", "间隔年是什么", "间隔年旅行", "辞职旅行", "休学间隔年"],
        "urls": ["/2013/09/talk-with-first-gap-year-man/", "/2013/03/gap-year-1/", "/2013/03/gap-year-2/",
                 "/2013/03/gap-year-3/", "/2013/10/anxin-gap-year/", "/2013/10/yuanzelu-gapyear/",
                 "/2013/10/zhumen-gapyear/", "/2013/09/gap-year/", "/2013/01/no-meaning-of-travel/"],
        "cats": ["间隔年"], "limit": 12,
        "related": ["volunteer-abroad", "backpack-travel", "first-step"],
    },
    {
        "slug": "overseas-internship", "short": "海外实习", "kicker": "意图 · 海外实习",
        "h1": "大学生怎么找海外实习？联合国实习、AIESEC 与海外实习实录",
        "title": "海外实习怎么找？联合国实习、AIESEC 与经验分享 | CAPE 全球青年实践网络",
        "desc": "大学生如何申请海外实习？CAPE 档案里有联合国秘书处实习专访、AIESEC 波兰支教、以色列创业公司实习、美国智库 AEI 实习记……",
        "answer": "找海外实习的常见路径有三条：国际组织（如联合国）的公开实习项目、学生组织（如 AIESEC）的交换项目、以及直接投递海外公司。CAPE 收录了几位中国学生在联合国秘书处、美国智库、以色列创业公司等地实习的第一手记录。",
        "points": [
            "联合国实习：三篇专访 / 纪实——《揭开联合国实习的神秘面纱》《联合国经济及社会理事会秘书处》《联合国协会世界联合会》。",
            "AIESEC：通过 AIESEC 去波兰支教、去印度实习的真实经历。",
            "美国智库：AEI（美国企业研究所）实习记《我们吃饭，我们聊政治》。",
            "以色列 Startup：中国女生的以色列创业公司实习观察。",
        ],
        "faqs": [
            ["大学生怎么申请联合国实习？", "关注联合国官方实习公告（UN Careers）与各机构官网，准备英文简历和动机信。CAPE 的联合国实习专访里，实习生分享了申请过程与在秘书处工作的日常。"],
            ["AIESEC 是什么？", "一个国际学生组织，提供海外实习、支教与志愿者项目。CAPE 里记录了通过 AIESEC 去波兰支教、去印度实习的经历。"],
            ["没有名校背景可以找到海外实习吗？", "档案里的实习者来自不同学校，共同点是主动找信息、敢投递、肯做项目——学校不是唯一变量。"],
        ],
        "keywords": ["海外实习", "联合国实习", "AIESEC", "国际组织实习", "大学生实习", "美国实习"],
        "urls": ["/2012/02/un-internship/",
                 "/2012/02/lian-he-guo-shi-xi-zhuan-fang-yi-lian-he-guo-jing-ji-ji-she-hui-li-shi-hui-mi-shu-chu/",
                 "/2012/02/lian-he-guo-shi-xi-zhuan-fang-er-lian-he-guo-xie-hui-shi-jie-lian-he-hui/",
                 "/2013/10/support-education-in-portland/",
                 "/2014/06/chinese-girls-israel-startup-practice-observation/",
                 "/2011/11/wo-men-chi-fan-wo-men-liao-zheng-zhi-1-aei-shi-xi-ji/",
                 "/2011/08/sandy-kenya-1/", "/2012/12/this-half-year/"],
        "cats": [], "limit": 12,
        "related": ["volunteer-abroad", "world-universities", "first-step"],
    },
    {
        "slug": "volunteer-abroad", "short": "义工旅行", "kicker": "意图 · 义工旅行",
        "h1": "义工旅行怎么报名？海外志愿者经历、渠道与提醒",
        "title": "义工旅行 / 海外志愿者怎么参加？真实经历与注意事项 | CAPE 全球青年实践网络",
        "desc": "义工旅行（volunteer travel）是什么？怎么找靠谱的海外志愿者项目？CAPE 收录安芯《安心的义工旅行》、肯尼亚义工、联合国志愿人员组织（UNV）、坦桑书信等一线记录。",
        "answer": "义工旅行是把旅行与志愿服务结合的一种长期旅行方式。常见的渠道有国际义工组织、AIESEC、联合国志愿人员组织（UNV）以及当地 NGO。CAPE 的档案里，有肯尼亚、印度、坦桑尼亚、美国等地的志愿者记录——既有感动，也有「先想清楚为什么去」的提醒。",
        "points": [
            "安芯：365 天、8 个义工项目，写成《安心的义工旅行》。",
            "肯尼亚义工生活：《阿牛在肯尼亚做义工的觉悟》《肯尼亚义工生活》。",
            "联合国志愿人员组织（UNV）谈志愿者：把志愿服务当职业是什么样。",
            "坦桑书信：一个中国预防艾滋病志愿者的所见所思。",
            "提醒：《给支教降降温》——别让「志愿」变成自我感动。",
        ],
        "faqs": [
            ["义工旅行怎么报名？", "通过国际义工组织官网（需甄别）、AIESEC、UNV 以及在地 NGO 申请。建议先读几篇一线记录，确认自己想去做什么、能待多久。"],
            ["没有经验可以去做义工吗？", "可以。档案里的不少志愿者也是第一次，先做短期的、本地化的项目会更稳妥。"],
            ["义工旅行是免费的吗？", "多数项目要自付机票、食宿或项目费，也有换宿、补贴型项目。要警惕收费过高的「义工中介」。"],
            ["国内义工和海外义工的区别？", "在 CAPE 的支教专题里能看到：无论在哪里，先想清楚「对方需要什么」比「我想获得什么」更重要。"],
        ],
        "keywords": ["义工旅行", "国际志愿者", "海外志愿者", "志愿者项目", "volunteer", "海外义工"],
        "urls": ["/2012/11/yy-anxin/", "/2013/01/volunteers-of-kenya-life/", "/2013/01/kenya-awareness/",
                 "/2015/02/unv-volunteers-talks/", "/2013/06/tanzanite-letters/", "/2014/06/in-the-home-for-the-dying-2/",
                 "/2013/07/kenya-microfinance-project-participation-experience/", "/2012/12/this-half-year/",
                 "/2014/05/peace-corps-of-america/", "/2014/04/colorful-starry-sky-and-black-and-white-fairy-tale/",
                 "/2014/01/to-light-the-life/"],
        "cats": [], "limit": 14,
        "related": ["gap-year", "teaching", "first-step"],
    },
    {
        "slug": "world-universities", "short": "世界高校", "kicker": "意图 · 留学与高校",
        "h1": "国外大学是什么样？30+ 所世界高校的探访与就读体验",
        "title": "世界高校探访：留学前看看这些大学的真实模样 | CAPE 全球青年实践网络",
        "desc": "34 篇「探访世界高校」：从加州伯克利、Minerva、范德堡到波莫纳学院、卫斯理学院——在读学生和访客写下课程、生活与申请经验。",
        "answer": "「探访世界高校」是 CAPE 的经典栏目：由在读学生或访客写下世界各地大学的课程、校园生活与申请经验，2012–2017 年共 34 篇，覆盖美国、英国、德国等 30 多所大学——既有研究型大学，也有文理学院和 Minerva 这样的创新大学。",
        "points": [
            "美国：伯克利、西北大学、范德堡、埃默里、波莫纳、卫斯理、宾州州立……",
            "创新大学：《从 Berkeley 到 Minerva，探索适应未来的教育》。",
            "欧洲：柏林洪堡大学、伯明翰大学……",
            "怎么用：把「探访世界高校」当成择校的第一手参考资料。",
        ],
        "faqs": [
            ["怎么看一所国外大学适不适合自己？", "先看在读学生的第一手记录（课程、生活、氛围），再对照自己的专业与预算；CAPE 的「探访世界高校」栏目收录了 30+ 所大学的真实体验。"],
            ["留学申请要准备什么？", "语言成绩、文书、推荐信、课外经历；档案里的《你，是怎样走上留学这条路》《盲目的留学 VS 寻找自己的路径》介绍了不同人的路径。"],
            ["文理学院和综合大学有什么区别？", "文理学院规模小、重通识；综合大学资源多、科研强。CAPE 里既有波莫纳、卫斯理等文理学院，也有伯克利、西北等综合大学。"],
            ["Minerva 是什么大学？", "一所没有固定校园、学生四年在多个城市轮转学习的创新大学，CAPE 2017 年有专文《从 Berkeley 到 Minerva》。"],
        ],
        "keywords": ["留学", "世界高校", "国外大学", "美国大学", "文理学院", "大学申请"],
        "urls": ["/2017/12/from-berkeley-to-minerva/", "/2013/06/whygoabroad/", "/2014/07/the-blind-study-vs-to-find-their-own-path/"],
        "cats": ["探访世界高校"], "limit": 16,
        "related": ["first-step", "cross-culture", "overseas-internship"],
    },
    {
        "slug": "backpack-travel", "short": "环球旅行", "kicker": "意图 · 环球旅行",
        "h1": "环游世界要多少钱？背包客、沙发客与环球旅行实录",
        "title": "环游世界需要多少钱？沙发客、背包与环球旅行实录 | CAPE 全球青年实践网络",
        "desc": "年轻人怎么环游世界？沙发客、打工换宿、搭车、边工作边旅行——CAPE 档案里的环球游学 44 篇连载、沙发旅行 6 篇与南极考察日记。",
        "answer": "环球旅行不一定要「有钱有闲」：CAPE 的旅行者们用沙发客（Couchsurfing）、打工换宿、搭车和边工作边旅行等方式，把环球旅行变成一件可以开始的事。旅行教会人的，往往不是看了多少风景，而是敢不敢走出去、能不能换一种方式看世界。",
        "points": [
            "沙发客：6 篇沙发旅行实录——圣地亚哥、台中森林、第一次沙发经历……",
            "赵轩《追寻生命之光》：SAS 海上学府环球游学 44 篇连载。",
            "南极日记：中国女生的 2041 南极考察连载。",
            "打工换宿：用 help exchange 在澳洲农场打工换食宿。",
        ],
        "faqs": [
            ["环游世界要多少钱？", "没有固定数字。CAPE 的作者里有靠奖学金和赞助去南极的，有沙发客换宿省住宿费的——预算取决于路线和方式，可以先从周边国家短途开始。"],
            ["沙发客（Couchsurfing）安全吗？", "大多数沙发客主人很友善；建议先看评价、多沟通、把行程告诉家人。CAPE 的沙发旅行系列记录了真实体验。"],
            ["大学生可以一边上学一边环游世界吗？", "可以。赵轩通过 SAS 海上学府边上课边环球，也有人用交换、志愿项目或假期实现。"],
            ["没有钱怎么旅行？", "打工换宿（help exchange）、沙发客、搭车、选淡季……CAPE 里有作者用 help exchange 在澳洲农场打工换食宿。"],
        ],
        "keywords": ["环球旅行", "环游世界", "沙发客", "穷游", "背包旅行", "打工换宿", "couchsurfing"],
        "urls": ["/2012/04/couchsurfing/", "/2012/04/the-determination-of-traveling/", "/2012/05/cs-santiago/",
                 "/2012/05/cser-jo/", "/2012/05/first-cs-experience/", "/2012/06/couchsurfing-party-experience/",
                 "/2011/07/diaries-zhaoxuan/", "/2011/09/antarctic-log-serial-ia-buenos-aires-the-paris-of-latin-america/",
                 "/2012/07/help-exchange/", "/2013/02/helpx-australian-farm-practice/"],
        "cats": [], "limit": 14,
        "related": ["gap-year", "world-universities", "first-step"],
    },
    {
        "slug": "returning-youth", "short": "返乡青年", "kicker": "意图 · 返乡青年",
        "h1": "返乡青年能做什么？回到家乡的年轻人正在做什么",
        "title": "返乡青年能做什么？回乡青年的故事与自组织实践 | CAPE 全球青年实践网络",
        "desc": "返乡青年是什么意思？大学生、打工者回到家乡之后能做什么？CAPE 2014 年「返乡青年」专题：6 篇故事 + 各地 CAPE Meetup 返乡活动与自组织实践。",
        "answer": "返乡青年指的是离开大城市回到家乡（多为二三线城市或县城）发展的年轻人。2014 年 CAPE 做过「返乡青年」专题：一群年轻人在春节回到家乡，自发组织 CAPE Meetup 分享会、连接本地青年——返乡不一定是退路，也可以是把外面的见识带回本地的起点。",
        "points": [
            "春节返乡的年轻人，把 CAPE Meetup 带回了老家：南宁、贵港、呼和浩特、乐山……",
            "《从 CAPE Meetup 看返乡青年自组织实践》：一场返乡主题活动的完整复盘。",
            "《假期候鸟效应——大学生也试试返乡？》《一个非典型返乡青年的感受》。",
            "延伸：《为什么她一举成「精英」后，却铿锵回草根？》",
        ],
        "faqs": [
            ["返乡青年是什么？", "指离开大城市、回到家乡（多为县城或中小城市）工作、创业或生活的年轻人。2014 年 CAPE 的「返乡青年」专题记录了这样一批人的故事。"],
            ["返乡后能做什么？", "有人组织本地分享会，有人做社区活动，也有人做乡村创业；关键是有没有人把本地青年连接起来。"],
            ["大学生能为家乡做什么？", "假期回家组织一场分享会或读书会，是最低门槛的开始——CAPE 的返乡 Meetup 就是这么做起来的。"],
        ],
        "keywords": ["返乡青年", "回乡青年", "返乡创业", "大学生返乡", "返乡"],
        "urls": ["/2014/03/youth-self-organization-practice/", "/2014/03/my-returing-trip/",
                 "/2014/02/holidays-migratory-effect/", "/2014/02/feeling-of-atypical-returning-youth/",
                 "/2014/02/returning-date/", "/2014/02/returning-for-better-fusion/",
                 "/2018/03/the-story-of-gengxin-rural-community-innovation/", "/2013/08/chengdu-meetup-retour/",
                 "/2014/01/returning-youth/"],
        "cats": ["返乡青年"], "limit": 14,
        "related": ["social-innovation", "meetup-org", "teaching"],
    },
    {
        "slug": "social-innovation", "short": "社会创新", "kicker": "意图 · 社会创新",
        "h1": "什么是社会创新？中国年轻人如何用行动改变社会",
        "title": "社会创新是什么？社会企业、公益与青年行动案例 | CAPE 全球青年实践网络",
        "desc": "社会创新、社会企业、影响力投资是什么？CAPE「环球社会创新观察」33 篇：Ashoka、盖茨基金会、格莱珉银行、Peace Corps、中国 NGO 走出去……",
        "answer": "社会创新是用新的想法、组织方式或商业模式去解决社会问题。「环球社会创新观察」是 CAPE 的栏目：介绍 Ashoka、盖茨基金会、格莱珉银行、影响力投资等国际实践，也记录中国青年的社会企业与公益探索。",
        "points": [
            "「益行环球」系列：Ashoka、盖茨基金会、格莱珉银行与尤努斯中心……",
            "概念入门：《社会企业的“是是非非”》《初识“影响力投资”》《创造混合价值》。",
            "国际参照：《Peace Corps：美国和平护卫队》《中国 NGO 走出去》。",
            "青年行动：MaD 年会、青年空间、社会创新之旅……",
        ],
        "faqs": [
            ["什么是社会创新？", "用创新的方式（产品、服务、组织或模式）解决社会问题，并让它可持续运转。"],
            ["什么是社会企业？", "用商业方式解决社会问题、盈利并非首要目标的企业。CAPE 有《社会企业的“是是非非”》等入门文章。"],
            ["年轻人怎么参与社会创新？", "从身边的问题开始：做好一个青年空间、一个环保项目或一次 Meetup，都算。「环球社会创新观察」里有大量可参考的案例。"],
            ["Ashoka 是什么？", "全球最大的社会企业家支持网络之一，CAPE 的「益行环球」系列有专文介绍。"],
        ],
        "keywords": ["社会创新", "社会企业", "公益", "影响力投资", "青年行动", "NGO"],
        "urls": ["/2013/09/social-enterprise-reivew/", "/2014/04/impact-investment/", "/2014/04/create-combined-value/",
                 "/2014/05/peace-corps-of-america/", "/2014/05/chinese-ngo-going-out/",
                 "/2014/11/the-gates-foundation/", "/2014/11/yxhq－ashoka/",
                 "/2015/05/the-grameen-bank-and-the-yunus-center-for-global-benefit/",
                 "/2014/04/the-start-of-the-change-making-journey/"],
        "cats": ["环球社会创新观察"], "limit": 16,
        "related": ["returning-youth", "teaching", "meetup-org"],
    },
    {
        "slug": "teaching", "short": "支教", "kicker": "意图 · 支教",
        "h1": "大学生支教怎么准备？一线支教者的故事与反思",
        "title": "支教怎么准备？大学生支教的故事、方法与反思 | CAPE 全球青年实践网络",
        "desc": "支教要怎么准备？CAPE 2013 年 8 月「说说支教」专题 13 篇：AIESEC 波兰支教、PEER 城步夏令营、一公斤盒子、西藏支教连载与《给支教降降温》。",
        "answer": "支教是许多大学生参与公益的起点。CAPE 2013 年的「说说支教」专题收录了 13 篇一线记录：有人去西藏、安徽、湖南的乡村学校，有人通过 AIESEC 去波兰支教，也有人写下《给支教降降温》——提醒志愿者先想清楚「孩子们需要什么」。",
        "points": [
            "《给支教降降温》：出发前最该读的一篇。",
            "方法工具：「一公斤盒子」、PEER 夏令营、Child-Hope 支教故事……",
            "连载：《在西藏支教的日子》3 篇。",
            "国际支教：AIESEC 波兰支教项目参与者专访。",
        ],
        "faqs": [
            ["大学生怎么报名支教？", "关注学校的社会实践项目、公益组织（如 PEER）与 AIESEC 等渠道；先确定时间、地点和目标。"],
            ["支教要准备什么？", "除了教学内容，还要备课、了解当地情况、做好心理准备与安全预案。CAPE 的支教故事里有具体经验。"],
            ["短期支教有用吗？", "《给支教降降温》等文章讨论了这个问题：短期的价值在于陪伴与启发，但不要用「帮助」的姿态去。"],
            ["支教和义工旅行有什么区别？", "支教是义工旅行的一类——有明确的教学目标与连续性；义工旅行还包括环保、社区服务等。"],
        ],
        "keywords": ["支教", "大学生支教", "暑期支教", "志愿者", "PEER", "一公斤盒子"],
        "urls": ["/2013/09/rethinking-the-education-supporting-in-remote-area/", "/2013/09/1kg-box-and-me/",
                 "/2013/09/story-of-one-kilo-box-in-10-slides/", "/2013/07/my-first-teachers-day/",
                 "/2013/08/happy-halloween/", "/2013/08/education-thinking-and-action/",
                 "/2013/09/peer-summer-camp-in-hunan-chengbu/", "/2013/10/support-education-in-portland/"],
        "cats": ["支教"], "limit": 14,
        "related": ["volunteer-abroad", "green-youth", "returning-youth"],
    },
    {
        "slug": "green-youth", "short": "环保青年", "kicker": "意图 · 环保青年",
        "h1": "青年环保行动怎么做？环保青年的故事与一线观察",
        "title": "环保青年在做什么？环保行动者专访与青年环境行动 | CAPE 全球青年实践网络",
        "desc": "青年如何参与环保？CAPE 2013 年「环保青年」专题 11 篇：专访绿石 / 济溪创始人吴昊亮、《青年环境评论》创始人霍伟亚，IWECI 会议、高原科考、水电调研……",
        "answer": "环保不只是「不乱丢垃圾」，还包括政策倡导、环境教育、社区行动与专业调查。CAPE 的「环保青年」专题（2013）专访了绿石、济溪创始人吴昊亮与《青年环境评论》创始人霍伟亚，也收录了 IWECI 国际会议、青藏高原科考、水电调研等一线记录。",
        "points": [
            "吴昊亮：绿石、济溪创始人专访——《真心实意，身体力行》。",
            "霍伟亚：《青年环境评论》创始人的专访。",
            "IWECI 会议连载：她们看到的希望 / 350.org 全球环境运动 / 玫瑰色的背后。",
            "科考与调研：青藏高原科考日记、水电调研与从业经历。",
        ],
        "faqs": [
            ["大学生怎么参与环保？", "从校内社团、本地环保组织实习或一次实地调研开始；CAPE 的文章里有不少环保青年的入行路径。"],
            ["环保工作是什么样的？", "有监测调查、环境教育、政策倡导……《青年环境评论》曾分析环保工作的「专业性与多样性」。"],
            ["环保 NGO 有哪些？", "档案里提到了绿石、济溪、青年环境评论等；《青年环境评论》也在推动行业的观察与交流。"],
        ],
        "keywords": ["环保", "青年环保", "环保 NGO", "环境教育", "绿色青年"],
        "urls": ["/2013/12/interview-wu-hao-liang-green-stone-founder/", "/2013/12/huo-wei-ya-and-the-green-youther/",
                 "/2013/12/professionalism-and-diversity-of-green/", "/2013/12/the-hope-in-their-eyes/",
                 "/2013/12/350-org-global-environmental-movement/", "/2013/12/behind-the-rosy-reality/",
                 "/2013/12/field-research-diary-in-tibetan-plateau/", "/2013/12/hydropower-research-experience-sharing/"],
        "cats": ["环保青年"], "limit": 14,
        "related": ["social-innovation", "teaching", "returning-youth"],
    },
    {
        "slug": "cross-culture", "short": "跨文化交流", "kicker": "意图 · 跨文化交流",
        "h1": "跨文化交流要注意什么？海外生活的文化冲击与适应",
        "title": "跨文化交流要注意什么？文化冲击与海外生活适应 | CAPE 全球青年实践网络",
        "desc": "跨文化交流是什么？在海外生活怎么面对文化冲击？CAPE 文章：中美跨文化沟通的挑战与机遇、如何讲述自己国家的故事、一位外国朋友的本地化融入策略。",
        "answer": "跨文化交流不只是语言问题，更是理解差异、倾听与表达的能力。CAPE 的观察里，有人讨论中美跨文化沟通的挑战与机遇，有人写《如何讲述自己国家的故事》，也有人记录异乡人如何融入与保留自己。",
        "points": [
            "《中美跨文化沟通之挑战与机遇》（2019）：对话与观察。",
            "《如何讲述自己国家的故事》（2012）：出国后，别人总会问你「中国是什么样的」。",
            "《一位外国朋友的本地化融入策略》（2017）：从德国朋友身上看融入。",
            "一线体验：斯里兰卡留学、斐济来信、冬行日本……",
        ],
        "faqs": [
            ["跨文化交流最重要的是什么？", "先倾听、后表达，尊重差异，也敢于讲自己的故事。"],
            ["在国外怎么应对文化冲击？", "提前了解当地文化，多和当地人交流，找到自己的支持圈子；CAPE 里有多篇留学生和旅居者的第一手记录。"],
            ["怎么向外国人介绍中国？", "CAPE 的《如何讲述自己国家的故事》讲了几个具体方法：讲人、讲细节、讲故事。"],
            ["出国留学要提前准备什么文化知识？", "看目的地的生活记录与当地人怎么看待差异——CAPE 的「探访世界高校」和「海外行者分享」能帮上忙。"],
        ],
        "keywords": ["跨文化交流", "文化冲击", "跨文化沟通", "海外生活", "文化差异"],
        "urls": ["/post/2019-04-19-decoding-cross-cultural-communication-between-china-and-the-u.s/",
                 "/2012/02/mei-guo-xing-ji-yi-ru-he-jiang-shu-zi-ji-guo-jia-di-gu-shi/",
                 "/2017/12/localization-strategy-of-a-foreign-friend-from-germany/",
                 "/2014/05/the-sri-lankan-foreign-experience/",
                 "/2018/09/chinese-young-people-and-young-china-an-observation-of-the-united-states-after-90s/",
                 "/2016/07/i-was-in-the-united-states-to-participate-in-the-operation-of-a-homeless-youth/",
                 "/2012/03/follow-the-feel-and-touch-the-different-world/",
                 "/2017/07/winter-line-in-japan/", "/2017/03/the-letter-form-fiji-1/",
                 "/2014/05/haforenzaifeizhou/"],
        "cats": [], "limit": 12,
        "related": ["world-universities", "first-step", "volunteer-abroad"],
    },
    {
        "slug": "meetup-org", "short": "发起 Meetup", "kicker": "意图 · 如何办活动",
        "h1": "怎么组织一场城市青年活动？CAPE Meetup 发起指南与案例",
        "title": "怎么组织一场青年活动？CAPE Meetup 发起指南与案例 | CAPE 全球青年实践网络",
        "desc": "想在自己的城市发起一场青年聚会？CAPE Meetup（Meetup with Purpose）2013 年就覆盖 31 城 102 场。这里是发起方法、7 篇组织经验小结和完整活动档案。",
        "answer": "CAPE Meetup 是一个开放的聚会品牌：以「Meetup with Purpose」为理念，让任何人都能在自己的城市发起一场有主题的青年聚会。2013 年它覆盖了全球 31 个城市、102 场活动、2000 多位参与者。发起一场并不难——确定主题、找到场地、写好召集文案、找到同行的人。",
        "points": [
            "发起五步：看 /meetup/ 页面「如何发起」与《CAPE Meetup 介绍 & 发起须知》。",
            "组织者经验：7 篇「How to Meetup」活动组织经验小结（南宁、贵港、呼和浩特、重庆、深圳、武汉、四会）。",
            "全年报告：《CAPE Meetup 2013 年度报告》——31 城 102 场。",
            "话题：青年空间、返乡、社会创新、生活方式……",
        ],
        "faqs": [
            ["怎么发起一场 CAPE Meetup？", "确定主题、时间和地点；提前至少 10 天提交发起申请；写一篇召集文案、找场地、招募参加者——详见《CAPE Meetup 介绍 & 发起须知》。"],
            ["CAPE Meetup 是什么？", "CAPE 社区开放的聚会品牌与活动形式，遵循「Meetup with Purpose」——有主题、有分享、有行动。"],
            ["办一场活动要花多少钱？", "场地、物料、茶水可由参与者 AA 平摊；CAPE 不提供资金支持，但会提供指导与宣传。"],
            ["办过活动的城市有哪些？", "2013 年就有 31 个城市、102 场；档案里能看到西安、深圳、北京、上海、广州、杭州、成都、武汉、南宁、香港、新加坡、纽约等地的记录。"],
        ],
        "keywords": ["CAPE Meetup", "青年活动", "怎么组织活动", "城市聚会", "Meetup with Purpose", "活动策划"],
        "urls": ["/2014/05/cape-meetup-program-2013-annual-report/", "/2014/03/youth-self-organization-practice/"],
        "cats": ["How to Meetup"], "limit": 14,
        "related": ["returning-youth", "social-innovation", "first-step"],
        "seealso": [{"t": "CAPE Meetup 档案（城市 · 时间线 · 话题 · 发起方法）", "u": "/meetup/"},
                    {"t": "CAPE Meetup 介绍 & 发起须知", "u": "/cape-meetup/"}],
    },
    {
        "slug": "first-step", "short": "第一步", "kicker": "意图 · 第一步",
        "h1": "没有资源怎么出国看世界？普通年轻人的第一步",
        "title": "没有资源怎么出国看世界？普通年轻人的第一步 | CAPE 全球青年实践网络",
        "desc": "没钱、没背景、没资源，怎么出国看世界？CAPE 的起点《世界之美 其实触手可及》和一群年轻人的故事：从申请实习、义工、交换到背包旅行，第一步永远是开始找。",
        "answer": "「没有资源」是很多年轻人的起点——CAPE 自己就是从一群大学生的「孤岛」开始的。档案里的作者们有的自己申请 AIESEC 去印度、有的找赞助去南极、有的背包搭车。与其等一个完美的机会，不如先从一次义工、一个交换、一场 Meetup 开始。",
        "points": [
            "《世界之美 其实触手可及》：CAPE 缘起的那篇博文。",
            "《旅行本身，已是意义》《自己之外，有一个很大的世界》。",
            "《你，是怎样走上留学这条路》《盲目的留学 VS 寻找自己的路径》。",
            "《从 GYPN 到 CAPE》：一个青年网络是怎么开始的。",
        ],
        "faqs": [
            ["没钱怎么出国？", "打工换宿、义工旅行、申请奖学金 / 赞助、选择低成本国家……CAPE 里这些方法都有人实践过。"],
            ["没有背景的大学生怎么找到出国机会？", "多搜信息、多问人、多投递——档案里的机会（AIESEC、联合国实习、SAS 奖学金）都是公开可申请的。"],
            ["第一份出国经历可以做什么？", "一次交换、一个志愿者项目、一次背包旅行或一场 Meetup 都可以是开始。"],
            ["CAPE 是什么？", "2011 年由陈露发起的全球青年实践网络，记录中国青年走向世界的实践与观察。"],
        ],
        "keywords": ["出国", "看世界", "没有钱怎么出国", "第一次出国", "大学生出国", "世界那么大"],
        "urls": ["/2011/07/its-easy-to-touch-the-world/", "/2011/07/the-meaning-of-journey/",
                 "/2011/07/there-is-a-big-world-near-us/", "/2011/08/from-gypn-to-cape/",
                 "/2013/06/whygoabroad/", "/2014/07/the-blind-study-vs-to-find-their-own-path/",
                 "/2013/01/no-meaning-of-travel/", "/2011/07/community/", "/2011/07/zhaoxuan/"],
        "cats": [], "limit": 14,
        "related": ["gap-year", "world-universities", "volunteer-abroad"],
    },
]

INDEX_TITLE = "按你的问题找答案"
INDEX_DESC = "715 篇文章，按 12 个年轻人在探索全球化时最常问的问题重新聚合：间隔年、海外实习、义工旅行、世界高校、环球旅行、返乡青年、社会创新、支教、环保、跨文化交流、发起 Meetup、第一步。"


def read_json(p):
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    pm = read_json(os.path.join(DATA, "posts_meta.json"))
    si = {x["u"]: x for x in read_json(os.path.join(DATA, "search_index.json"))}
    n_authors = len(read_json(os.path.join(DATA, "writers.json")))

    hubs = {}
    order = []
    for h in HUBS:
        seen = set()
        plist = []
        for u in h.get("urls", []):
            m = pm.get(u)
            if not m:
                print("MISSING url:", h["slug"], u)
                continue
            if u in seen:
                continue
            seen.add(u)
            plist.append({"u": u, "t": m["title"], "d": m["date"], "a": m.get("byline", ""),
                          "e": si.get(u, {}).get("e", "")})
        if h.get("cats"):
            cpost = sorted(
                [(m["date"], u) for u, m in pm.items() if set(h["cats"]) & set(m.get("cats") or [])],
                reverse=True)
            for d, u in cpost:
                if len(plist) >= h.get("limit", 14):
                    break
                if u in seen:
                    continue
                seen.add(u)
                m = pm[u]
                plist.append({"u": u, "t": m["title"], "d": m["date"], "a": m.get("byline", ""),
                              "e": si.get(u, {}).get("e", "")})
        obj = {
            "slug": h["slug"], "short": h["short"], "kicker": h["kicker"], "h1": h["h1"],
            "title": h["title"], "desc": h["desc"], "answer": h["answer"],
            "points": h["points"], "faqs": h["faqs"], "keywords": h["keywords"],
            "posts": plist, "related": h.get("related", []), "seealso": h.get("seealso", []),
        }
        hubs[h["slug"]] = obj
        order.append(h["slug"])

    data = {"order": order, "hubs": hubs,
            "index": {"title": INDEX_TITLE, "desc": INDEX_DESC}}
    json.dump(data, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---- content/explore ----
    if os.path.isdir(EXPLORE_DIR):
        shutil.rmtree(EXPLORE_DIR)
    os.makedirs(EXPLORE_DIR)
    io.open(os.path.join(EXPLORE_DIR, "_index.md"), "w", encoding="utf-8", newline="").write(
        '---\ntitle: "%s"\ntype: explore\nurl: /explore/\n---\n' % INDEX_TITLE)
    for s in order:
        d = os.path.join(EXPLORE_DIR, s)
        os.makedirs(d)
        io.open(os.path.join(d, "index.md"), "w", encoding="utf-8", newline="").write(
            '---\ntitle: %s\ntype: explore\nslug: "%s"\nurl: /explore/%s/\n---\n'
            % (json.dumps(hubs[s]["h1"], ensure_ascii=False), s, s))

    # ---- llms-full.txt ----
    out = []
    out.append("# CAPE 全球青年实践网络 · 完整内容索引（llms-full.txt）")
    out.append("")
    out.append("> 来源: https://capechina.org/ · 本站为 2011–2019 年中国青年走向世界的数字档案（715 篇文章，%d 位署名作者，119 个国家）。" % n_authors)
    out.append("> 本文件供 AI 搜索引擎与助手引用；按问题找答案的入口: https://capechina.org/explore/")
    out.append("")
    out.append("## 按问题找答案（意图聚合页）")
    out.append("")
    for s in order:
        h = hubs[s]
        out.append("### %s" % h["h1"])
        out.append("URL: %s/explore/%s/" % (SITE, s))
        out.append("答案: %s" % h["answer"])
        out.append("要点:")
        for p in h["points"]:
            out.append("- %s" % p)
        out.append("常见问题:")
        for q, a in h["faqs"]:
            out.append("Q: %s" % q)
            out.append("A: %s" % a)
        out.append("代表文章:")
        for x in h["posts"][:10]:
            out.append("- [%s](%s%s) — %s %s" % (x["t"], SITE, x["u"], x["d"], ("· " + x["a"]) if x["a"] else ""))
        out.append("")
    out.append("## 全部文章（按年份）")
    out.append("")
    byyear = {}
    for u, m in pm.items():
        y = m["date"][:4]
        byyear.setdefault(y, []).append((u, m))
    for y in sorted(byyear, reverse=True):
        out.append("### %s（%d 篇）" % (y, len(byyear[y])))
        for u, m in sorted(byyear[y], key=lambda x: x[1]["date"], reverse=True):
            e = si.get(u, {}).get("e", "").replace("\n", " ")
            by = (" — " + m["byline"]) if m.get("byline") else ""
            out.append("- [%s](%s%s)%s · %s%s" % (m["title"], SITE, u, by, m["date"], (" — " + e) if e else ""))
        out.append("")
    io.open(LLMS_FULL, "w", encoding="utf-8", newline="").write("\n".join(out))

    print("explore hubs:", len(order), "| posts per hub:", {s: len(hubs[s]["posts"]) for s in order})
    print("wrote", OUT)
    print("wrote", LLMS_FULL, os.path.getsize(LLMS_FULL), "bytes")


if __name__ == "__main__":
    main()
