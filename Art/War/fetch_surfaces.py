"""Downloads the scanned surfaces used by the War kit from Poly Haven (CC0, https://polyhaven.com/license).
usage: python3 -I Art/War/fetch_surfaces.py      writes Art/War/Textures/T_<Name>_{D,N,M}.jpg
D colour, N normal (DirectX), M packed occlusion / roughness / metal. Everything else the kit wears comes from Art/Home/Textures."""
import concurrent.futures as cf, json, pathlib, urllib.request
OUT = pathlib.Path(__file__).resolve().parent / "Textures"
SETS = {  # our name: (Poly Haven id, size)
    "WarMud": ("brown_mud_03", "2k"), "WarEarth": ("excavated_soil_wall", "2k"), "WarPlank": ("weathered_planks", "2k"), "WarRust": ("rust_coarse_01", "1k"),
    "WarHessian": ("hessian_230", "1k"), "WarAggregate": ("gravel_embedded_concrete", "1k"), "WarBunker": ("concrete_layers_02", "2k"),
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
