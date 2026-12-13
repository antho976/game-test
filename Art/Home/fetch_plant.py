"""The one model that is not ours: a potted plant from Poly Haven (CC0). Leaves are not worth faking.
usage: python3 -I Art/Home/fetch_plant.py      writes Art/Home/Plant/ and the textures next to the others"""
import json, pathlib, urllib.request
HERE = pathlib.Path(__file__).resolve().parent; PLANT = HERE / "Plant"; PLANT.mkdir(parents=True, exist_ok=True)
def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "generic-asset-fetcher/1.0"}), timeout=90).read()
files = json.loads(get("https://api.polyhaven.com/files/potted_plant_02")); g = files["gltf"]["1k"]["gltf"]
doc = json.loads(get(g["url"])); bin_name = doc["buffers"][0]["uri"]; assert "/" not in bin_name
doc.pop("images", None); doc.pop("textures", None); doc.pop("samplers", None)      # only the shape is wanted from here
for m in doc.get("materials", []): [m.pop(k, None) for k in ("pbrMetallicRoughness", "normalTexture", "occlusionTexture", "emissiveTexture", "extensions")]
(PLANT / "plant.gltf").write_text(json.dumps(doc)); (PLANT / bin_name).write_bytes(get(g["include"][bin_name]["url"]))
for part, ours in (("leaves", "Leaves"), ("pot", "Pot")):
    for key, suffix in ((f"{part}_diff", "D"), (f"{part}_nor_dx", "N"), (f"{part}_arm", "M")):
        hit = next((files[k] for k in files if k.lower().endswith(key) or k.lower() == key), None)
        if hit is None: print("missing", key); continue
        (HERE / "Textures" / f"T_{ours}_{suffix}.jpg").write_bytes(get(hit["1k"]["jpg"]["url"]))
(HERE / "Textures" / "T_LeavesCut_M.jpg").write_bytes(get(files["leaves_alpha"]["1k"]["jpg" if "jpg" in files["leaves_alpha"]["1k"] else "png"]["url"]))
print("plant:", [m["name"] for m in doc["materials"]])
