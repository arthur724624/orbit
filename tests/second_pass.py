"""Further retests only for the roles touched since the first follow-up. One service at a time."""
from followup import retry,SERVICE
import sys,re
if __name__=='__main__':
    tag=sys.argv[1]
    if not re.fullmatch('[a-zA-Z0-9-]+',tag):raise ValueError('tag')
    results=[]
    with SERVICE:
        for mode in ('2b','4b'):
            for series in ('legacy','raw'):
                good=retry(mode,series,'f01-'+series+'-'+mode,tag,[1,3,4,6])
                print('exit',series,mode,0 if good else 2,flush=True)
                results.append(good)
        good=retry('auto','auto','f01-auto-auto',tag)
        results.append(good)
        print('exit auto',0 if good else 2,flush=True)
    if not all(results):sys.exit(2)