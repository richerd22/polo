"""Last step after a build. Leaves every page readable, linkable and valid: dead footnote arrows out, one h1 a page,
no repeated ids, search descriptions that end at a full stop, contrast fixes in."""
import os, re, html, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CX = os.path.join(ROOT, 'src', 'contrast.css')
LB = os.path.join(ROOT, 'src', 'labels.json')
LCSS = '''@media(max-width:560px){svg[data-lk] text:not([transform]){transform-box:fill-box;transform-origin:left center;transform:scale(var(--lk,1))}
svg[data-lk] text[text-anchor="middle"]:not([transform]){transform-origin:center}svg[data-lk] text[text-anchor="end"]:not([transform]){transform-origin:right center}
:has(> svg[data-lw]){overflow-x:auto;overscroll-behavior-x:contain}svg[data-lw]{min-width:var(--lw);max-width:none}:has(> svg[data-lw]) > figcaption{position:sticky;left:0}}'''
def short(s, n=160):
    s = html.unescape(s).strip()
    if len(s) <= n: return s
    p = re.split(r'(?<=[.!?])\s+(?=[A-Z"\u201c0-9])', s); o = ''
    for x in p:
        if len(o) + len(x) + 1 > n: break
        o = (o + ' ' + x).strip()
    if len(o) >= 60 and re.search(r'[.!?]["\u201d]?$', o): return o
    c = s[:n - 1]; c = c[:max(c.rfind(' '), 40)].rstrip(' ,;:-')
    return c + '\u2026'
def main():
    cx = open(CX, encoding='utf-8').read().strip() if os.path.exists(CX) else ''
    lab = json.load(open(LB, encoding='utf-8')) if os.path.exists(LB) else {}
    n = {'arrows': 0, 'desc': 0, 'ids': 0, 'h1': 0, 'pages': 0}
    for r, d, f in os.walk(ROOT):
        d[:] = [x for x in d if x not in ('.git', 'src', 'node_modules', 'content')]
        for x in f:
            if not x.endswith('.html'): continue
            p = os.path.join(r, x); t = o = open(p, encoding='utf-8').read()
            ids = set(re.findall(r'\bid="?([^"\s>]+)', t))
            def keep(m):
                if m.group(1) in ids: return m.group(0)
                n['arrows'] += 1; return ''
            t = re.sub(r'(?:&#160;|&nbsp;|\u00a0)?<a class="footnote-backref" href="#([^"]+)"[^>]*>[^<]*</a>', keep, t)
            t = re.sub(r'''((?:href="|url\(["']?))fonts/''', r'\1/fonts/', t)
            t = t.replace('/boston/#who-is-bostons-nightlife-czar', '/boston/#who-is-boston-s-nightlife-czar')
            m = re.search(r'class="skip" href="#([^"]+)"', t)
            if m and m.group(1) not in ids:
                k = next((i for i in re.findall(r'\bid="(sec-[^"\s]+)', t)), None)
                if k: t = t.replace(f'class="skip" href="#{m.group(1)}"', f'class="skip" href="#{k}"', 1)
            def desc(m):
                a = html.unescape(m.group(2)); b = short(a)
                if a.strip() == b: return m.group(0)
                n['desc'] += 1; return m.group(1) + html.escape(b, quote=True) + m.group(3)
            t = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")([^"]*)(")', desc, t)
            # scripts stay as they are from here on
            parts = re.split(r'(<(?:script|style)\b[\s\S]*?</(?:script|style)>)', t); seen = {}; h1 = 0
            for i in range(0, len(parts), 2):
                def tag(m):
                    a = m.group(0); i0 = m.group(2); seen[i0] = seen.get(i0, 0) + 1
                    if seen[i0] == 1: return a
                    n['ids'] += 1; return m.group(1) + i0 + f'-{seen[i0]}"'
                parts[i] = re.sub(r'(<[a-zA-Z][^<>]*?\sid=")([^"]+)"', tag, parts[i])
                def h(m):
                    nonlocal h1
                    h1 += 1
                    if h1 == 1: return m.group(0)
                    n['h1'] += 1; c = m.group(1); b = m.group(2)
                    c = re.sub(r'class="', 'class="h1 ', c) if 'class="' in c else c + ' class="h1"'
                    return f'<h2{c}>{b}</h2>'
                parts[i] = re.sub(r'<h1([^>]*)>([\s\S]*?)</h1>', h, parts[i])
            def lb(m):
                a = re.sub(r' data-l[kw]="[^"]*"', '', m.group(0)); a = re.sub(r' style="--lk:[^"]*"', '', a)
                g = re.search(r'aria-label="([^"]*)"', a); k = lab.get(' '.join(html.unescape(g.group(1)).split())) if g else None
                if not k or ' style="' in a: return a
                return a[:-1] + (' data-lk="1"' if k[0] > 1 else '') + (' data-lw="1"' if k[1] else '') + f' style="--lk:{k[0]};--lw:{k[1]}px">'
            if lab: t = re.sub(r'<svg\b[^>]*>', lb, ''.join(parts))
            else: t = ''.join(parts)
            add = cx + ('\n' + LCSS if 'data-lk="1"' in t or 'data-lw="1"' in t else '')
            if h1 > 1 or 'class="h1' in t:
                css = '\n'.join(re.findall(r'<style(?! id="polish")[^>]*>([\s\S]*?)</style>', t))
                css = re.sub(r'@(?:media|supports)[^{]*\{(?:[^{}]*\{[^{}]*\})*\s*\}', '', css)
                for sel, body in re.findall(r'(?:^|[}\n])\s*([^{}@]*\bh1\b[^{}]*)\{([^{}]*)\}', css):
                    s = ','.join(re.sub(r'\bh1\b', 'h2.h1', q.strip()) for q in sel.split(',') if re.search(r'(?<![.#\w-])h1\b', q))
                    if s: add += f'\n{s}{{{body}}}'
            t = re.sub(r'<style id="polish">[\s\S]*?</style>', '', t)
            if add: t = t.replace('</head>', f'<style id="polish">{add}</style></head>', 1)
            if t != o: open(p, 'w', encoding='utf-8').write(t); n['pages'] += 1
    print('polish:', ', '.join(f'{v} {k}' for k, v in n.items()))
if __name__ == '__main__': main()
