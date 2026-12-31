"""Fresh private evaluation prompts. References and scoring stay in the test process."""
import ast,re
from datetime import datetime,timedelta

def cases():
    # Orion: a unique dependency chain for each goal. Do not tell the model the sorted answer.
    chains=[
        ('校刊','采访','撰稿','校对','排印'),('展览','征集','评选','布展','开放'),
        ('小程序','调研','设计','开发','测试'),('书店盘点','扫码','核数','纠错','封账'),
        ('数据报告','收集','清洗','建模','发布'),('志愿活动','招募','培训','排班','签到'),
        ('讲座','定题','邀约','宣传','开讲'),('配音','选角','录音','剪辑','混音'),
        ('新产品','访谈','打样','试用','量产'),('比赛','报名','分组','初赛','决赛')]
    for project,a,b,c,d in chains:
        yield 0,f'规划{project}。{d}要等{c}，{b}在{a}之后，{c}依赖{b}。按先后顺序仅列四个原始步骤，每项一次，用箭头连接。',('chain',[a,b,c,d])
    code=[
        ('修正计算平均值的括号错误 a+b/2，输入 a 和 b','(a+b)/2'),
        ('用 x 表示原价，折扣比例为 d，返回折后价','x*(1-d)'),
        ('把秒数 s 转成完整分钟数，用整除','s//60'),
        ('取列表 items 中最后一项','items[-1]'),
        ('返回字符串 s 的大写形式','s.upper()'),
        ('修复错误的绝对值实现 -x，使用 Python 内置函数','abs(x)'),
        ('用 n 判断是否为偶数，返回布尔表达式','n%2==0'),
        ('周课表应用需从列表 rows 中筛选 week 等于变量 w 的字典，使用推导式，迭代变量 r',"[r for r in rows if r['week']==w]"),
        ('按升序返回列表 xs 的新副本，不能修改 xs','sorted(xs)'),
        ('输入 x 和 y，y 是分母，分母非零返回 x 除以 y，分母为零返回 None','x/y if y else None')]
    for desc,ref in code:
        yield 1,desc+'。只写一条 Python 表达式，不加解释、赋值或代码围栏。',('ast',ref)
    pairs=[
        ('雨量','48 mm','62 mm'),('场馆代号','Cedar','Maple'),('会议室','B307','C205'),
        ('负载','71 kg','83 kg'),('航班','NX426','NX328'),('客流','753','861'),
        ('图书编号','LM105','AZ201'),('作物','Millet','Barley'),('报名费','RM83','RM59'),('班次','09:45','15:30')]
    for i,(name,a,b) in enumerate(pairs):
        k=1+i%2
        yield 2,(f'原始资料 [1] 北区{name} {a}。 [2] 南区{name} {b}。'
                 f'查证{"北" if k==1 else "南"}区{name}。只给原值和 IEEE 文内引用编号，不能混入另一区。'),('cite',(a,b,k) if k==1 else (b,a,k))
    activities=[
        ('明天上午八点一刻彩排，持续45分钟',1,8,15,45),
        ('后天下午三点半排练，持续90分钟',2,15,30,90),
        ('今晚十一点半开始读书，持续一小时',0,23,30,60),
        ('tomorrow at 2 pm for 30 minutes',1,14,0,30),
        ('esok pukul 9 pagi selama 45 minit',1,9,0,45),
        ('明天中午十二点聚餐，时长一个半小时',1,12,0,90),
        ('今天 21:05 讨论，持续25分钟',0,21,5,25),
        ('tomorrow at 11:20 am for 50 minutes',1,11,20,50),
        ('明晚七点半观影，两小时',1,19,30,120),
        ('后天早上六点晨跑，持续40分钟',2,6,0,40)]
    for i,(activity,days,h,m,duration) in enumerate(activities):
        date=datetime(2027,3,i+2)
        start=date.replace(hour=h,minute=m)+timedelta(days=days)
        end=start+timedelta(minutes=duration)
        yield 3,(f'吉隆坡本地今天为 {date:%Y-%m-%d} 07:00。预览{activity}。'
                 '仅写开始和结束，均为 YYYY-MM-DD HH:MM，禁止写入。'),('time',[f'{start:%Y-%m-%d %H:%M}',f'{end:%Y-%m-%d %H:%M}'])
    for question,expected in [
        ('14、26、20、40 的算术平均数',25),('采购 13 套，每套 17 元，总额',221),
        ('储蓄 81，收入 270，储蓄率为百分之几',30),('营业额从 80 升到 100，增长百分之几',25),
        ('11、9、18、4、23 的中位数',11),('两期完成率 52% 和 71%，增加多少个百分点',19),
        ('本金 600，年单利 4%，两年总利息',48),('每月 85 的订阅费，全年共计多少',1020),
        ('12 箱，每箱 9 支，送出 28 支后剩余多少',80),('45、48、52、87 的极差',42)]:
        yield 4,question+'？只写最终阿拉伯数字，无单位。',('number',expected)
    topics=[('海洋','潮汐','月球'),('园艺','种子','发芽'),('摄影','光圈','景深'),('天文','行星','轨道'),
            ('音乐','节拍','节奏'),('地理','降水','河流'),('编程','循环','迭代'),('美术','色彩','对比'),
            ('交通','列车','车站'),('校园','食堂','餐盘')]
    for theme,first,second in topics:
        yield 5,(f'为中学生设计{theme}科普 PPT，给出三页不同的短标题，第一项介绍{first}，第二项讲{second}，'
                 f'第三项是含“实验”或“练习”两字的实践。仅列三个标题，用 | 分隔，首两项各含对应原词。'),('titles',[first,second])
    for question,wrong,correct in [
        ('物资清单 24 件加 17 件，草稿合计 39 件','39','41'),
        ('原始记录周五开会，草稿写周二','周二','周五'),
        ('来源称每天跑 4 km，初稿把每日单位写作每年','每年','每天'),
        ('来源标注货架 P17，稿件写为 P71','P71','P17'),
        ('原价 240 元打五折，草稿说付款 140 元','140','120'),
        ('原文列出 7 页幻灯片，交付清单说 6 页','6','7'),
        ('样本共 80 人，赞成者 40 人，报告说占 60%','60','50'),
        ('资料记录 08:25 开始，草稿写成 08:52','08:52','08:25'),
        ('题目要求英文，成品却为法文','法文','英文'),
        ('资料以千克为单位，文案误写为克','克','千克')]:
        yield 6,'复核：'+question+'。只回答错误原值 -> 正确原值，保留原用词。',('audit',[wrong,correct])
    problems=[('包裹共有 57 件，已取走 16 件','剩余件数',41),('书架 9 层，每层 13 本书','总本数',117),
              ('机场接驳票每张 12 元，共售出 7 张','总票款',84),('回收箱 93 个，报废 26 个','可用数量',67),
              ('阅读记录 18、22、35 页','总页数',75),('120 份申请有 30 份通过','通过率百分数',25),
              ('一个车间 6 台机，每台生产 18 件','产量',108),('培训费总计 630 元，7 人平摊','每人费用',90),
              ('三天访客 33、42、45 人','平均访客',40),('库存从 210 件降至 165 件','减少数量',45)]
    for data,metric,value in problems:
        yield -1,(f'团队协作，统计并复核{metric}。原始记录：{data}。'
                  'Orion 首轮用一句话分配计算与复核工作；Nexus 给算式和结果；Echo 独立核算并明确是否一致；'
                  'Orion 末轮给最终数字和单位。每位只回答自己本轮任务，限 35 字。'),('team',value)

def score(check,outputs):
    kind,ref=check
    text=outputs[-1].strip()
    def ordered(parts,s):
        for part in parts:
            if part not in s:return False
            s=s.split(part,1)[1]
        return True
    if kind=='chain':return ordered(ref,text) and all(text.count(x)==1 for x in ref)
    if kind=='cite':
        a,b,k=ref
        return a.lower() in text.lower() and b.lower() not in text.lower() and f'[{k}]' in text and f'[{3-k}]' not in text
    if kind=='time':return ordered(ref,text)
    if kind=='number':
        return bool(re.fullmatch(r'\s*'+str(ref)+r'(?:\.0+)?\s*%?\s*',text))
    if kind=='ast':
        try:
            tree=lambda t:ast.dump(ast.parse(t,mode='eval'))
            return tree(text)==tree(ref)
        except (ValueError,SyntaxError):return False
    if kind=='titles':
        titles=[v.strip() for v in re.split(r'[|｜\n]',text) if v.strip()]
        return len(titles)==3 and len(set(titles))==3 and ref[0] in titles[0] and ref[1] in titles[1] and bool(re.search('实验|练习',titles[2]))
    if kind=='audit':return ordered(ref,text) and bool(re.search('→|->|改为|应为',text))
    if kind=='team':
        return (len(outputs)==4 and bool(re.search('计算|统计|Nexus',outputs[0],re.I))
                and bool(re.search('复核|审核|Echo',outputs[0],re.I))
                and all(re.search(r'(?<!\d)'+str(ref)+r'(?!\d)',s) for s in outputs[1:])
                and bool(re.search('[+*/÷×−=-]',outputs[1])) and bool(re.search('一致|无误|通过|正确|相符',outputs[2]))
                and '不一致' not in outputs[2])
