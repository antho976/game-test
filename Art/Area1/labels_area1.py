"""Where each printed thing is on T_Area1Label_D.png: x, y, w, h in 2048 pixels, from the top left. Used by make_labels.py and area1_props.py."""
REG = {
    **{f"box{i}": (256 * (i % 8), 200 * (i // 8), 256, 148) for i in range(14)}, **{f"side{i}": (256 * (i % 8), 200 * (i // 8) + 149, 256, 50) for i in range(14)},
    "foil": (1536, 200, 256, 148), "price": (1536, 349, 256, 50), "leaflet": (1792, 200, 256, 199),
    **{f"bottle{i}": (384 * i, 400, 384, 158) for i in range(4)}, "carton": (1536, 400, 320, 158), "sticker": (1856, 400, 192, 158),
    "update": (0, 560, 448, 640), "clinic": (448, 560, 448, 640), "missing": (896, 560, 440, 620), "metro": (1336, 560, 712, 500), "note": (1336, 1062, 300, 400), "gas": (1640, 1062, 200, 200), "fire": (1844, 1062, 204, 200), "recipe": (1640, 1264, 200, 280), "yellow": (1844, 1264, 200, 280),
    "hours": (0, 1202, 420, 516), **{f"strip{i}": (422, 1202 + 52 * i, 596, 50) for i in range(8)}, "noentry": (1020, 1202, 314, 314), "voltage": (422, 1620, 280, 280), "deliveries": (0, 1724, 420, 150), "staff": (704, 1620, 314, 110), "meter": (704, 1732, 314, 168), "lost2": (1020, 1520, 314, 380),
    **{f"tag{i}": (128 * (i % 16), 1904 + 48 * (i // 16), 126, 46) for i in range(32)}, "plate": (0, 1876, 420, 26),
}
