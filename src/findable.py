#!/usr/bin/env python3
"""Makes a cold.fyi guide findable. Run last, from the repo root: python3 src/findable.py
Reads src/find.json: titles (page <title>), noticed (front-page doors), headings (clearer wording, same link), also (search words), nextdoor (links to other guides).
Writes finds.json (every passage: heading, chapter, url, text) and edits the built pages. Safe to run twice."""
import glob,html,json,os,re,sys
R=os.getcwd(); H=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(f'{H}/find.json',encoding='utf-8'))
E=lambda s: html.escape(s,quote=True)
SK={'about','all','corrections','sources'}
rd=lambda p: open(p,encoding='utf-8').read()
def wr(p,s): open(p,'w',encoding='utf-8').write(s)
tx=lambda y: re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'</?(?:em|strong|a|b|i|abbr|span)\b[^>]*>','',re.sub(r'<sup.*?</sup>|<a class="anchor".*?</a>|<script.*?</script>|<svg.*?</svg>|<!--nd-->.*?<!--/nd-->','',y,flags=re.S))))).strip()
slug=lambda t: re.sub(r'[^a-z0-9]+','-',t.lower()).strip('-')[:70] or 'h'
css='<style id="find-css">'+rd(f'{H}/find.css')+'</style>'; js='<script id="find-js">'+rd(f'{H}/find.js')+'</script>'
finds=[]; bad=[]; n=dict(title=0,head=0,door=0)
allp=rd('all/index.html') if os.path.exists('all/index.html') else None
def shell(d):
    d=re.sub(r'<style id="find-css">.*?</style>|<script id="find-js">.*?</script>|<a class="find-l"[^>]*>Search</a>','',d,flags=re.S)
    d=d.replace('</head>',css+'</head>',1)
    return re.sub(r'(<button class="theme-btn")',r'<a class="find-l" href="/#find">Search</a>\1',d,count=1)
for f in sorted(glob.glob('*/index.html')):
    p=f.split('/')[0]
    if p in SK:
        if p!='all': wr(f,shell(rd(f)))
        continue
    d=rd(f)
    if p in D['titles']:
        m=re.search(r'<title>(.*?)</title>',d,re.S); suf=m[1].split(' | ',1)[1] if ' | ' in m[1] else D['name']
        t=E(D['titles'][p])+' | '+suf
        d=d.replace(m[0],f'<title>{t}</title>',1); d=re.sub(r'(<meta property="og:title" content=")[^"]*',lambda x:x[1]+t,d,count=1); n['title']+=1
    ids=set(re.findall(r'\bid="([^"]+)"',d))
    a,b=(d.find('<main'),d.find('</main>')); 
    if a<0: a,b=d.find('<h1'),d.find('<footer')
    body=d[a:b]
    def giveid(m):
        s0=s=slug(tx(m[1])); i=2
        while s in ids: s=f'{s0}-{i}'; i+=1
        ids.add(s); return f'<h3 id="{s}">{m[1]}</h3>'
    body=re.sub(r'<h3>(.*?)</h3>',giveid,body,flags=re.S)
    for old,new in D['headings'].get(p,{}).items():
        m=re.search(r'(<h3 id="'+re.escape(old)+r'"[^>]*>)(.*?)(<a class="anchor"|</h3>)',body,re.S)
        if not m: bad.append(('heading',p,old)); continue
        o=m[2]
        body=body.replace(m[0],m[1]+E(new)+m[3],1); body=re.sub(r'(<a href="#'+re.escape(old)+r'">).*?</a>',lambda x:x[1]+E(new)+'</a>',body,flags=re.S)
        if allp and o!=E(new): allp=allp.replace('>'+o+m[3],'>'+E(new)+m[3])
        n['head']+=1
    body=re.sub(r'\n?<!--nd-->.*?<!--/nd-->','',body,flags=re.S)
    for x in D['nextdoor'].get(p,[]):
        m=re.search(r'<h3 id="'+re.escape(x['at'])+r'".*?(?=<h[123][ >]|</article>|<section|<nav|<p class="fix"|\Z)',body,re.S)
        if not m: bad.append(('nextdoor',p,x['at'])); continue
        s=m[0].rstrip(); s=re.sub(r'(?:</(?:div|section)>\s*)+$',lambda q:'\0'+q[0],s); s,_,tail=s.partition('\0')
        body=body.replace(m[0],s+f'\n<!--nd--><p class="nextdoor">In <em>{E(x["name"])}</em>: <a href="{x["url"]}">{E(x["text"])}</a></p><!--/nd-->'+tail+'\n',1); n['door']+=1
    d=shell(d[:a]+body+d[b:]); wr(f,d)
    ch=tx(re.search(r'<h1[^>]*>(.*?)</h1>',body,re.S)[1]) if '<h1' in body else p
    ch=re.sub(r'^\d+\s*','',ch)
    for m in re.finditer(r'<h3 id="([^"]+)"[^>]*>(.*?)</h3>(.*?)(?=<h[123][ >]|<nav class="pn"|<section class="(?:qa|refs)|<p class="fix"|\Z)',body,re.S):
        t=tx(m[3])
        if len(t)>60: finds.append(dict(heading=tx(m[2]).rstrip(' #'),chapter=ch,url=f'/{p}/#{m[1]}',also=D['also'].get(p,{}).get(m[1],''),text=t))
if allp: wr('all/index.html',shell(allp))
have={x['url'] for x in finds}
for t,u in D['noticed']:
    pg,_,an=u.strip('/').partition('/#') if '/#' in u else (u.strip('/'),'','')
    if not os.path.exists(f'{pg}/index.html') or (an and f'id="{an}"' not in rd(f'{pg}/index.html')): bad.append(('door',t,u))
if bad: sys.exit('nothing to link to: '+'; '.join(map(str,bad)))
wr('finds.json',json.dumps(finds,ensure_ascii=False,separators=(',',':')))
d=shell(rd('index.html')); d=re.sub(r'<!--find-->.*?<!--/find-->\n?','',d,flags=re.S)
sec=('<!--find--><section class="find" id="find"><h2>'+E(D.get('ask','What did you notice?'))+'</h2><div class="fbox"><label class="fsr" for="fq">Search the guide</label><input id="fq" type="search" placeholder="Describe it badly" autocomplete="off" enterkeyhint="search"><button type="button" id="fr">Surprise me</button></div><ol id="fo" hidden></ol><p id="fs" role="status" class="fsr"></p><ul id="fn">'
  +''.join(f'<li><a href="{u}">{E(t)}</a></li>' for t,u in D['noticed'])+'</ul></section><!--/find-->\n')
for mark in ('<section class="lede','<section class="paths"','<section class="poster"','<section class="back"','<section class="hubtoc"'):
    if mark in d: d=d.replace(mark,sec+mark,1); break
else: sys.exit('no place for the search box on the front page')
d=d.replace('</body>',js+'</body>',1); wr('index.html',d)
if os.path.exists('llms.txt'):
    l=rd('llms.txt'); ln=f"- Every passage with its heading, link and plain text: https://{rd('CNAME').strip()}/finds.json"
    if ln not in l: wr('llms.txt',l.rstrip('\n')+'\n\n## Search data\n'+ln+'\n')
print(D['name'],n,len(finds),'passages',os.path.getsize('finds.json')//1000,'KB')

# always last
if __name__ == "__main__":
    import polish; polish.main()
