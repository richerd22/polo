#!/usr/bin/env python3
"""
Stem - "check it before you rely on it" note for the cold.fyi deep dives.

Puts one plain sentence in the footer of every page and makes an /about/ page.
Safe to run twice: pages that already have the note are left alone.

  python3 about_note.py <site-dir> --slug beam --name "The Beam" [--check]

Sites with src/build.py: also call inject() in write(), right after meta_pixel.inject(),
or the note disappears at the next rebuild. --patch-build does that edit.
"""
import argparse, html as H, os, re, sys

MARK = 'class="use-note"'
NOTE = "An independent research project. Sources are linked so you can check them. We get things wrong sometimes, so check anything important before you rely on it."
# One extra sentence where a reader could get hurt or in trouble.
EXTRA = {
    "ghostlight": "Nothing here is a safety procedure.", "beam": "Nothing here is a laser safety procedure.",
    "finale": "Nothing here is an instruction for handling fireworks.", "fog": "Nothing here is a safety procedure.",
    "neon": "Nothing here is an electrical procedure.", "stack": "Nothing here is a rigging or electrical procedure.",
    "patch": "Nothing here replaces the manual or a qualified technician.",
    "banned": "This is not legal advice.", "split": "This is not legal advice.", "flip": "This is not legal advice.",
    "tickets": "This is not legal advice.", "airwaves": "This is not legal advice.",
    "lastcall": "This is not legal advice.", "noise": "This is not legal advice.",
    "penamnesty": "This is not medical advice.",
}
CSS = "<style>.use-note{display:block;margin:.6em 0 0}.use-note a{color:inherit}</style>"


def note(slug, href="/about/"):
    x = EXTRA.get(slug, "")
    return f'<span {MARK}>{NOTE}{" " + x if x else ""} <a href="{href}">About this site</a>.</span>'


def inject(page, slug, href="/about/"):
    if MARK in page:
        return page
    low = page.lower()
    j = low.rfind("</footer>")
    if j < 0:
        return page
    before = page[:j].rstrip()
    at = len(before) - 6 if before.endswith("</div>") else j
    px = page.rfind('<span class="px-note"', 0, j)  # sit above the measurement note
    if px > low.rfind("<footer"):
        at = px
    page = page[:at] + note(slug, href) + page[at:]
    k = page.lower().find("</head>")
    return page[:k] + CSS + page[k:] if k > 0 else page


def about_html(name, slug):
    n, x = H.escape(name), EXTRA.get(slug, "")
    if slug == "deepdive":
        n = "Deepdive is the directory of the cold.fyi deep dives. Each one"
    return f"""<p>{n} is an independent research project by <a href="https://thirdpolararch.com">Third Polar Arch</a> in Boston.{"" if slug == "deepdive" else ' It is one of the <a href="https://deepdive.cold.fyi">cold.fyi deep dives</a>.'}</p>
<h2>Where the facts come from</h2>
<p>Statements of fact link to the source they came from. Some sources were read in full and others only in part. Sources can also be wrong, and links break. Where they disagree, we try to say so.</p>
<h2>Before you rely on it</h2>
<p>This is general information for interest. It isn't legal, medical, safety, engineering or financial advice.{" " + x if x and "legal" not in x else ""} Laws, prices, products and people change, and a page describes things as they were found when it was written. If something matters to your work, your money or anybody's safety, go to the original source or a qualified person first.</p>
<p>You use this site at your own risk. As far as the law allows, Third Polar Arch isn't responsible for loss or harm that comes from relying on it.</p>
<h2>Names and trademarks</h2>
<p>We aren't affiliated with, sponsored by or endorsed by the people, companies and organizations named here unless a page says so. Trademarks belong to their owners and are used to say what we're talking about.</p>
<h2>Found a mistake?</h2>
<p>Write to <a href="mailto:hello@thirdpolararch.com?subject={H.escape(slug)}.cold.fyi">hello@thirdpolararch.com</a> with the page and, if you have one, a better source.</p>"""


def retitle(s, slug, name):
    t, d, u = f"About this site | {H.escape(name)}", f"What {H.escape(name)} is, how it is sourced, and what to check before relying on it.", f"https://{slug}.cold.fyi/about/"
    s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{t}</title>", s, count=1, flags=re.S)
    for pat, val in ((r'(<meta[^>]+name="description"[^>]+content=")[^"]*', d), (r'(<meta[^>]+property="og:title"[^>]+content=")[^"]*', t), (r'(<meta[^>]+property="og:description"[^>]+content=")[^"]*', d),
                     (r'(<meta[^>]+property="og:url"[^>]+content=")[^"]*', u), (r'(<link[^>]+rel="canonical"[^>]+href=")[^"]*', u), (r'(<meta[^>]+name="robots"[^>]+content=")[^"]*', "index, follow")):
        s = re.sub(pat, lambda k, v=val: k.group(1) + v, s, count=1)
    s = re.sub(r'<script type="application/ld\+json">.*?</script>', "", s, flags=re.S)
    return s


def about_page(site, slug, name):
    """Borrow the site's own page shell, so /about/ matches the rest of it."""
    p = os.path.join(site, "corrections/index.html")
    s = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    m = re.search(r"(<main\b[^>]*>)(.*)(</main>)", s, re.S | re.I)
    if not m:
        return bare_page(site, slug, name)
    s = s[:m.start()] + m.group(1) + "<h1>About this site</h1>" + about_html(name, slug) + m.group(3) + s[m.end():]
    return retitle(s, slug, name)


def bare_page(site, slug, name):
    """The oldest sites have no <main>: keep their styles and footer, and lay the text out plainly."""
    p = os.path.join(site, "corrections/index.html")
    s = open(p if os.path.exists(p) else os.path.join(site, "index.html"), encoding="utf-8").read()
    b = re.search(r"<body[^>]*>", s, re.I); f = re.search(r"<footer\b.*</footer>", s, re.S | re.I)
    if not (b and f):
        return None
    n = H.escape(name)
    body = (f'<div class="wrap"><div class="mast"><span><a href="https://cold.fyi">cold.fyi</a> / <a href="/">{n}</a> / About this site</span></div>'
            f'<article id="main" style="max-width:44rem;margin:2rem auto 3rem;padding:0 16px;text-align:left"><h1 style="position:static;transform:none;display:block;height:auto;width:auto;font-size:clamp(2rem,6vw,3.2rem);line-height:1.05;text-align:left;margin:0 0 1rem">About this site</h1>{about_html(name, slug)}</article>{f.group(0)}</div></body></html>\n')
    return retitle(s[:b.end()] + body, slug, name)


def patch_build(site, slug):
    p = os.path.join(site, "src/build.py")
    if not os.path.exists(p):
        return "no build.py"
    s = open(p, encoding="utf-8").read()
    if "about_note" in s:
        return "already patched"
    s2, n = re.subn(r"meta_pixel\.inject\(([^()]*(?:\([^()]*\)[^()]*)*)\)\[0\]", lambda m: f'about_note.inject({m.group(0)}, "{slug}")', s, count=1)
    s2, k = re.subn(r"^(import meta_pixel[^\n]*)$", r"\1\nimport about_note  # noqa: E402", s2, count=1, flags=re.M)
    if not (n and k):
        return "NEEDS A HAND EDIT"
    open(p, "w", encoding="utf-8").write(s2)
    open(os.path.join(site, "src/about_note.py"), "w", encoding="utf-8").write(open(__file__, encoding="utf-8").read())
    return "patched"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("site"); a.add_argument("--slug", required=True); a.add_argument("--name", required=True)
    a.add_argument("--check", action="store_true"); a.add_argument("--patch-build", action="store_true")
    a = a.parse_args()
    out = {} 
    if not os.path.exists(os.path.join(a.site, "about/index.html")):
        ab = about_page(a.site, a.slug, a.name)
        if ab is None:
            sys.exit("no page shell to borrow")
        out[os.path.join(a.site, "about/index.html")] = inject(ab, a.slug)
    total = missed = 0
    for root, dirs, files in os.walk(a.site):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "src", "about")]
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(root, f); s = open(p, encoding="utf-8").read(); n = inject(s, a.slug); total += 1
                missed += MARK not in n
                if n != s:
                    out[p] = n
    sm = os.path.join(a.site, "sitemap.xml")
    if os.path.exists(sm):
        s = open(sm, encoding="utf-8").read(); u = f"https://{a.slug}.cold.fyi/about/"
        if u not in s and "</urlset>" in s:
            out[sm] = s.replace("</urlset>", f"<url><loc>{u}</loc></url>\n</urlset>")
    if not a.check:
        for p, s in out.items():
            os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(s)
    b = patch_build(a.site, a.slug) if a.patch_build and not a.check else "-"
    print(f"{a.slug}: {total} pages, {len(out)} files {'to change' if a.check else 'changed'}, {missed} without a footer, build: {b}")


if __name__ == "__main__":
    main()
