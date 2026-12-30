"""What npm says about each package: versions, the Node versions they ask for, dates. Keeps only that. python bin/fetch.py   (out/meta; delete to refresh)"""
import os,json,subprocess,time,urllib.parse
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); names=json.load(open(R+'/out/names.json',encoding='utf-8')); bad=[]
def one(n):
    f=R+'/out/meta/'+n.replace('/','~')+'.json'
    if os.path.exists(f): return
    for i in range(3):
        r=subprocess.run(['curl','-sfL','--compressed','--ssl-no-revoke','-m','90','-A','package-engines-check (you@example.com)','https://registry.npmjs.org/'+urllib.parse.quote(n,safe='@')],capture_output=True)
        if r.returncode==0: break
        time.sleep(2)
    else: bad.append(n); return
    d=json.loads(r.stdout); t=d.get('time',{}); vs=[]
    for v,x in d.get('versions',{}).items():
        e=x.get('engines'); e=e.get('node') if isinstance(e,dict) else next((s[4:].strip() for s in e if isinstance(s,str) and s.startswith('node')),None) if isinstance(e,list) else e if isinstance(e,str) else None
        vs.append([v,e if isinstance(e,str) else None,t.get(v,'')[:10],1 if x.get('deprecated') else 0])
    l=d.get('versions',{}).get(d.get('dist-tags',{}).get('latest'),{}); rep=d.get('repository'); rep=rep.get('url','') if isinstance(rep,dict) else rep or ''
    json.dump(dict(name=n,latest=d.get('dist-tags',{}).get('latest'),desc=(d.get('description') or '')[:300],deprecated=l.get('deprecated') or '',type=l.get('type') or '',repo=rep if isinstance(rep,str) else '',versions=vs),open(f,'w',encoding='utf-8'),ensure_ascii=False)
t=time.time()
with ThreadPoolExecutor(8) as ex: list(ex.map(one,names))
print('done',round(time.time()-t),'s, failed:',bad)
