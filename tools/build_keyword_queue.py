"""Build tools/keywords.json (posting queue) for iptv-polska24.com from the Semrush PL export.
Usage: python tools/build_keyword_queue.py <export.xlsx>
Commercial / setup-support intent only (see deny regex). Low KD first, then volume. Skips keywords already covered by a post."""
import json, os, re, sys, unicodedata
import openpyxl
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DENY = re.compile(r"\b(free|darmow\w*|gratis|za darmo|playlist\w*|lista\w*|list|lists|m3u\w*|reviews?|opini\w*|recenzj\w*|reddit|wykop|crack\w*|hack\w*|"
    r"forum|kodi|pirat\w*|box|boks|apk|mod|torrent|vpn|github|xtream|codes?|kody?|login|adult|porn\w*|xxx|sex|erotyk\w*|"
    r"legaln\w*|nielegaln\w*|legal|illegal|ilegaln\w*|download|pobierz|pobranie|cccam|oscam|login|hasl\w*)\b", re.I)
BRAND = re.compile(r"\b(chomikuj|aliexpress|alibaba|turkiye|revenda|linki|link|stalker|plusx|hot|extreme|fame|mma|trial|nbox|restream|pvr|ps3|ps4|org|set|net|smartes|liste|trex|t-rex|polsat|canal\+?|cyfrowy|nc\+|netflix|hbo|player|tvp|tvn|cda|vod|smarters|tivimate|gse|ott|vlc|lazy|perfect|ibo|duplex|sparkle|ssiptv|flix|televizo|kodi|xciptv|lg|samsung|sony)\b", re.I)
def slugify(s):
    s = s.lower().replace("ł","l")
    s = unicodedata.normalize("NFKD", s).encode("ascii","ignore").decode()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")
used = set()
for fn in os.listdir(os.path.join(ROOT,"blog")):
    if os.path.isdir(os.path.join(ROOT,"blog",fn)): used.add(fn)
src = sys.argv[1]
ws = openpyxl.load_workbook(src, read_only=True).active
out, seen = [], set()
for r in list(ws.iter_rows(values_only=True))[1:]:
    kw, intent, vol, kd = r[0], r[1], r[2] or 0, r[3] or 0
    if not kw or "iptv" not in kw.lower() or DENY.search(kw) or BRAND.search(kw): continue
    if len(kw.split())<2 or len(kw.split())>6 or vol<20: continue
    slug = slugify(kw)
    core = frozenset(w for w in slug.split("-") if w not in {"iptv","2024","2025","2026","w","na","do","dla","z","i","a"})
    if slug in used or core in seen or not core: continue
    seen.add(core)
    out.append({"keyword":kw,"slug":slug,"volume":vol,"kd":kd})
out.sort(key=lambda k:(k["kd"]>40, -k["volume"]))
json.dump(out, open(os.path.join(ROOT,"tools","keywords.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out)); [print(k["keyword"],k["volume"],k["kd"]) for k in out[:60]]
