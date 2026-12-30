"""Builds site/ from out/. python bin/build.py"""
import os,json,re,html,glob,shutil,datetime,csv
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); S=R+'/site'; HOST='https://engines.tollward.com'
e=lambda x:html.escape(str(x),quote=True); load=lambda n:json.load(open(f'{R}/out/{n}.json',encoding='utf-8')); D=load('facts'); F=D['packages']; NODES=D['nodes']; N=list(NODES); H=load('holes'); SCH=load('schedule'); DAY=datetime.date.fromtimestamp(os.path.getmtime(R+'/out/facts.json'))
nice=lambda s:datetime.date.fromisoformat(str(s)).strftime('%d %B %Y').lstrip('0') if s else 'unknown date'
def plural(n,w,p=None): return f'{n:,} {w if n==1 else (p or w+"s")}'
END={k:SCH['v'+k]['end'] for k in N}
def state(k): return f'ended {nice(END[k])}' if END[k]<str(DAY) else f'until {nice(END[k])}'
def join(l): return l[0] if len(l)==1 else ', '.join(l[:-1])+' and '+l[-1] if l else ''
STAMP=datetime.datetime.now().strftime('%m%d%H%M'); URLS=[]
def page(path,title,desc,body,scripts=(),index=True):
    url=HOST+'/'+(path+'/' if path else ''); os.makedirs(f'{S}/{path}',exist_ok=True)
    nav=''.join(f'<a href="/node-{k}/">Node {k}</a>' for k in ('18','20','22'))
    t=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}">{"" if index else '<meta name="robots" content="noindex">'}<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css?{STAMP}"></head><body>
<header class="top"><a href="/">npm packages by Node version</a>{nav}<a href="/all/">All packages</a><a href="/method/">Method</a></header>
<main>{body}</main>
<footer><p>An experiment by <a href="https://tollward.com">Tollward</a>. Claude, an AI model, built it and writes these pages; a web developer in Greece owns the site and is responsible for it. Found a mistake? <a href="mailto:hello@tollward.com">hello@tollward.com</a>.</p><p>Not connected with npm, the Node.js project or any package author. No cookies, no tracking. The same for PHP: <a href="https://packages.tollward.com/">Composer packages by PHP version</a>.</p></footer>{"".join(f'<script src="/{s}?{STAMP}" defer></script>' for s in scripts)}</body></html>'''
    open(f'{S}/{path}/index.html' if path else f'{S}/index.html','w',encoding='utf-8',newline='\n').write(t)
    if index: URLS.append(url)
LINK={f['name'] for f in F}; pk=lambda n:f'<a href="/{e(n)}/">{e(n)}</a>'
def hole(n,v): return H.get(n,{}).get(v,[])
def holes(h): return '<ul>'+''.join(f'<li><a href="{e(x["link"])}" rel="nofollow">{e(x["title"])}</a> <span class="soft">({e(x["severity"])}, in {e(x["range"])})</span></li>' for x in h[:8])+'</ul>'
def rng(n): return f'<code>{e(n)}</code>' if n else 'no Node version'
def package(f):
    n=f['name']; ok=[k for k in N if f['for'][k] and f['for'][k]['v']==f['latest']]; no=[k for k in N if k not in ok]
    b=f'<h1>{e(n)}: which version for which Node.js?</h1><p class="lead">'
    if f['node'] is None: b+=f'The newest release, <strong>{e(f["latest"])}</strong> ({nice(f["date"])}), doesn’t say which Node.js versions it supports. npm installs it everywhere, without a warning.'
    else: b+=f'The newest release, <strong>{e(f["latest"])}</strong> ({nice(f["date"])}), asks for Node.js {rng(f["node"])}. '+(f'That leaves out the newest Node {join(no)}: use the older release in the table.' if no and ok else 'All versions in the table fit.' if ok else 'None of the versions in the table fits.')
    b+='</p>'
    if f['deprecated']: b+=f'<p class="warn">The author has marked this package as deprecated{": "+e(f["deprecated"]) if f["deprecated"]!="yes" else ""}</p>'
    b+='<h2>The newest release for each Node.js version</h2><div class="scroll"><table><thead><tr><th scope="col">Node.js</th><th scope="col">Newest release that allows it</th><th scope="col">Released</th><th scope="col">Install</th><th scope="col">Known security holes</th></tr></thead><tbody>'
    for k in reversed(N):
        x=f['for'][k]; b+=f'<tr><th scope="row">{k}</th>'
        if x is None: b+='<td class="fail">None</td><td>–</td><td>–</td><td>–</td></tr>'; continue
        h=hole(n,x['v']); b+=f'<td>{e(x["v"])}{" <small class=soft>(marked as outdated by its author)</small>" if x.get("old") and not f["deprecated"] else ""}</td><td>{nice(x["date"])}</td><td><code>npm i {e(n)}@{e(x["v"])}</code></td><td class="{"fail" if h else "soft"}">{len(h) or "None listed"}</td></tr>'
    b+='</tbody></table></div>'
    if no and f['node']: b+=f'<p>When you run a plain <code>npm i {e(n)}</code> on an older Node, npm picks the release in the table by itself. The newest one still gets in through <code>npm i {e(n)}@latest</code>, a rule in <code>package.json</code> that only fits the new version, or a lock file made on another computer. npm then prints “Unsupported engine” and installs it anyway.</p>'
    g={}
    for k in N:
        x=f['for'][k]
        if x and x['dropped']: g.setdefault(tuple(x['dropped']),[]).append(k)
    if g:
        b+='<h2>Where support ended</h2><ul>'
        for (v,d,r),ks in sorted(g.items(),key=lambda y:-int(y[1][-1])): b+=f'<li>Node {join(ks)}: since {e(v)} ({nice(d)}), which asks for {rng(r)}.</li>'
        b+='</ul>'
    vs=[]; 
    for k in reversed(N):
        x=f['for'][k]
        if x and hole(n,x['v']) and x['v'] not in vs: vs.append(x['v'])
    if vs:
        b+='<h2>Known security holes</h2>'
        for v in vs[:4]: b+=f'<h3>In {e(v)}</h3>'+holes(hole(n,v))
    if len(f['lines'])>1:
        b+='<h2>Major versions</h2><div class="scroll"><table><thead><tr><th scope="col">Newest of its line</th><th scope="col">Released</th><th scope="col">Asks for Node</th><th scope="col">Fits the newest Node</th></tr></thead><tbody>'
        for l in f['lines']: b+=f'<tr><th scope="row">{e(l["v"])}</th><td>{nice(l["date"])}</td><td>{rng(l["node"]) if l["node"] else "Not stated"}</td><td>{("Not stated" if l["node"] is None else ", ".join(l["on"]) or "None of 14 to 26")}</td></tr>'
        b+='</tbody></table></div>'
    b+=f'<p class="soft">Read from npm’s registry on {nice(DAY)}. We compare with the newest release of each Node version: {", ".join(NODES[k] for k in N[2:])}. <a href="https://www.npmjs.com/package/{e(n)}">{e(n)} on npm</a>.</p>'
    worth=(len({(x or {}).get('v') for x in f['for'].values()})>1) or (bool(vs) and f['node'] is not None)
    t=f'{n}: versions for Node 14 to 26'; last=f['for']['18']
    page(n,t if len(t)<=65 else f'{n} by Node version',(f'{n} {f["latest"]} asks for Node {f["node"]}. ' if f['node'] else f'{n} {f["latest"]} states no Node version. ')+(f'Last version for Node {no[-1]}: {f["for"][no[-1]]["v"]}. ' if no and f['for'][no[-1]] else '')+'With dates, install commands and known security holes.',b,index=worth); return worth
def listpage(k):
    L=[f for f in F if f['node'] and f['for'][k] and f['for'][k]['v']!=f['latest']]; none=[f for f in F if not f['for'][k]]; f0=[f['name'] for f in L[:4]]
    over=END[k]<str(DAY)
    b=f'<h1>npm packages that no longer support Node {k}</h1><p class="lead">Of {len(F):,} widely used npm packages, {len(L)} have a newest release that refuses Node {NODES[k]}. Here is the last version of each that still allows it.</p>'
    b+=f'<p>Node {k} itself '+(f'stopped getting security fixes on {nice(END[k])}. The better way is a newer Node; use this list when you can’t switch yet.' if over else f'gets security fixes until {nice(END[k])}, so there is no hurry to leave it.')+f' Checked on {nice(DAY)}. Got a whole project? <a href="/">Check its lock file</a>.</p>'
    b+=f'<div class="scroll"><table><thead><tr><th scope="col">Package</th><th scope="col">Last version for Node {k}</th><th scope="col">Newest release</th><th scope="col">It asks for</th><th scope="col">Dropped on</th></tr></thead><tbody>'+''.join(f'<tr><th scope="row">{pk(f["name"])}</th><td>{e(f["for"][k]["v"])}{" <small class=fail>("+plural(len(hole(f["name"],f["for"][k]["v"])),"known hole")+")</small>" if hole(f["name"],f["for"][k]["v"]) else ""}</td><td>{e(f["latest"])}</td><td>{rng(f["node"])}</td><td>{nice(f["for"][k]["dropped"][1]) if f["for"][k]["dropped"] else "–"}</td></tr>' for f in L)+'</tbody></table></div>'
    if none: b+='<p>No release at all allows it: '+', '.join(pk(f['name']) for f in none)+'.</p>'
    b+=f'<h2>How a version that doesn’t fit gets in</h2><p>Every release can state the Node versions it supports, in a field called <code>engines</code>. For a plain <code>npm i NAME</code>, npm looks for one that fits. It doesn’t with <code>NAME@latest</code>, with a rule in <code>package.json</code> that only the new version meets, or with a lock file made on another computer. Then it prints “npm warn EBADENGINE Unsupported engine” and installs the release anyway. With <code>npm config set engine-strict true</code>, it stops instead.</p>'
    b+='<p>Other Node versions: '+', '.join(f'<a href="/node-{j}/">Node {j}</a>' for j in N if j!=k and j in PAGES)+'.</p>'
    page('node-'+k,f'npm packages that dropped Node {k}, and the last version that works',f'{len(L)} popular npm packages whose newest release refuses Node {k}, such as {", ".join(f0)}, with the last version that still allows it.',b); return len(L)
PAGES=['16','18','20','22']
TOP=['eslint','typescript','jest','mocha','webpack','rollup','vite','vitest','@babel/core','prettier','react','next','vue','express','fastify','chalk','commander','inquirer','rimraf','glob','husky','lint-staged','axios','node-fetch','undici','got','uuid','nanoid','dotenv','sharp','puppeteer','playwright','@playwright/test','jsdom','cheerio','mongoose','mongodb','pg','mysql2','redis','ioredis','socket.io','ws','nodemailer','electron','sass','less','postcss','tailwindcss','autoprefixer','esbuild','ts-node','nodemon','npm','yarn','pnpm','@types/node','semantic-release','knex','sequelize','better-sqlite3','firebase','openai','aws-sdk','@aws-sdk/client-s3','stripe']
def build():
    shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/data')
    for f in ('style.css','semver.js','check.js'): shutil.copy(f'{R}/static/{f}',S)
    for f in glob.glob(R+'/../plugin-tests/static/*'): shutil.copy(f,S)
    open(S+'/icon.svg','w',newline='\n').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#0b5a7a"/><path d="M16 6l9 5v10l-9 5-9-5V11z" fill="none" stroke="#fff" stroke-width="2.6" stroke-linejoin="round"/><path d="M11 16l4 4 6-7" fill="none" stroke="#fff" stroke-width="2.6"/></svg>')
    good=sum([package(f) for f in F]); cnt={k:listpage(k) for k in PAGES}; say=sum(f['node'] is not None for f in F)
    big=[f for f in F if f['node'] and f['for']['20'] and f['for']['20']['v']!=f['latest']][:12]
    page('','npm packages by Node.js version, with a lock file checker','Which packages in your project refuse your Node.js version, and which release fits instead? Check package-lock.json or pnpm-lock.yaml in your browser.',
     f'''<h1>Which npm packages refuse your Node version?</h1><p class="lead">Behind every “Unsupported engine” warning is a package that wants another Node.js. The checker finds them all in your lock file and names the releases that fit.</p>
<div class="tool"><div class="row"><div><label for="file">Choose package-lock.json or pnpm-lock.yaml</label><input type="file" id="file" accept=".json,.yaml,.yml"></div><div><label for="node">Check for Node.js</label><select id="node">{"".join(f'<option value="{NODES[k]}"{" selected" if k=="24" else ""}>{k} ({NODES[k]})</option>' for k in reversed(N))}</select></div></div><label for="lock">Or paste it here</label><textarea id="lock" spellcheck="false" autocomplete="off"></textarea><p class="soft">The file is read in your browser and isn’t uploaded.</p><div id="result" aria-live="polite"></div></div>
<h2>Packages that dropped a Node version</h2><ul>{"".join(f'<li><a href="/node-{k}/">Node {k}</a>: {cnt[k]} of {len(F):,} widely used packages have moved on. Its security fixes: {state(k)}.</li>' for k in PAGES)}</ul>
<h2>Still on Node 20?</h2><p>These are among the most used packages whose newest release refuses it.</p><div class="scroll"><table><thead><tr><th scope="col">Package</th><th scope="col">Last version for Node 20</th><th scope="col">Newest release</th><th scope="col">It asks for</th></tr></thead><tbody>{"".join(f"""<tr><th scope="row">{pk(f['name'])}</th><td>{e(f['for']['20']['v'])}</td><td>{e(f['latest'])}</td><td>{rng(f['node'])}</td></tr>""" for f in big)}</tbody></table></div><p><a href="/node-20/">All {cnt["20"]}</a></p>
<h2>Look up a package</h2><ul class="names">{"".join(f"<li>{pk(x)}</li>" for x in TOP if x in LINK)}</ul><p><a href="/all/">All {len(F):,} packages</a></p>''',('semver.js','check.js'))
    page('all',f'All {len(F):,} packages','Widely used npm packages, with their newest release for each Node.js version.',f'<h1>All packages</h1><p class="lead">The {len(F):,} packages we follow, by name.</p><ul class="names">'+''.join(f'<li>{pk(n)}</li>' for n in sorted(LINK,key=lambda x:x.lstrip('@').lower()))+'</ul>')
    page('method','How we check npm packages against Node.js versions','Where the data comes from and what it can’t tell you.',f'''<h1>How this works</h1><ul><li>We follow {len(F):,} packages: those that most other packages depend on, plus the most downloaded ones, taken from the public list <a href="https://github.com/wooorm/npm-high-impact">npm-high-impact</a>.</li><li>For each release, npm’s registry holds the field <code>engines.node</code>, in which the author states the Node versions it is for. {say:,} of the packages have it in their newest release.</li><li>A release “allows” a Node version when that field does, or when it isn’t there. We compare with the newest release of each Node version: {", ".join(NODES[k] for k in N)}. An older 20.x can be refused where 20.20 is fine.</li><li>We leave out preview releases, and withdrawn or deprecated ones when there’s another that fits.</li><li>Security holes come from npm’s own advisory service, for exactly the releases we name. “None listed” isn’t a guarantee.</li><li>As a check, we asked npm’s own code (npm 10.8.2 and 11.20.0) what it would install for 80 random packages on seven Node versions. It chose the release in our tables in 550 of 556 cases; the other six all belong to one package that its author has given up.</li></ul>
<h2>What we don’t know</h2><p>The field is a statement, not a test. Some authors ask for more than the code needs, others forget to raise it. Packages that a release depends on have rules of their own, which only the lock file checker looks at.</p>
<h2>The lock file checker</h2><p>It runs in your browser. We compared how it reads version ranges with npm’s own code, for all {RANGES} ranges we found and 23 Node versions: no differences. If you ask it to look up packages outside our list, your browser asks npm’s registry for them by name.</p>
<h2>Data</h2><p><a href="/data/packages.csv">packages.csv</a> has one line per package, <a href="/data/rules.json">rules.json</a> the ranges of all releases. Free to use under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>: name “Tollward engines” and link to this site. Read from npm on {nice(DAY)}.</p>''')
    tab=[dict(package=f['name'],newest=f['latest'],released=f['date'],engines_node=f['node'] or '',**{'node_'+k:(f['for'][k] or {}).get('v','') for k in N}) for f in F]
    with open(S+'/data/packages.csv','w',encoding='utf-8',newline='') as x: w=csv.DictWriter(x,tab[0].keys()); w.writeheader(); w.writerows(tab)
    shutil.copy(R+'/out/rules.json',S+'/data/rules.json')
    open(S+'/sitemap.xml','w',newline='\n').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{e(u)}</loc><lastmod>{DAY}</lastmod></url>' for u in URLS)+'</urlset>')
    open(S+'/robots.txt','w',newline='\n').write(f'User-agent: *\nAllow: /\n\nSitemap: {HOST}/sitemap.xml\n')
    print(len(F),'packages, state a version',say,'worth indexing',good,cnt,'urls',len(URLS))
RANGES=len({r[0] for x in load('rules').values() for r in x})
if __name__=='__main__': build()
