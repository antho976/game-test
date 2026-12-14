"""Downloads the scanned surfaces used by the first playable area from Poly Haven (CC0, https://polyhaven.com/license).
usage: python3 -I Art/Area1/fetch_surfaces.py      writes Art/Area1/Textures/T_<Name>_{D,N,M}.jpg
D colour, N normal (DirectX), M packed occlusion / roughness / metal."""
import concurrent.futures as cf, json, pathlib, urllib.request
OUT = pathlib.Path(__file__).resolve().parent / "Textures"
SETS = {  # our name: (Poly Haven id, size)
    "Area1Cobble": ("cobblestone_floor_08", "2k"), "Area1BrickWorn": ("worn_brick_wall", "2k"), "Area1BrickPaint": ("painted_worn_brick", "2k"), "Area1Peel": ("peeling_painted_wall", "2k"),
    "Area1WallTile": ("long_white_tiles", "1k"), "Area1FloorTile": ("worn_tile_floor", "2k"), "Area1Mossy": ("worn_mossy_plasterwall", "2k"), "Area1Corrugated": ("rusty_painted_metal", "1k"),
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
