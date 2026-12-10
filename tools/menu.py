"""Menus du Resto U' (CROUS Reims) -> menu.json pour le hub.
Source : jeu de données « Menus des restaurants, brasseries et cafétérias » (CNOUS, data.gouv.fr, Licence Ouverte).
"""
import json, re, sys, html, datetime, urllib.request, xml.etree.ElementTree as ET

RESTO = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].endswith((".xml", ".html")) else "r103"
MENU_URLS = ["https://www.data.gouv.fr/api/1/datasets/r/3e6d08b8-d81e-4216-9bed-4359af4edc7a",
             "http://webservices-v2.crous-mobile.fr:8080/feed/reims/externe/menu.xml"]
RESTO_URL = "http://webservices-v2.crous-mobile.fr:8080/feed/reims/externe/resto.xml"
# page publique du CROUS (https) : source principale, le flux XML (http, port 8080) est souvent injoignable depuis GitHub
PAGE_URL = "https://www.crous-reims.fr/restaurant/resto-u-moulin-de-la-housse/"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (hub-maison)", "Accept-Language": "fr-FR,fr;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")

def txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

def parse_menu(cdata):
    """CDATA -> {repas: [{t, items}], msg}"""
    out = []
    for part in re.split(r"<h2>", cdata)[1:]:
        meal, _, rest = part.partition("</h2>")
        secs, msg = [], []
        for h4 in re.split(r"<h4>", rest)[1:]:
            title, _, body = h4.partition("</h4>")
            items = [txt(li) for li in re.findall(r"<li>(.*?)</li>", body, re.S)]
            items = [i for i in items if i]
            title = txt(title)
            if not items:
                msg.append(title); continue
            closed = all(re.fullmatch(r"ferm[ée]e?s?", i, re.I) for i in items)
            nc = all(re.search(r"non communiqu", i, re.I) for i in items)
            secs.append({"t": title, "items": [] if (closed or nc) else items, **({"closed": True} if closed else {}), **({"nc": True} if nc else {})})
        out.append({"meal": txt(meal), "sections": secs, **({"msg": " ".join(msg)} if msg else {})})
    return out

def parse_page(page):
    """Page https du CROUS -> (infos, jours)"""
    info = {}
    m = re.search(r"HORAIRES</[^>]+>\s*(?:<[^>]+>\s*)*([^<]+)", page)
    if m: info["hours"] = txt(m.group(1))
    m = re.search(r"ADRESSE</[^>]+>\s*(?:<[^>]+>\s*)*([^<]+)", page)
    if m: info["addr"] = txt(m.group(1))
    days = []
    for blk in re.split(r'<div class="menu[ "]', page)[1:]:
        d = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', blk)
        if not d: continue
        meals = []
        for meal in re.split(r'<div class="meal"', blk)[1:]:
            mt = re.search(r'<h4 class="meal_title">(.*?)</h4>', meal, re.S)
            ul = re.search(r'<ul class="meal_foodies">(.*)</ul>', meal, re.S)
            body = ul.group(1) if ul else ""
            secs, msg = [], []
            # <li>Titre<ul><li>plat</li>...</ul></li>  ou  <li>Fermeture</li>
            for mm in re.finditer(r"<li>([^<]*)<ul>(.*?)</ul>\s*</li>|<li>([^<]*)</li>", body, re.S):
                if mm.group(3) is not None:
                    t = txt(mm.group(3))
                    if t: msg.append(t)
                    continue
                title = txt(mm.group(1)); items = [txt(x) for x in re.findall(r"<li>(.*?)</li>", mm.group(2), re.S)]; items = [i for i in items if i]
                closed = bool(items) and all(re.fullmatch(r"ferm[ée]e?s?", i, re.I) for i in items)
                nc = bool(items) and all(re.search(r"non communiqu", i, re.I) for i in items)
                secs.append({"t": title, "items": [] if (closed or nc) else items, **({"closed": True} if closed else {}), **({"nc": True} if nc else {})})
            meal_name = txt(mt.group(1)) if mt else "midi"
            meal_name = {"déjeuner": "midi", "dîner": "soir"}.get(meal_name.lower(), meal_name)
            meals.append({"meal": meal_name, "sections": secs, **({"msg": " ".join(msg)} if msg else {})})
        days.append({"date": d.group(1), "meals": meals})
    return info, days

def main():
    info = {"id": RESTO, "name": "Resto U' Moulin de la Housse", "hours": "11h30 - 13h45", "addr": "4 chemin des Rouliers, 51100 Reims"}
    days = None
    if not (len(sys.argv) > 1 and sys.argv[-1].endswith(".xml")):
        try:
            page = get(PAGE_URL) if not (len(sys.argv) > 1 and sys.argv[-1].endswith(".html")) else open(sys.argv[-1], encoding="utf-8").read()
            pi, pd = parse_page(page)
            if pd: info.update(pi); days = pd; print("page CROUS :", len(pd), "jours")
        except Exception as e:
            print("page", e)
    if days is not None:
        return finish(info, days)
    xml_main(info)

def xml_main(info):
    src = None
    if len(sys.argv) > 1 and sys.argv[-1].endswith(".xml"):
        src = open(sys.argv[-1], encoding="utf-8").read()
    else:
        for u in MENU_URLS:
            try: src = get(u); break
            except Exception as e: print("menu", u, e)
    if not src: print("menu introuvable, on garde l'ancien"); return
    root = ET.fromstring(src) if src.lstrip().startswith("<root") else ET.fromstring("<root>" + src + "</root>")
    try:
        rr = ET.fromstring(get(RESTO_URL))
        for r in rr.iter("resto"):
            if r.get("id") == RESTO:
                info["name"] = r.get("title") or info["name"]
                inf = (r.findtext("infos") or "")
                m = re.search(r"<h2>Horaires</h2><p>(.*?)</p>", inf, re.S)
                if m: info["hours"] = txt(m.group(1).replace("<br/>", " · "))
                c = re.search(r"<p>(.*?)</p>", r.findtext("contact") or "", re.S)
                if c: info["addr"] = txt(c.group(1))
                info["opening"] = r.get("opening")
    except Exception as e:
        print("resto", e)
    days = []
    for r in root.iter("resto"):
        if r.get("id") != RESTO: continue
        for m in r.iter("menu"):
            days.append({"date": m.get("date"), "meals": parse_menu(m.text or "")})
    finish(info, days)

def finish(info, days):
    days.sort(key=lambda d: d["date"])
    data = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "resto": info, "days": days,
            "source": "CNOUS · data.gouv.fr (Licence Ouverte)"}
    old = None
    try: old = json.load(open("menu.json", encoding="utf-8"))
    except Exception: pass
    if old and old.get("days") == days and old.get("resto") == info:
        print("inchangé"); return
    json.dump(data, open("menu.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(days), "jours")

main()
