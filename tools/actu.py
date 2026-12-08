"""Relève les flux RSS listés dans feeds.json et écrit actu.json (titres seulement).
Lancé par .github/workflows/actu.yml. Un flux en panne est simplement ignoré."""
import json, re, html, urllib.request, email.utils, datetime, xml.etree.ElementTree as ET

cfg = json.load(open("feeds.json", encoding="utf-8"))
items = []

def txt(e, *tags):
    for t in tags:
        x = e.find(t)
        if x is not None and (x.text or "").strip():
            return x.text.strip()
    return ""

def clean(s):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    return re.sub(r"\s+", " ", s).strip()

def when(s):
    if not s:
        return None
    try:
        return email.utils.parsedate_to_datetime(s).astimezone(datetime.timezone.utc).isoformat()
    except Exception:
        try:
            return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(datetime.timezone.utc).isoformat()
        except Exception:
            return None

NS = {"atom": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/"}
for f in cfg["feeds"]:
    try:
        req = urllib.request.Request(f["url"], headers={"User-Agent": "Mozilla/5.0 (hub maison)"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        entries = root.findall(".//item") or root.findall(".//atom:entry", NS)
        for e in entries[:12]:
            t = clean(txt(e, "title", "atom:title"))
            if not t:
                continue
            d = clean(txt(e, "description", "atom:summary", "atom:content"))
            u = (txt(e, "link") or "").strip()
            if not u:
                l = e.find("atom:link", NS)
                u = l.get("href", "") if l is not None else ""
            at = when(txt(e, "pubDate", "atom:updated", "atom:published", "{http://purl.org/dc/elements/1.1/}date"))
            img = ""
            m = e.find("enclosure")
            if m is not None and "image" in (m.get("type") or ""):
                img = m.get("url", "")
            m = e.find("media:content", NS)
            if m is None:
                m = e.find("media:thumbnail", NS)
            if not img and m is not None:
                img = m.get("url", "")
            if img and not img.startswith("https://"):
                img = ""
            items.append({"t": t[:200], "d": d[:700], "u": u if u.startswith("http") else "", "src": f["src"], "cat": f.get("cat", ""), "at": at, "img": img})
    except Exception as ex:
        print("flux ignoré :", f["src"], ex)

items = [x for x in items if x["at"]]
items.sort(key=lambda x: x["at"], reverse=True)
seen, out = set(), []
for x in items:
    k = x["t"].lower()
    if k in seen:
        continue
    seen.add(k)
    out.append(x)
json.dump({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "items": out[: cfg.get("max", 40)]},
          open("actu.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "titres")
