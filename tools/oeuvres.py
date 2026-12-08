"""Bibliothèque d'œuvres du mode Art, copiée dans le dépôt.

Source : Wikidata (tableaux et leurs courants, ce qu'ils représentent) et
Wikimedia Commons (images). Peintres morts avant 1956 : domaine public en France.
Chaque œuvre est rangée dans une ou plusieurs catégories : courants artistiques
et saisons. Les images sont servies par GitHub Pages avec le hub.
"""
import io, json, os, re, sys, time, urllib.parse, urllib.request

from PIL import Image, ImageStat

OUT = "oeuvres"
PAR_CAT = int(os.environ.get("OEUVRES_PAR_CAT", "30"))
UA = {"User-Agent": "HubMaison/1.0 (https://github.com/mfggwwggff-debug/HUB; hub mural perso) python-urllib", "Accept": "*/*"}
os.makedirs(OUT, exist_ok=True)
# œuvres écartées pour un écran familial (nudité explicite, violence)
EXCLURE = {'Q334138', 'Q1150997'}

# clé, nom affiché, type, liste de (propriété Wikidata, libellés anglais) réunis par UNION
# P135 courant · P136 genre · P180 ce que le tableau représente · P170 peintre
G, D = "P136|wdt:P180", "P180"
CATS = [
    ("celebres", "Chefs-d'œuvre", "courant", None),
    ("renaissance", "Renaissance", "courant", [("P135", ["Italian Renaissance", "High Renaissance", "Early Renaissance", "Northern Renaissance", "Renaissance", "Venetian school"])]),
    ("classique", "Classique et baroque", "courant", [("P135", ["Baroque", "Baroque painting", "Dutch Golden Age painting", "Neoclassicism", "Rococo", "Caravaggisti", "Flemish Baroque painting", "academic art"])]),
    ("romantisme", "Romantisme", "courant", [("P135", ["Romanticism", "Hudson River School", "Düsseldorf school of painting"])]),
    ("realisme", "Réalisme", "courant", [("P135", ["realism", "Barbizon school", "Peredvizhniki", "Pre-Raphaelite Brotherhood"])]),
    ("impressionnisme", "Impressionnisme", "courant", [("P135", ["Impressionism", "Post-Impressionism", "pointillism", "Neo-impressionism", "Les Nabis", "American Impressionism"])]),
    ("japonais", "Estampes japonaises", "courant", [("P135", ["ukiyo-e", "shin-hanga"])]),
    ("moderne", "Moderne", "courant", [("P135", ["Expressionism", "Fauvism", "Cubism", "Art Nouveau", "Symbolism", "Vienna Secession", "Die Brücke", "Der Blaue Reiter", "Futurism", "Orphism", "naïve art", "Precisionism"])]),
    # Vasarely (mort en 1997) n'est pas dans le domaine public : on prend les géométriques qui l'ont précédé
    ("abstrait", "Abstrait et géométrique", "courant", [("P135", ["abstract art", "Suprematism", "De Stijl", "Constructivism", "Rayonism", "Neoplasticism", "Orphism"]),
        ("P170", ["Hilma af Klint", "Robert Delaunay", "Theo van Doesburg", "Sophie Taeuber-Arp", "El Lissitzky", "Lyubov Popova", "Paul Klee", "Piet Mondrian", "Kazimir Malevich", "Wassily Kandinsky", "Augusto Giacometti", "Bart van der Leck"])]),
    ("hiver", "Hiver", "saison", [(D, ["winter", "snow", "snowscape"])]),
    ("printemps", "Printemps", "saison", [(D, ["spring", "blossom", "cherry blossom"])]),
    ("ete", "Été", "saison", [(D, ["summer", "beach", "wheat field", "sunflower"])]),
    ("automne", "Automne", "saison", [(D, ["autumn", "harvest", "grape harvest"])]),
    ("noel", "Noël", "ambiance", [(G, ["Christmas", "Christmas tree", "Nativity of Jesus", "Adoration of the Shepherds", "Adoration of the Magi", "Santa Claus", "Christmas market"])]),
    ("cocooning", "Cocooning", "ambiance", [(G, ["fireplace", "reading", "interior", "interior view", "tea", "candle", "sleeping", "domestic interior"])]),
    ("calme", "Calme", "ambiance", [(G, ["lake", "pond", "moonlight", "sunset", "river", "water lily", "fog", "calm"])]),
    ("excentrique", "Excentrique", "ambiance", [(G, ["fantastic art", "grotesque"]), ("P170", ["Hieronymus Bosch", "Giuseppe Arcimboldo", "James Ensor", "Odilon Redon", "Henri Rousseau", "Arnold Böcklin", "Louis Wain", "Jan Brueghel the Elder"])]),
    ("paysages", "Paysages", "ambiance", [("P136", ["landscape art", "landscape painting", "landscape"])]),
    ("villes", "Villes", "ambiance", [(G, ["cityscape", "townscape", "veduta", "street", "urban landscape"])]),
    ("fleurs", "Fleurs", "ambiance", [(G, ["flower painting", "flower", "bouquet", "still life with flowers", "rose", "tulip", "iris"])]),
    ("mer", "Mer", "ambiance", [(G, ["marine art", "sea", "seascape", "ship", "wave", "sailing ship"])]),
    ("nuit", "Nuit", "ambiance", [(G, ["night", "night sky", "starry sky", "Moon", "nocturne"])]),
    ("animaux", "Animaux", "ambiance", [(G, ["animal painting", "animal art", "horse", "cat", "dog", "bird", "cattle"])]),
    ("montagne", "Montagne", "ambiance", [(G, ["mountain", "Alps", "mountain landscape", "mountain range"])]),
    ("jardins", "Jardins", "ambiance", [(G, ["garden", "park", "water garden", "orchard"])]),
]
# pas de portraits ni de nus (demande du 8 déc.) : portrait, autoportrait, nu, nudité
SANS_Q = ["Q134307", "Q192110", "Q40446", "Q10791"]
SANS = ["portrait", "self-portrait", "group portrait", "half-length portrait", "bust portrait", "full-length portrait", "portrait painting", "nude", "female nude", "male nude", "nudity", "nude art", "Venus", "bathing"]
TITRES_EXCLUS = re.compile(r"portrait|autoportrait|\bnue?s?\b|vénus|venus|baigneu|olympia|maja|odalisque|toilette|\bbain|léda|leda|danaé|danae|suzanne|bethsabée|madame|mademoiselle|monsieur|\bdame\b|jeune fille|jeune femme|jeune homme|femme (au|à|a|en)\b|homme (au|à|a)\b|bordel|\bmme\b|\bm\. ", re.I)


def get(url, binary=False, tries=2):
    err = None
    for k in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=70).read()
            return r if binary else json.loads(r)
        except Exception as ex:
            err = ex
            time.sleep(2 + 2 * k)
    raise err


def sparql(where, limit):
    sans = " ".join("wd:" + q for q in SANS_Q)
    q = f"""SELECT ?item ?itemLabel ?creator ?creatorLabel ?image (YEAR(?date) AS ?y) ?links WHERE {{
  {where}
  ?item wdt:P31 ?ty. ?ty rdfs:label ?tyl. FILTER(?tyl IN ("painting"@en, "print"@en, "woodblock print"@en, "ukiyo-e print"@en, "nishiki-e"@en))
  ?item wdt:P18 ?image; wdt:P170 ?creator; wikibase:sitelinks ?links.
  ?creator wdt:P570 ?death. FILTER(YEAR(?death) < 1956)
  FILTER NOT EXISTS {{ VALUES ?ex {{ {sans} }} ?item wdt:P136|wdt:P180 ?ex. }}
  OPTIONAL {{ ?item wdt:P571 ?date }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
}} ORDER BY DESC(?links) LIMIT {limit}"""
    return get("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q))["results"]["bindings"]


def save(key, url):
    big, th = f"{OUT}/{key}.jpg", f"{OUT}/{key}-t.jpg"
    if not os.path.exists(big):
        im = Image.open(io.BytesIO(get(url, True))).convert("RGB")
        im.thumbnail((1400, 1400))
        im.save(big, "JPEG", quality=72, optimize=True, progressive=True)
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
T0 = time.time()
for key, name, kind, where in CATS:
    if time.time() - T0 > 40 * 60:
        print("temps dépassé, on s'arrête à", key); break
    try:
        if where is None:
            rows = sparql("FILTER(?links > 35)", 200)
        else:
            parts = []
            for prop, labels in where:
                vals = " ".join(f'"{l}"@en' for l in labels)
                parts.append(f"{{ VALUES ?lab {{ {vals} }} ?x rdfs:label ?lab. ?item wdt:{prop} ?x. }}")
            rows = sparql(" UNION ".join(parts), 400)
    except Exception as ex:
        print("requête impossible :", key, ex)
        continue
    n, par_peintre = 0, {}
    for b in rows:
        if n >= PAR_CAT:
            break
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        if qid in EXCLURE or not b["itemLabel"]["value"] or b["itemLabel"]["value"] == qid or TITRES_EXCLUS.search(b["itemLabel"]["value"]):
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
cats = [{"k": k, "n": n, "type": t, "nb": sum(1 for x in L if k in x["cats"])} for k, n, t, _ in CATS]
json.dump({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cats": [c for c in cats if c["nb"]], "items": L},
          open(f"{OUT}/oeuvres.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
keep = {x["img"] for x in L} | {x["th"] for x in L} | {f"{OUT}/oeuvres.json"}
for f in os.listdir(OUT):
    if f"{OUT}/{f}" not in keep:
        os.remove(f"{OUT}/{f}")
print(len(L), "œuvres,", done, "nouvelles")
