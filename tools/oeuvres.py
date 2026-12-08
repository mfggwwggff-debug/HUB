"""Bibliothèque d'œuvres du mode Art, copiée dans le dépôt.

Source : Wikidata (tableaux et leurs courants, ce qu'ils représentent) et
Wikimedia Commons (images). Peintres morts avant 1956 : domaine public en France.
Chaque œuvre est rangée dans une ou plusieurs catégories : courants artistiques
et saisons. Les images sont servies par GitHub Pages avec le hub.
"""
import io, json, os, sys, time, urllib.parse, urllib.request

from PIL import Image, ImageStat

OUT = "oeuvres"
PAR_CAT = int(os.environ.get("OEUVRES_PAR_CAT", "30"))
UA = {"User-Agent": "HubMaison/1.0 (https://github.com/mfggwwggff-debug/HUB; hub mural perso) python-urllib", "Accept": "*/*"}
os.makedirs(OUT, exist_ok=True)
# œuvres écartées pour un écran familial (nudité explicite, violence)
EXCLURE = {'Q334138', 'Q1150997'}

# clé, nom affiché, type, libellés anglais Wikidata, propriété (P135 courant, P180 représente)
CATS = [
    ("celebres", "Chefs-d'œuvre", "courant", None, None),
    ("renaissance", "Renaissance", "courant", ["Italian Renaissance", "High Renaissance", "Early Renaissance", "Northern Renaissance", "Renaissance", "Venetian school"], "P135"),
    ("classique", "Classique et baroque", "courant", ["Baroque", "Baroque painting", "Dutch Golden Age painting", "Neoclassicism", "Rococo", "Caravaggisti", "Flemish Baroque painting", "academic art"], "P135"),
    ("romantisme", "Romantisme", "courant", ["Romanticism", "Hudson River School", "Düsseldorf school of painting"], "P135"),
    ("realisme", "Réalisme", "courant", ["realism", "Barbizon school", "Peredvizhniki", "Pre-Raphaelite Brotherhood"], "P135"),
    ("impressionnisme", "Impressionnisme", "courant", ["Impressionism", "Post-Impressionism", "pointillism", "Neo-impressionism", "Les Nabis", "American Impressionism"], "P135"),
    ("japonais", "Estampes japonaises", "courant", ["ukiyo-e", "shin-hanga"], "P135"),
    ("moderne", "Moderne", "courant", ["Expressionism", "Fauvism", "Cubism", "Art Nouveau", "Symbolism", "Vienna Secession", "Die Brücke", "Der Blaue Reiter", "Futurism", "Orphism", "naïve art", "Precisionism"], "P135"),
    ("abstrait", "Abstrait", "courant", ["abstract art", "Suprematism", "De Stijl", "Constructivism", "Rayonism", "Neoplasticism", "abstract expressionism", "lyrical abstraction"], "P135"),
    ("hiver", "Hiver", "saison", ["winter", "snow", "snowscape"], "P180"),
    ("printemps", "Printemps", "saison", ["spring", "blossom", "cherry blossom"], "P180"),
    ("ete", "Été", "saison", ["summer", "beach", "wheat field", "sunflower"], "P180"),
    ("automne", "Automne", "saison", ["autumn", "harvest", "grape harvest"], "P180"),
]


def get(url, binary=False, tries=3):
    err = None
    for k in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
            return r if binary else json.loads(r)
        except Exception as ex:
            err = ex
            time.sleep(2 + 2 * k)
    raise err


def sparql(where, limit):
    q = f"""SELECT ?item ?itemLabel ?creator ?creatorLabel ?image (YEAR(?date) AS ?y) ?links WHERE {{
  {where}
  ?item wdt:P31 ?ty. ?ty rdfs:label ?tyl. FILTER(?tyl IN ("painting"@en, "print"@en, "woodblock print"@en, "ukiyo-e print"@en, "nishiki-e"@en))
  ?item wdt:P18 ?image; wdt:P170 ?creator; wikibase:sitelinks ?links.
  ?creator wdt:P570 ?death. FILTER(YEAR(?death) < 1956)
  OPTIONAL {{ ?item wdt:P571 ?date }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
}} ORDER BY DESC(?links) LIMIT {limit}"""
    return get("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q))["results"]["bindings"]


def save(key, url):
    big, th = f"{OUT}/{key}.jpg", f"{OUT}/{key}-t.jpg"
    if not os.path.exists(big):
        im = Image.open(io.BytesIO(get(url, True))).convert("RGB")
        im.thumbnail((1600, 1600))
        im.save(big, "JPEG", quality=76, optimize=True, progressive=True)
        im.thumbnail((320, 320))
        im.save(th, "JPEG", quality=72, optimize=True)
    im = Image.open(th).convert("RGB")
    w, h = Image.open(big).size
    # couleur de fond : moyenne de l'œuvre, assombrie
    r, g, b = [int(c * .45) for c in ImageStat.Stat(im.resize((24, 24))).mean[:3]]
    return {"img": big, "th": th, "r": round(w / h, 3), "bg": f"#{r:02x}{g:02x}{b:02x}"}


old = {}
try:
    old = {x["img"]: x for x in json.load(open(f"{OUT}/oeuvres.json"))["items"]}
except Exception:
    pass

items, done = {}, 0
for key, name, kind, labels, prop in CATS:
    try:
        if labels is None:
            rows = sparql("FILTER(?links > 35)", 150)
        else:
            vals = " ".join(f'"{l}"@en' for l in labels)
            rows = sparql(f"VALUES ?lab {{ {vals} }} ?x rdfs:label ?lab. ?item wdt:{prop} ?x.", 300)
    except Exception as ex:
        print("requête impossible :", key, ex)
        continue
    n, par_peintre = 0, {}
    for b in rows:
        if n >= PAR_CAT:
            break
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        if qid in EXCLURE or not b["itemLabel"]["value"] or b["itemLabel"]["value"] == qid:
            continue
        cr = b.get("creator", {}).get("value", "")
        if par_peintre.get(cr, 0) >= 4:  # pas plus de 4 tableaux du même peintre par catégorie
            continue
        if qid in items:
            if key not in items[qid]["cats"]:
                items[qid]["cats"].append(key); n += 1; par_peintre[cr] = par_peintre.get(cr, 0) + 1
            continue
        file = f"{OUT}/wd-{qid}.jpg"
        try:
            if file in old and "bg" in old[file]:
                it = {**old[file], "cats": [key]}
            else:
                meta = {"t": b["itemLabel"]["value"], "a": b.get("creatorLabel", {}).get("value", ""), "d": b.get("y", {}).get("value", ""), "src": "Wikimedia Commons"}
                it = {**meta, **save(f"wd-{qid}", b["image"]["value"].replace("http://", "https://") + "?width=1600"), "cats": [key]}
                done += 1
                time.sleep(.25)
            items[qid] = it; n += 1; par_peintre[cr] = par_peintre.get(cr, 0) + 1
        except Exception as ex:
            print("ignoré", key, qid, ex)
    print(f"{key} : {n} œuvres")

L = list(items.values())
if len(L) < 20:
    print("Trop peu d'œuvres récupérées, rien n'est changé.")
    sys.exit(0)
cats = [{"k": k, "n": n, "type": t, "nb": sum(1 for x in L if k in x["cats"])} for k, n, t, _, _ in CATS]
json.dump({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cats": [c for c in cats if c["nb"]], "items": L},
          open(f"{OUT}/oeuvres.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
keep = {x["img"] for x in L} | {x["th"] for x in L} | {f"{OUT}/oeuvres.json"}
for f in os.listdir(OUT):
    if f"{OUT}/{f}" not in keep:
        os.remove(f"{OUT}/{f}")
print(len(L), "œuvres,", done, "nouvelles")
