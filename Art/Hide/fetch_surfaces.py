"""Downloads the scanned surfaces used by the basement (Hide) from Poly Haven (CC0, https://polyhaven.com/license).
usage: python3 -I Art/Hide/fetch_surfaces.py      writes Art/Hide/Textures/T_<Name>_{D,N,M}.jpg
D colour, N normal (DirectX), M packed occlusion / roughness / metal."""
import concurrent.futures as cf, json, pathlib, urllib.request
OUT = pathlib.Path(__file__).resolve().parent / "Textures"
SETS = {  # our name: (Poly Haven id, size)
    "HideStain": ("concrete_wall_003", "2k"), "HidePaint": ("painted_concrete", "2k"), "HideRust": ("rusty_metal_02", "1k"),
    "HideNylon": ("terlenka", "1k"), "HideBoard": ("weathered_planks", "1k"), "HideLeather": ("fabric_leather_01", "1k"),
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
