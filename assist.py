"""Only serialize model content after structural validation. No execution."""
import ast, re, zipfile
from io import BytesIO
from roles import slide_count

def format_for(j,who):
    if who!=j['target'] or (who==5 and len(j['steps'])>1):return ''
    t=j['text']
    if who==5 and re.search(r'PPT|幻灯片|演示文稿|presentation',t,re.I) and re.search('制作|创建|生成|导出|create|generate',t,re.I):
        return 'slides'
    if who==1 and re.search('python',t,re.I) and re.search('源码|zip|打包|下载',t,re.I):
        return 'python'
    return ''

def direction(j,kind):
    if kind=='slides':
        language='All slide titles, bodies and notes MUST be written in English. No Chinese characters.' if re.search('英文|English',j['text'],re.I) else ''
        return (language+f"制作 {slide_count(j['text'])} 页，slides 数组每一项提供 title 短标题、body 一句正文、notes 讲者备注。"
                "只生成演示，忽略其他文件要求。每页分别介绍一个主题，禁止页码、空白页，避免杜撰数据，保持用户要求的语言。")
    if kind=='python':
        return ('只生成源码，忽略演示文稿要求。Return two strings. source must begin with def and contain a complete Python 3 function, without tests. assertion must start with assert and compare a call of this function to a concrete expected value. '
                '保留缩进与换行，不用 Markdown，禁止联网、调用命令和访问本地文件。')
    return ''

def render(j,kind,body):
    if kind=='slides':
        from artifacts import slides
        rows=[]
        for line in body.splitlines():
            if not line.strip():continue
            cells=[s.strip() for s in re.split(r'[|｜]',line.strip().strip('|'))]
            if len(cells)!=3 or not all(cells):raise ValueError('模型幻灯片结构不完整，请重试')
            rows.append((*cells,'text'))
        if len(rows)!=slide_count(j['text']) or len({r[0] for r in rows})!=len(rows):
            raise ValueError('模型幻灯片缺页或标题重复，请重试')
        return 'slides.pptx',slides(j,generated=rows)
    if kind=='python':
        code=re.sub(r'^\x60{3}(?:python|py)?\s*|\s*\x60{3}$','',body.strip())
        try:tree=ast.parse(code)
        except SyntaxError:raise ValueError('模型源码无法解析，请重试')
        if not any(isinstance(s,ast.FunctionDef) for s in tree.body) or not any(isinstance(s,ast.Assert) for s in tree.body):
            raise ValueError('源码缺少函数或断言，请重试')
        if any(isinstance(n,(ast.Import,ast.ImportFrom)) or
               isinstance(n,ast.Name) and n.id in {'eval','exec','compile','open','__import__'} for n in ast.walk(tree)):
            raise ValueError('仅支持无外部依赖的 Python 文件')
        buf=BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('main.py',code+'\n')
            z.writestr('README.md','# Python\n\nGenerated locally. Syntax and presence of a test checked only. Review before running in an isolated environment.\n\n'+j['text'])
        with zipfile.ZipFile(BytesIO(buf.getvalue())) as z:
            if z.testzip() or z.read('main.py').decode()!=code+'\n':raise ValueError('源码压缩包损坏')
        return 'python.zip',buf.getvalue()
def check(kind,raw,j):
    if kind=='python':
        with zipfile.ZipFile(BytesIO(raw)) as z:
            if z.testzip() or set(z.namelist())!={'main.py','README.md'}:raise ValueError('Python 项目不完整')
            code=z.read('main.py').decode()
        tree=ast.parse(code)
        names={n.name for n in tree.body if isinstance(n,ast.FunctionDef)}
        tests=[n for n in tree.body if isinstance(n,ast.Assert)]
        if not names or not any(isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id in names for n in tests for c in ast.walk(n)):
            raise ValueError('缺少对所交付函数的调用断言')
        wanted=re.search(r'(?:实现|名为|函数名为?|named)\s*([a-zA-Z_]\w*)',j['text'],re.ASCII)
        if wanted and wanted[1] not in names:raise ValueError('未保留指定函数名')
        signature=re.search(r'(?:实现|函数名为?|名为|named)\s*([a-zA-Z_]\w*)\s*\(([\w,\s]*)\)',j['text'],re.ASCII)
        if signature:
            expected=[v.strip() for v in signature[2].split(',') if v.strip()]
            fn=next((n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==signature[1]),None)
            if not fn or [arg.arg for arg in fn.args.args]!=expected or fn.args.vararg or fn.args.kwarg or fn.args.kwonlyargs or fn.args.posonlyargs:
                raise ValueError('函数参数名或顺序与原要求不符，未交付')
            if '返回' in j['text'] and not any(isinstance(n,ast.Return) and n.value is not None for n in ast.walk(fn)):
                raise ValueError('函数缺少返回值，未交付')
    elif kind=='slides':
        from pptx import Presentation
        deck=Presentation(BytesIO(raw))
        if len(deck.slides)!=slide_count(j['text']):raise ValueError('页数不符')
        titles=set()
        for slide in deck.slides:
            if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame.text.strip():raise ValueError('缺少备注')
            title=slide.shapes[2].text.strip()
            if not title or title in titles:raise ValueError('标题空白或重复')
            titles.add(title)
            if re.search('英文|English',j['text'],re.I) and re.search(r'[\u4e00-\u9fff]',slide.notes_slide.notes_text_frame.text):
                raise ValueError('英文演示含非英文正文或备注，请重试')

def edit_slide(raw,s):
    from pptx import Presentation
    deck=Presentation(BytesIO(raw))
    slide=deck.slides[s['page']-1]
    match=re.search(r'(标题|正文|内容)?改[为成]\s*(.+)',s['change'])
    if not match:raise ValueError('请提供新的标题或正文')
    new=re.split(r'[,，。]\s*(?:其他|其它|其余)',match[2])[0].strip().rstrip('。')
    if not new:raise ValueError('标题或正文不能为空')
    field=slide.shapes[2] if match[1]=='标题' else slide.shapes[-2]
    if len(new)>(42 if match[1]=='标题' else 120):raise ValueError('文字过长，请缩短后再试')
    old=field.text
    paragraph=field.text_frame.paragraphs[0]
    paragraph.runs[0].text=new
    for run in paragraph.runs[1:]:run.text=''
    if s.get('kind')!='briefing':slide.notes_slide.notes_text_frame.text=slide.notes_slide.notes_text_frame.text.replace(old,new)
    buf=BytesIO()
    deck.save(buf)
    with zipfile.ZipFile(BytesIO(raw)) as a,zipfile.ZipFile(buf) as b:
        for n in range(1,len(deck.slides)+1):
            if n==s['page']:continue
            for name in (f'ppt/slides/slide{n}.xml',f'ppt/notesSlides/notesSlide{n}.xml'):
                if a.read(name)!=b.read(name):raise ValueError('检测到非目标页变化，已中止')
    if new not in [sh.text for sh in Presentation(buf).slides[s['page']-1].shapes if sh.has_text_frame]:raise ValueError('单页回读失败')
    return buf.getvalue(),f'第 {s["page"]} 页 · {old} → {new}。其余页面及备注与原文件逐字节一致。'
