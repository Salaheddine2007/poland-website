"""Publish one article to iptv-polska24.com (static site).
Usage: python tools/publish_post.py --keyword K --slug S --h1 H --title T --desc D --crumb C --faq "Q|A" (x3) --article body.html
Body = HTML for inside .post-content (no h1/h2 FAQ block/CTA - those are added). Writes blog/<slug>/index.html, adds card to
blog/index.html + home #artykuly, adds sitemap entry. Refuses: existing slug, <1500 words, no link to '/', no external link,
<h1> in body, deny-regex keyword, unverifiable claims. Prints PUBLISHED <url> | words=N"""
import argparse, html, json, os, re, sys
from datetime import date
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://iptv-polska24.com"
MONTHS = None
DENY = re.compile(r"\b(darmow\w*|za darmo|free|gratis|lista\w*|playlist\w*|m3u|opini\w*|recenzj\w*|reddit|wykop|crack\w*|forum|kodi|pirat\w*|box|boks|apk|torrent|nielegaln\w*)\b", re.I)
CLAIMS = re.compile(r"(?i)większość naszych klientów|nasi klienci (?:wybier|korzyst|mówią)|w ciągu \d+ minut|tego samego dnia|\d+ ?% (?:naszych|klientów)|gwarantuj|99[.,]9|licencjonowan|legalny dostawca|oficjalnie licencj")
def fail(m): print("ERROR:", m); sys.exit(1)
def main():
    ap = argparse.ArgumentParser()
    for a in ("keyword","slug","h1","title","desc","crumb","article"): ap.add_argument("--"+a, required=True)
    ap.add_argument("--faq", action="append", default=[])
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug): fail("bad slug")
    d = os.path.join(ROOT, "blog", a.slug)
    if os.path.exists(d): fail("slug exists")
    body = open(a.article, encoding="utf-8").read().strip()
    if re.search(r"<h1[\s>]", body, re.I): fail("no <h1> in body")
    words = len(re.sub(r"<[^>]+>", " ", body).split())
    if words < 1500: fail(f"only {words} words, minimum 1500")
    if not re.search(r'href="(?:https://iptv-polska24\.com)?/"', body): fail('no link to home trunk href="/" (anchor with focus keyword)')
    if not re.search(r'href="https?://(?!(www\.)?iptv-polska24\.com|wa\.me)', body): fail("no external link")
    heads = [re.sub(r"<[^>]+>","",h).lower() for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", body, re.S)]
    if not any(a.keyword.lower() in h for h in heads): fail("keyword must appear in at least one H2/H3")
    if sum(a.keyword.lower() in h for h in heads) > max(3, len(heads)//4): fail("keyword in too many headings")
    if CLAIMS.findall(body): fail(f"unverifiable claims: {CLAIMS.findall(body)}")
    for lab, t in (("slug",a.slug),("title",a.title),("desc",a.desc),("h1",a.h1),("keyword",a.keyword)):
        m = DENY.search(t)
        if m: fail(f"keyword policy: '{m.group(0)}' in {lab}")
    if len(a.faq) < 3: fail("need 3 --faq 'Q|A'")
    faq = [f.split("|",1) for f in a.faq]
    today = date.today(); iso = today.isoformat(); pl = today.strftime("%d.%m.%Y")
    mins = max(5, round(words/200))
    tpl = open(os.path.join(ROOT,"blog","m3u-iptv","index.html"), encoding="utf-8").read()
    e = html.escape
    url = f"{BASE}/blog/{a.slug}/"
    # head
    out = re.sub(r"<title>.*?</title>", f"<title>{e(a.title)}</title>", tpl, 1)
    out = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1)+e(a.desc,True), out, 1)
    out = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*', lambda m: m.group(1)+e(a.title,True), out)
    out = re.sub(r'(<meta (?:property="og:description"|name="twitter:description") content=")[^"]*', lambda m: m.group(1)+e(a.desc,True), out)
    out = out.replace(f"{BASE}/blog/m3u-iptv/", url)
    ld = {"@context":"https://schema.org","@graph":[
      {"@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"Strona główna","item":BASE+"/"},
        {"@type":"ListItem","position":2,"name":"Blog","item":BASE+"/blog/"},
        {"@type":"ListItem","position":3,"name":a.crumb,"item":url}]},
      {"@type":"Article","headline":a.h1,"description":a.desc,"author":{"@type":"Organization","name":"IPTV Polska"},
       "publisher":{"@type":"Organization","name":"IPTV Polska"},"datePublished":iso,"dateModified":iso,"mainEntityOfPage":url,"inLanguage":"pl-PL"},
      {"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":ans}} for q,ans in faq]}]}
    out = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: '<script type="application/ld+json">\n'+json.dumps(ld,ensure_ascii=False,indent=2)+'\n</script>', out, 1, flags=re.S)
    # hero
    out = re.sub(r'(<div class="breadcrumb">.*?/ )[^<]*(</div>)', lambda m: m.group(1)+e(a.crumb)+m.group(2), out, 1)
    out = re.sub(r'<div class="meta">.*?</div>', f'<div class="meta">Opublikowano {pl} · Zespół IPTV Polska · {mins} min czytania</div>', out, 1)
    out = re.sub(r'<h1>.*?</h1>', f'<h1>{e(a.h1)}</h1>', out, 1)
    # content
    faqhtml = "\n".join(f"    <h3>{e(q)}</h3>\n    <p>{e(ans)}</p>" for q,ans in faq)
    cta = ('<div class="cta-band" style="margin-top:40px;">\n      <h2>Chcesz sprawdzić IPTV Polska?</h2>\n      <p>Napisz do nas na WhatsApp — pomożemy dobrać pakiet i skonfigurować aplikację.</p>\n'
           '      <a data-track="buy_click" href="https://wa.me/32497063717" class="btn btn-accent btn-lg" target="_blank" rel="noopener">Zapytaj na WhatsApp →</a>\n    </div>')
    inner = f'\n\n{body}\n\n    <h2>Najczęściej zadawane pytania</h2>\n{faqhtml}\n\n    {cta}\n\n  '
    out = re.sub(r'(<div class="container post-content">).*?(</div>\s*</article>)', lambda m: m.group(1)+inner+m.group(2), out, 1, flags=re.S)
    os.makedirs(d); open(os.path.join(d,"index.html"),"w",encoding="utf-8",newline="\n").write(out)
    # cards
    card = (f'      <article class="article-card">\n        <div class="thumb"></div>\n        <div class="body">\n          <span class="tag">Poradnik</span>\n'
            f'          <h3>{e(a.h1)}</h3>\n          <p>{e(a.desc)}</p>\n          <a href="/blog/{a.slug}/" class="read-more">Czytaj więcej →</a>\n        </div>\n      </article>\n')
    bi = os.path.join(ROOT,"blog","index.html"); s = open(bi,encoding="utf-8").read()
    if "<!-- BLOG_LIST_START -->\n" not in s: fail("blog index marker missing")
    open(bi,"w",encoding="utf-8",newline="\n").write(s.replace("<!-- BLOG_LIST_START -->\n","<!-- BLOG_LIST_START -->\n"+card,1))
    sm = os.path.join(ROOT,"sitemap.xml"); s = open(sm,encoding="utf-8").read()
    s = re.sub(r"(<loc>https://iptv-polska24\.com/blog/</loc><lastmod>)[^<]*", r"\g<1>"+iso, s)
    entry = f'  <url><loc>{url}</loc><lastmod>{iso}</lastmod><changefreq>monthly</changefreq><priority>0.7</priority></url>\n'
    open(sm,"w",encoding="utf-8",newline="\n").write(s.replace("</urlset>", entry+"</urlset>"))
    print(f"PUBLISHED {url} | words={words}")
main()
