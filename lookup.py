"""Explicit public topic lookup, no user files, redirects or proxy forwarding."""
import json, re
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode, quote

def article(topic):
    if not isinstance(topic,str) or not re.fullmatch(r'[A-Za-z\u4e00-\u9fff ()-]{2,70}',topic):
        raise ValueError('请只输入公开百科词条名，不含个人或机密信息')
    conn=HTTPSConnection('en.wikipedia.org',timeout=10)
    try:
        query=urlencode(dict(action='query',titles=topic,prop='extracts',explaintext=1,exintro=1,format='json',formatversion=2))
        conn.request('GET','/w/api.php?'+query,headers={'User-Agent':'OrbitOffice/1.0 (local classroom research)'})
        r=conn.getresponse()
        if r.status!=200:raise ValueError('Wikipedia HTTP '+str(r.status)+'，未取得正文')
        page=json.loads(r.read(500000))['query']['pages'][0]
        text=page.get('extract','').strip()
        if not text:raise ValueError('无正文，请输入准确的英文百科词条')
        return dict(name=page['title'],text=text,scope='Wikipedia 导言段落',draft=False,
                    url='https://en.wikipedia.org/wiki/'+quote(page['title'].replace(' ','_')))
    except (OSError,HTTPException,KeyError,IndexError,json.JSONDecodeError):
        raise ValueError('无法读取 Wikipedia 正文，未添加网络证据')
    finally:conn.close()
