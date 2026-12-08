"""Copie dans le dépôt une sélection d'œuvres célèbres du domaine public.

Sources : The Met (Open Access, CC0) et l'Art Institute of Chicago.
Les images sont servies par GitHub Pages avec le hub, donc pas de blocage
d'images distantes sur l'iPad, et ça marche même si un musée change d'adresse.
"""
import io, json, os, sys, time, urllib.request

from PIL import Image

OUT = "oeuvres"
MAX = int(os.environ.get("OEUVRES_MAX", "60"))
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}
os.makedirs(OUT, exist_ok=True)


def get(url, binary=False, tries=3):
    for k in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
            return r if binary else json.loads(r)
        except Exception as ex:
            err = ex
            time.sleep(1 + k)
    raise err


def save(key, data, meta):
    big, th = f"{OUT}/{key}.jpg", f"{OUT}/{key}-t.jpg"
    if not os.path.exists(big):
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((1800, 1800))
        im.save(big, "JPEG", quality=80, optimize=True, progressive=True)
        im.thumbnail((320, 320))
        im.save(th, "JPEG", quality=75, optimize=True)
    return {**meta, "img": big, "th": th}


old = {}
try:
    old = {x["img"]: x for x in json.load(open(f"{OUT}/oeuvres.json"))["items"]}
except Exception:
    pass
items = []

# --- The Met : chefs-d'œuvre (« highlights ») de peinture, domaine public
try:
    ids = []
    for dep in (11, 21, 6):  # peintures européennes, art moderne, art asiatique
        r = get(f"https://collectionapi.metmuseum.org/public/collection/v1/search?isHighlight=true&hasImages=true&departmentId={dep}&q=painting")
        ids += (r.get("objectIDs") or [])[:60]
    for oid in ids:
        if len(items) >= MAX * 2 // 3:
            break
        key = f"met-{oid}"
        if f"{OUT}/{key}.jpg" in old:
            items.append(old[f"{OUT}/{key}.jpg"]); continue
        try:
            o = get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
            if not o.get("isPublicDomain") or not o.get("primaryImage") or o.get("classification") not in ("Paintings", "Painting", ""):
                continue
            meta = {"t": o.get("title", ""), "a": o.get("artistDisplayName", ""), "d": o.get("objectDate", ""), "src": "The Met"}
            items.append(save(key, get(o["primaryImage"], True), meta))
            print("ok", key, meta["t"][:50])
        except Exception as ex:
            print("met ignoré", oid, ex)
        time.sleep(.1)
except Exception as ex:
    print("Met indisponible :", ex)

# --- Art Institute of Chicago : œuvres mises en avant, domaine public
try:
    r = get("https://api.artic.edu/api/v1/artworks/search?query[bool][must][][term][is_public_domain]=true&query[bool][must][][term][is_boosted]=true&query[bool][must][][term][artwork_type_id]=1&fields=id,title,artist_title,date_display,image_id&limit=60")
    for x in r.get("data", []):
        if len(items) >= MAX or not x.get("image_id"):
            continue
        key = f"aic-{x['id']}"
        if f"{OUT}/{key}.jpg" in old:
            items.append(old[f"{OUT}/{key}.jpg"]); continue
        try:
            data = get(f"https://www.artic.edu/iiif/2/{x['image_id']}/full/1686,/0/default.jpg", True)
            items.append(save(key, data, {"t": x.get("title", ""), "a": x.get("artist_title") or "", "d": x.get("date_display") or "", "src": "Art Institute of Chicago"}))
            print("ok", key, x.get("title", "")[:50])
        except Exception as ex:
            print("aic ignoré", x["id"], ex)
        time.sleep(.2)
except Exception as ex:
    print("AIC indisponible :", ex)

if len(items) < 6:
    print("Trop peu d'œuvres récupérées, rien n'est changé.")
    sys.exit(0)
json.dump({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "items": items}, open(f"{OUT}/oeuvres.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
keep = {x["img"] for x in items} | {x["th"] for x in items} | {f"{OUT}/oeuvres.json"}
for f in os.listdir(OUT):
    if f"{OUT}/{f}" not in keep:
        os.remove(f"{OUT}/{f}")
print(len(items), "œuvres")
