"""A fighting knife in forged steel: a clipped point, a groove, a cross guard, a wrapped grip. Built with the tools of build_weapons.py (gun_parts.py runs it).
Made to be held: the grip at the origin, the blade along +X, the edge down (-Z)."""


def blade(part):
    if part == "blade":
        rows = []; n = 26                                                                  # sections along the blade: spine, where the bevel starts, edge
        for k in range(n + 1):
            t = k / n; x = 0.066 + 0.188 * t; spine = 0.0135 - 0.0200 * max(0, (t - .60) / .40) ** 1.5; edge = -0.0165 - 0.0022 * np.sin(np.pi * min(1, t / .8)) + 0.0118 * max(0, (t - .55) / .45) ** 2.1; edge = min(edge, spine - .0004); mid = spine - (spine - edge) * .52; w = 0.0023 * (1 - .72 * t ** 3); rows.append((x, spine, mid, edge, w))
        v, f = [], []
        for x, s, m, e, w in rows: v += [(x, -w * .8, s), (x, w * .8, s), (x, w, m), (x, 0.00012, e), (x, -0.00012, e), (x, -w, m)]
        for k in range(n):
            for j in range(6): a, b = k * 6 + j, k * 6 + (j + 1) % 6; f.append([a, b, b + 6, a + 6])
        f += [[5, 4, 3, 2, 1, 0], [n * 6 + j for j in range(6)]]; o = mesh("blade", v, f); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT"); finish(o, "Steel")
        for p in o.data.polygons: p.use_smooth = False
        for side in (-1, 1): box((0.100, 0.0007, 0.0034), (0.126, side * 0.0022, 0.0072), "Gunmetal", 0.0003)                                              # the groove
    if part == "grip":
        prism([(0.0575, -0.0290), (0.0660, -0.0300), (0.0650, -0.0180), (0.0668, 0.0), (0.0650, 0.0190), (0.0630, 0.0270), (0.0560, 0.0255), (0.0570, 0.0)], 0.0130, "Gunmetal", 0.0022, segments=3)
        prism([(-0.052, -0.0125), (-0.030, -0.0155), (-0.004, -0.0140), (0.026, -0.0160), (0.058, -0.0130), (0.058, 0.0125), (0.020, 0.0138), (-0.020, 0.0138), (-0.052, 0.0125)], 0.0215, "Wood", 0.0078, segments=4)
        x = -0.046
        while x < 0.052: o = tube((x, 0, -0.0008), (x + 0.0062, 0, -0.0008), 0.0150, "Tape", 18, bevel=0.0011); o.scale.y = 0.80; o.rotation_euler.z += 0.10; x += 0.0067      # leather, wound round it
        prism([(-0.066, -0.0120), (-0.060, -0.0165), (-0.050, -0.0150), (-0.050, 0.0150), (-0.060, 0.0165), (-0.066, 0.0120)], 0.0240, "Gunmetal", 0.0035, segments=3); tube((-0.0680, 0, 0), (-0.0650, 0, 0), 0.0048, "Brass", 16, bevel=0.0008)
    return join("SM_GT_Knife" + part.title())
