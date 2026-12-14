# The cloth around the heads of the possessed: strips of old linen, wound by hand over the whole face, drawn in the space of the unposed head. Run with Tools/ue.py.
import unreal
fx = open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Editor/make_weapon_fx.py").read()
exec(fx[:fx.index("for f in sorted(os.listdir(TEX))")]); exec(fx[fx.index("class Fx(Mat)"):fx.index('CELL = "')])
STRIPS = """
struct FW {
 float hash(float3 p) { p = frac(p * .3183 + .1); p *= 17; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
 float noise(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(hash(i), hash(i + float3(1,0,0)), f.x), lerp(hash(i + float3(0,1,0)), hash(i + float3(1,1,0)), f.x), f.y),
   lerp(lerp(hash(i + float3(0,0,1)), hash(i + float3(1,0,1)), f.x), lerp(hash(i + float3(0,1,1)), hash(i + float3(1,1,1)), f.x), f.y), f.z); }
 // x: how high the cloth lies, in cm. y: shade of this strip. z: how deep in a fold.
 float3 strip(float3 p, float3 up, float wide, float seed, float there) {
  float s = dot(p, up) / wide + (noise(p * .13 + seed) - .5) * .9 + (noise(p * .45 + seed) - .5) * .16;
  float n = floor(s), f = s - n, keep = step(hash(float3(n, seed, 3)), there);
  float edge = smoothstep(0, .05, f) * (1 - smoothstep(.93, 1, f) * .35);
  float crease = noise(float3(s * 9, p.x * .12 + seed, p.y * .12)) * .075 + noise(p * 1.1 + n) * .05;
  return float3(keep * (.12 + .30 * edge + .10 * (1 - f) + crease * 1.7), hash(float3(n, seed, 7)), keep * (1 - edge)); }
 float4 all(float3 p) {
  float3 a = strip(p, normalize(float3(.10, .16, 1)), 3.6, 1.7, 2), b = strip(p, normalize(float3(-.34, -.22, 1)), 4.3, 5.1, .58), c = strip(p, normalize(float3(.75, .25, 1)), 4.0, 9.4, .3);
  float4 o = float4(a, 0); if (b.x > 0) o = float4(a.x * .45 + b.x, b.y, b.z, 1); if (c.x > 0) o = float4(o.x * .45 + c.x, c.y, c.z, 2);
  return o; }
} W;
"""
BUMP = STRIPS + """
float h = W.all(P).x * Deep + sin(P.z * 46) * sin((P.x + P.y) * 46) * .003 * saturate(1.6 - fwidth(P.z) * 12);
float3 x = ddx(WP), y = ddy(WP), r = cross(y, N), q = cross(N, x); float d = dot(x, r);
return normalize(abs(d) * N - sign(d) * (ddx(h) * r + ddy(h) * q) + N * 1e-9);"""
TINT = STRIPS + """
float4 w = W.all(P); float dirt = W.noise(P * .22 + 3) * .6 + W.noise(P * .9) * .4;
float3 c = Cloth * (.72 + .5 * w.y) * (.8 + .4 * W.noise(P * 3.1));
c = lerp(c, c * float3(.42, .33, .24), saturate(dirt * 2.2 - .7) * Dirt);
float low = saturate(1 - length((P - Mouth) / float3(5, 6, 3.6)));                  // breath and worse, where the mouth is
c = lerp(c, float3(.022, .008, .005), saturate(low * 1.7 * (.5 + dirt)) * Stain);
float3 e = float3(abs(P.x), P.yz) - Eye; e.z += W.noise(P * .8 + 11) * 1.2; float hollow = saturate(1.25 - length(e / float3(2.9, 4.5, 2.3)));   // sunk in over the eyes
float run = saturate(1 - abs(e.x + (W.noise(float3(P.z * .5, 2, 8)) - .5) * 1.4) / .9) * saturate(-e.z * .6) * saturate(1 + e.z / 9) * Run;                    // and run down from there
c = lerp(c, float3(.012, .006, .004), saturate(hollow * 1.6 + run * (.4 + dirt)));
return c * (1 - .85 * w.z);"""
m = Fx("M_Wrap", tangent_space_normal=False); mel.set_material_usage(m.m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH); mel.set_material_usage(m.m, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS)
p = m.e("VertexInterpolator"); mel.connect_material_expressions(m.e("PreSkinnedPosition"), "", p, ""); wp = m.e("WorldPosition"); n = m.e("VertexNormalWS")
face = unreal.load_asset("/Game/Characters/Elias/Built/Elias/Face/SKM_MHC_Elias_FaceMesh"); box = face.get_bounds(); print("face", box.origin, box.box_extent)
m.out(m.code(TINT, 3, P=p, Cloth=m.col("Cloth", (.075, .061, .043)), Dirt=m.num("Dirt", .9), Stain=m.num("Stain", .8), Mouth=m.col("Mouth", (0, 13.5, 168)), Eye=m.col("Eye", (3.2, 11.5, 175)), Run=m.num("Run", .7)), P.MP_BASE_COLOR)
m.out(m.code(BUMP, 3, P=p, WP=wp, N=n, Deep=m.num("Deep", 1.0)), P.MP_NORMAL); m.out(m.num("Rough", .93), P.MP_ROUGHNESS); m.out(m.num("Specular", .18), P.MP_SPECULAR)
wrap = m.done()
for i, k in enumerate((dict(), dict(Cloth=(.056, .050, .040), Dirt=1.0, Stain=.45, Run=0), dict(Cloth=(.090, .068, .043), Dirt=.85, Stain=1.0, Run=1))): instance("Wrap" + "ABC"[i], wrap, **k)
print("wrap done")
