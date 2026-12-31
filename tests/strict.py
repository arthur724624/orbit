"""Internal holdout v1. Keep the historical scorer separate and unchanged."""
import ast,re
from decimal import Decimal

def compact(s):return re.sub(r'\s+','',s).replace('−','-')
def same_expr(a,b):
    def tree(s):
        obj=ast.parse(s.strip(),mode='eval')
        node=obj.body
        if isinstance(node,ast.IfExp) and isinstance(node.test,ast.Compare):
            t=node.test
            if len(t.ops)==1 and isinstance(t.ops[0],ast.NotEq) and isinstance(t.left,ast.Name) and isinstance(t.comparators[0],ast.Constant) and t.comparators[0].value==0:
                node.test=t.left
        return ast.dump(obj)
    try:return tree(a)==tree(b)
    except (ValueError,SyntaxError,RecursionError):return False

def exact_number(s,ref):
    def parts(v):
        match=re.fullmatch(r'(RM|USD)?([+-]?\d+(?:\.\d+)?)(%|个百分点|/月)?',compact(v))
        if match:return match[1],Decimal(match[2]),match[3]
    return bool(parts(ref) and parts(s)==parts(ref))

def affirmative(t):
    return bool(re.search('一致|无误|通过|正确|相符',t) and not re.search('不|未|否|错|矛盾|冲突|并非|有误',t))

def verdict(kind,ref,text,tool=False):
    s=text.strip()
    if kind=='chain':return re.split(r'\s*(?:→|->|、|,|，)\s*',s)==ref
    if kind=='ast':return same_expr(s,ref)
    if kind=='clarify':return bool(re.search(ref,s))
    if kind=='time':
        return re.findall(r'\d{4}-\d\d-\d\d \d\d:\d\d',s.replace('T',' '))==ref.split('/') and not re.search('已写入|已创建',s)
    if kind=='number':
        if tool:s=s.splitlines()[0].split('=')[-1].split('÷')[-1].strip()
        return exact_number(s,ref)
    if kind=='audit':return list(map(compact,re.split('→|->|改为|应为',s)))==list(map(compact,ref))
    if kind=='titles':
        v=s.split('|')
        return len(set(v))==len(v)==3 and all(0<len(x.strip())<=12 and r in x and not re.search(r'\d',x) for x,r in zip(v,ref))
    if kind=='team':
        # Require the two final quantities, no unsupported unit or competing conclusion.
        values=re.findall(r'(?<![\d.,+-])(?:RM|USD)?-?\d+\.\d\d%?(?![\d.])',compact(s))
        if tool:
            return all(v in values for v in ref) and '复核' in s and not re.search('未通过|复核失败',s)
        return values[-2:]==ref and len(values)==2 and not re.search('不一致|错误|并非',s)
    if kind in ('exact','cite'):return compact(s)==compact(ref)
    raise ValueError(kind)

def legacy_strict(check,answers):
    from ai_cases import score
    if not answers:return False
    kind,ref=check
    s=answers[-1]
    if kind=='ast':return same_expr(s,ref)
    if kind=='number':return exact_number(s,str(ref))
    if kind=='cite':return verdict('cite',ref[0]+' ['+str(ref[2])+']',s)
    if kind=='team':
        if len(answers)!=4 or not affirmative(answers[2]):return False
        for x in answers[1:]:
            nums=re.findall(r'[+-]?\d+(?:\.\d+)?%?',x.replace('−','-'))
            if not nums or not exact_number(nums[-1],str(ref)):return False
    return bool(score(check,answers))