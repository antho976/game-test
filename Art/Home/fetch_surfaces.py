"""Downloads the scanned surfaces used by the Home kit from Poly Haven (CC0, https://polyhaven.com/license).
usage: python3 -I Art/Home/fetch_surfaces.py      writes Art/Home/Textures/T_<Name>_{D,N,M}.jpg
D colour, N normal (DirectX), M packed occlusion / roughness / metal."""
import concurrent.futures as cf, json, pathlib, urllib.request
OUT = pathlib.Path(__file__).resolve().parent / "Textures"
SETS = {  # our name: (Poly Haven id, size)
    "Concrete": ("concrete_wall_007", "2k"), "Floor": ("old_wooden_floor_02", "2k"), "Plaster": ("painted_plaster_wall", "1k"),
    "Walnut": ("smoked_walnut_veneer", "1k"), "TableWood": ("wood_table_worn", "1k"), "Wool": ("poly_wool_herringbone", "1k"),
    "Waffle": ("waffle_pique_cotton", "1k"), "Linen": ("rough_linen", "1k"), "Rug": ("curly_teddy_natural", "1k"), "PaintedMetal": ("green_metal_rust", "1k"),
}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "generic-asset-fetcher/1.0"}), timeout=90).read()
def one(item):
    name, (pid, size) = item
    files, meta = json.loads(get(f"https://api.polyhaven.com/files/{pid}")), json.loads(get(f"https://api.polyhaven.com/info/{pid}"))
    for key, suffix in (("Diffuse", "D"), ("nor_dx", "N"), ("arm", "M")):
        (OUT / f"T_{name}_{suffix}.jpg").write_bytes(get(files[key][size]["jpg"]["url"]))
    return f"{name}: {pid} {size}, covers {meta.get('dimensions')} mm"
OUT.mkdir(exist_ok=True)
with cf.ThreadPoolExecutor(5) as ex: print("\n".join(ex.map(one, SETS.items())))
