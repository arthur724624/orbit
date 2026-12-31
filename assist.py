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
        return (f"制作 {slide_count(j['text'])} 页，slides 数组每一项提供 title 短标题、body 一句正文、notes 讲者备注。"
                "每页分别介绍一个主题，禁止页码、空白页，避免杜撰数据，保持用户要求的语言。")
    if kind=='python':
        return ('两个必填字符串。source 字段中用 def 编写 Python 3 函数，不包含示例调用。assertion 字段只写一行以 assert 开头的函数调用测试，给出正确的预期结果。'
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