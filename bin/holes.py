"""Known security holes in the releases we name, from npm's own advisory service. python bin/holes.py"""
import json,os,subprocess
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); F=json.load(open(R+'/out/facts.json',encoding='utf-8'))['packages']
want={f['name']:sorted({f['latest']}|{x['v'] for x in f['for'].values() if x}) for f in F}; out={}; names=list(want)
# one question per version, so that every answer belongs to one release: the n-th version of each package goes into batch n
jobs=[]
for i in range(max(map(len,want.values()))):
    part={n:[v[i]] for n,v in want.items() if len(v)>i}; k=list(part)
    jobs+=[{n:part[n] for n in k[j:j+400]} for j in range(0,len(k),400)]
def ask(b):
    r=subprocess.run(['curl','-sf','--compressed','--ssl-no-revoke','-m','90','-H','Content-Type: application/json','--data-binary','@-','https://registry.npmjs.org/-/npm/v1/security/advisories/bulk'],input=json.dumps(b).encode(),capture_output=True)
    if r.returncode: raise SystemExit(f'no answer ({r.returncode})')
    return b,json.loads(r.stdout)
with ThreadPoolExecutor(4) as ex:
    for b,a in ex.map(ask,jobs):
        for n,l in a.items():
            if n in b and l: out.setdefault(n,{})[b[n][0]]=[dict(title=x['title'],link=x['url'],severity=x['severity'],range=x['vulnerable_versions']) for x in l]
json.dump(out,open(R+'/out/holes.json','w',encoding='utf-8'),ensure_ascii=False); print(len(jobs),'questions,',len(out),'packages with a hole in a release we name')
