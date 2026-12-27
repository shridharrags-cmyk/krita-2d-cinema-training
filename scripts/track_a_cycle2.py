import os, sys, math
import numpy as np
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QImage, QPainter, QPainterPath, QColor, QBrush, QPen,
    QLinearGradient, QRadialGradient
)
sys.path.insert(0, "/root/krita_studio")
from krita_cinema_engine import (
    KritaCinemaDoc, new_layer_image, make_painter,
    chain_from_polyline, path_from_segments, eval_cubic_chain,
    draw_tapered_ink, draw_sumie_bristle_ribbon, smooth_noise_2d
)

W, H = 1280, 720

def paint_sky_and_moon():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Rich cinematic night sky (deep indigo zenith -> misty cyan-teal horizon)
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.0, QColor(5, 10, 24))
    grad.setColorAt(0.38, QColor(12, 26, 52))
    grad.setColorAt(0.72, QColor(20, 50, 76))
    grad.setColorAt(1.0, QColor(8, 18, 30))
    p.fillRect(0, 0, W, H, grad)

    # Subtle starfield in upper sky
    rng = np.random.default_rng(7)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(95):
        sx = rng.uniform(0, W)
        sy = rng.uniform(0, H * 0.42)
        sr = rng.uniform(0.6, 1.8)
        sa = int(rng.uniform(45, 165))
        p.setBrush(QColor(210, 238, 255, sa))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    # Luminous moon + layered atmospheric corona
    mx, my = 965.0, 158.0
    for r, col in [
        (420, QColor(55, 145, 200, 24)),
        (265, QColor(105, 205, 245, 42)),
        (150, QColor(175, 238, 255, 82)),
        (96,  QColor(235, 252, 255, 145)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    # Moon disc with subtle painted lunar maria
    moon_path = QPainterPath()
    moon_path.addEllipse(QPointF(mx, my), 74, 74)
    mgrad = QRadialGradient(mx - 15, my - 15, 85)
    mgrad.setColorAt(0.0, QColor(253, 255, 255))
    mgrad.setColorAt(0.75, QColor(222, 245, 255))
    mgrad.setColorAt(1.0, QColor(168, 218, 242))
    p.fillPath(moon_path, mgrad)
    p.save()
    p.setClipPath(moon_path)
    for cx, cy, cr, ca in [
        (mx - 22, my - 12, 24, 24), (mx + 14, my - 22, 18, 20),
        (mx + 20, my + 10, 26, 22), (mx - 8, my + 24, 19, 18),
        (mx - 30, my + 15, 15, 16)
    ]:
        cg = QRadialGradient(cx, cy, cr)
        cg.setColorAt(0.0, QColor(130, 172, 205, ca))
        cg.setColorAt(1.0, QColor(130, 172, 205, 0))
        p.setBrush(cg)
        p.drawEllipse(QPointF(cx, cy), cr, cr)
    p.restore()

    # Painterly brushstroke clouds (layered overlapping soft dabs, not simple ovals)
    for cx, cy, span, h_c, alpha in [
        (240, 145, 260, 28, 28), (610, 188, 310, 32, 34),
        (890, 228, 340, 30, 44), (1140, 128, 210, 24, 28),
        (420, 285, 360, 36, 24), (780, 315, 300, 30, 32)
    ]:
        for k in range(18):
            t = k / 17.0
            ox = (t - 0.5) * span + rng.uniform(-22, 22)
            oy = math.sin(t * math.pi) * (-h_c * 0.5) + rng.uniform(-10, 10)
            rw = rng.uniform(35, 85)
            rh = rng.uniform(10, 24)
            # Lit silver-cyan upper edge + dark indigo belly
            cg = QLinearGradient(cx + ox, cy + oy - rh, cx + ox, cy + oy + rh)
            cg.setColorAt(0.0, QColor(165, 225, 248, alpha))
            cg.setColorAt(0.45, QColor(52, 95, 130, int(alpha * 0.8)))
            cg.setColorAt(1.0, QColor(14, 28, 48, 0))
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx + ox, cy + oy), rw, rh)
    p.end()
    return img

def draw_bamboo_leaf_cluster(p, x, y, scale, color, rim_color, side=1, seed=1):
    rng = np.random.default_rng(seed)
    n_leaves = int(rng.integers(5, 9))
    for i in range(n_leaves):
        ang = side * (0.25 + i * 0.22) + rng.uniform(-0.18, 0.18)
        llen = scale * rng.uniform(28, 56)
        wmax = scale * rng.uniform(4.0, 7.5)
        lx = x + math.sin(ang) * llen
        ly = y + math.cos(ang) * llen * 0.55 + rng.uniform(-8, 14)
        mx = (x + lx) * 0.5 + side * 6
        my = (y + ly) * 0.5 - 7
        leaf = QPainterPath()
        leaf.moveTo(x, y)
        leaf.quadTo(mx, my - wmax, lx, ly)
        leaf.quadTo(mx, my + wmax * 0.7, x, y)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPath(leaf)
        if rim_color and i < 3:
            p.setPen(QPen(rim_color, 1.1))
            p.drawLine(QPointF(x, y), QPointF(lx * 0.85 + x * 0.15, ly * 0.85 + y * 0.15))

def draw_bamboo_stalk(p, x_bot, x_top, w, color, rim_color=None, seed=1, dense_leaves=True):
    rng = np.random.default_rng(seed)
    n_seg = 7
    pts = []
    for i in range(n_seg + 1):
        t = i / n_seg
        x = x_bot + (x_top - x_bot) * t + math.sin(t * 2.2 + seed) * 8.0
        y = H + 20 - (H + 65) * t
        pts.append((x, y))
    for i in range(n_seg):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        sw = w * (1.0 - 0.15 * (i / n_seg))
        path = QPainterPath()
        path.moveTo(x0 - sw * 0.5, y0)
        path.lineTo(x1 - sw * 0.48, y1)
        path.lineTo(x1 + sw * 0.48, y1)
        path.lineTo(x0 + sw * 0.5, y0)
        path.closeSubpath()
        grad = QLinearGradient(x0 - sw * 0.5, y0, x0 + sw * 0.5, y0)
        grad.setColorAt(0.0, color.darker(165))
        grad.setColorAt(0.58, color)
        grad.setColorAt(0.88, rim_color if rim_color else color.lighter(120))
        grad.setColorAt(1.0, rim_color.lighter(120) if rim_color else color.lighter(135))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawPath(path)
        # Double bamboo culm ridge
        p.setPen(QPen(color.darker(200), max(1.6, sw * 0.13)))
        p.drawLine(QPointF(x1 - sw * 0.56, y1), QPointF(x1 + sw * 0.56, y1))
        if rim_color:
            p.setPen(QPen(rim_color, max(1.0, sw * 0.07)))
            p.drawLine(QPointF(x1 - sw * 0.45, y1 - 2.2), QPointF(x1 + sw * 0.54, y1 - 2.2))
        if dense_leaves and i >= 2 and rng.random() < 0.82:
            side = 1 if rng.random() < 0.5 else -1
            draw_bamboo_leaf_cluster(p, x1, y1, w / 22.0, color.darker(120), rim_color, side=side, seed=seed * 31 + i)

def paint_bamboo_and_ground():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Layered distant mountain silhouettes
    for ridge, col1, col2 in [
        ([(0, 470), (200, 405), (430, 448), (690, 382), (940, 435), (1180, 378), (W, 420)],
         QColor(18, 42, 66, 200), QColor(10, 22, 38, 255)),
        ([(0, 520), (260, 475), (520, 505), (810, 462), (1090, 495), (W, 470)],
         QColor(13, 32, 50, 230), QColor(7, 16, 28, 255)),
    ]:
        mp = QPainterPath()
        mp.moveTo(0, H)
        for rx, ry in ridge:
            mp.lineTo(rx, ry)
        mp.lineTo(W, H)
        mp.closeSubpath()
        mg = QLinearGradient(0, 380, 0, H)
        mg.setColorAt(0.0, col1)
        mg.setColorAt(1.0, col2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mg)
        p.drawPath(mp)

    # Far misty bamboo stalks
    far_specs = [
        (65, 92, 13), (145, 128, 11), (225, 248, 15), (320, 302, 10),
        (595, 578, 10), (745, 765, 13), (840, 822, 12), (935, 955, 14),
        (1045, 1030, 12), (1145, 1168, 15), (1215, 1198, 11)
    ]
    for idx, (xb, xt, bw) in enumerate(far_specs):
        draw_bamboo_stalk(p, xb, xt, bw, QColor(18, 48, 66, 175), QColor(85, 165, 198, 140), seed=idx + 10)

    # Midground hero bamboo stalks
    mid_specs = [
        (26, 8, 34), (112, 142, 24), (1095, 1068, 26), (1210, 1244, 38)
    ]
    for idx, (xb, xt, bw) in enumerate(mid_specs):
        draw_bamboo_stalk(p, xb, xt, bw, QColor(11, 32, 46, 250), QColor(125, 222, 248, 225), seed=idx + 70)

    # Lush overhanging bamboo foliage canopy framing top-left and top-right
    for cx, cy, sc, side, sd in [
        (80, 45, 1.7, 1, 201), (195, 28, 1.5, 1, 202), (320, 18, 1.2, 1, 203),
        (1190, 42, 1.8, -1, 204), (1065, 25, 1.4, -1, 205), (55, 150, 1.4, 1, 206),
        (1235, 165, 1.5, -1, 207)
    ]:
        draw_bamboo_leaf_cluster(p, cx, cy, sc, QColor(8, 24, 36, 235), QColor(110, 210, 240, 170), side=side, seed=sd)

    # Textured moonlit forest ground + blades of grass
    gpath = QPainterPath()
    gpath.moveTo(0, 608)
    gpath.cubicTo(320, 584, 780, 614, W, 578)
    gpath.lineTo(W, H)
    gpath.lineTo(0, H)
    gpath.closeSubpath()
    gg = QLinearGradient(0, 575, 0, H)
    gg.setColorAt(0.0, QColor(14, 32, 48))
    gg.setColorAt(0.5, QColor(8, 18, 30))
    gg.setColorAt(1.0, QColor(4, 9, 16))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(gg)
    p.drawPath(gpath)

    # Grass blades along the ground ridge
    rng = np.random.default_rng(333)
    for _ in range(140):
        gx = rng.uniform(0, W)
        gy = 595 + math.sin(gx * 0.008) * 12 + rng.uniform(0, 55)
        gh = rng.uniform(14, 34)
        lean = rng.uniform(-14, 18)
        gsegs = chain_from_polyline([(gx, gy), (gx + lean * 0.4, gy - gh * 0.55), (gx + lean, gy - gh)])
        draw_tapered_ink(p, gsegs, w_min=0.8, w_max=2.6, color=(10, 24, 36, 225), taper_in=0.05, taper_out=0.65)
    p.end()
    return img

def paint_volumetric_moonbeams():
    """Soft volumetric moonbeam shafts (blurred natively by Krita!)."""
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    for sx, sw, a in [(940, 195, 58), (745, 145, 42), (515, 120, 30), (1120, 140, 36)]:
        beam = QPainterPath()
        beam.moveTo(sx, -20)
        beam.lineTo(sx + sw, -20)
        beam.lineTo(sx - 380 + sw * 1.5, H + 20)
        beam.lineTo(sx - 380, H + 20)
        beam.closeSubpath()
        bg = QLinearGradient(sx, 0, sx - 320, H)
        bg.setColorAt(0.0, QColor(165, 238, 255, a))
        bg.setColorAt(0.55, QColor(95, 195, 235, int(a * 0.45)))
        bg.setColorAt(1.0, QColor(40, 110, 150, 0))
        p.setBrush(bg)
        p.drawPath(beam)
    # Soft drifting mist ribbons near ground
    rng = np.random.default_rng(55)
    for _ in range(16):
        x = rng.uniform(-60, W + 60)
        y = rng.uniform(550, 690)
        rx = rng.uniform(180, 360)
        ry = rng.uniform(28, 62)
        mg = QRadialGradient(x, y, rx)
        mg.setColorAt(0.0, QColor(140, 220, 248, 52))
        mg.setColorAt(1.0, QColor(30, 90, 130, 0))
        p.setBrush(mg)
        p.drawEllipse(QPointF(x, y), rx, ry)
    p.end()
    return img

def draw_ichimatsu_pattern(p, clip_path, origin_x, origin_y, angle_deg, sq=24):
    """Draw perspective-angled emerald & charcoal checkered haori fabric inside clip_path."""
    p.save()
    p.setClipPath(clip_path)
    p.fillPath(clip_path, QColor(20, 128, 96))
    p.translate(origin_x, origin_y)
    p.rotate(angle_deg)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(15, 20, 26))
    for r in range(-10, 14):
        for c in range(-12, 16):
            if (r + c) % 2 == 0:
                wx = c * sq + math.sin(r * 0.55) * 4.5
                wy = r * sq + math.sin(c * 0.45) * 6.5
                p.drawRect(QRectF(wx, wy, sq + 0.5, sq + 0.5))
    p.restore()

def paint_swordsman_v2():
    """
    Cycle A2 Heroic Anime Swordsman (1:6.5 anime proportions, dynamic 35-deg forward iaido lunge,
    real layered jagged anime hair, sculpted hakama folds, waraji sandals, double-handed katana grip).
    """
    base = new_layer_image(W, H)
    shad = new_layer_image(W, H)
    rim  = new_layer_image(W, H)
    ink  = new_layer_image(W, H)

    pb, ps, pr, pi = make_painter(base), make_painter(shad), make_painter(rim), make_painter(ink)
    sdir = (-0.75, 0.66)  # Moon key light from upper-right

    # --- 1. BILLOWING BACK HAORI COAT TAIL (MULTI-FOLD DRAPERY) ---
    haori_back = [
        (378, 358), (322, 372), (242, 392), (146, 412), (108, 438),
        (134, 466), (195, 456), (172, 492), (248, 496), (328, 480),
        (398, 468), (425, 422), (412, 368)
    ]
    hb_segs = chain_from_polyline(haori_back, tension=0.30, closed=True)
    hb_path = path_from_segments(hb_segs, closed=True)
    draw_ichimatsu_pattern(pb, hb_path, 280, 425, -14.0, sq=24)

    # Rich Notan drapery shadow folds on haori
    ps.save()
    ps.setClipPath(hb_path)
    hg = QLinearGradient(410, 355, 130, 500)
    hg.setColorAt(0.0, QColor(12, 24, 52, 40))
    hg.setColorAt(0.45, QColor(10, 20, 48, 125))
    hg.setColorAt(1.0, QColor(6, 12, 32, 195))
    ps.fillPath(hb_path, hg)
    # Deep shadow troughs inside folds
    for fold_poly in [
        [(368, 385), (275, 422), (168, 454), (195, 466), (298, 438), (382, 402)],
        [(392, 422), (318, 458), (228, 485), (255, 495), (345, 472), (402, 440)]
    ]:
        fp = path_from_segments(chain_from_polyline(fold_poly, closed=True), closed=True)
        ps.fillPath(fp, QColor(6, 14, 38, 135))
    ps.restore()

    draw_tapered_ink(pr, chain_from_polyline([(110, 436), (150, 412), (242, 392), (322, 372), (380, 358)]), w_min=1.6, w_max=4.8, color=(135, 242, 255, 240))
    draw_tapered_ink(pi, hb_segs, w_min=1.4, w_max=3.8, color=(8, 11, 20, 255), shadow_dir=sdir)
    for fpts in [
        [(372, 384), (280, 420), (175, 452)],
        [(390, 418), (312, 456), (220, 482)],
        [(325, 396), (235, 418), (150, 438)],
    ]:
        draw_tapered_ink(pi, chain_from_polyline(fpts), w_min=0.8, w_max=2.4, color=(10, 14, 24, 230))

    # --- 2. SCULPTED LEGS (PLEATED HAKAMA + KYAHAN + WARAJI SANDALS) ---
    # Back trailing leg (dynamic straight thrust from hip to ankle)
    bleg = [
        (366, 468), (332, 502), (288, 536), (252, 566), (222, 608),
        (206, 616), (232, 624), (256, 612), (282, 578), (324, 552),
        (374, 520), (408, 478)
    ]
    bl_segs = chain_from_polyline(bleg, tension=0.22, closed=True)
    bl_path = path_from_segments(bl_segs, closed=True)
    pb.fillPath(bl_path, QColor(18, 22, 34))
    ps.fillPath(bl_path, QColor(8, 12, 28, 115))
    # Back kyahan wrap + sandal
    bwrap = QPainterPath()
    bwrap.moveTo(256, 564); bwrap.lineTo(282, 578); bwrap.lineTo(254, 612); bwrap.lineTo(226, 604); bwrap.closeSubpath()
    pb.fillPath(bwrap, QColor(215, 224, 236))
    draw_tapered_ink(pi, bl_segs, w_min=1.5, w_max=3.6, color=(7, 9, 16, 255), shadow_dir=sdir)

    # Front lunging leg (bent athletic knee + crisp pleated hakama)
    fleg = [
        (405, 462), (468, 482), (516, 514), (522, 534), (506, 562),
        (492, 618), (518, 625), (462, 628), (464, 566), (468, 536),
        (418, 518), (378, 492)
    ]
    fl_segs = chain_from_polyline(fleg, tension=0.22, closed=True)
    fl_path = path_from_segments(fl_segs, closed=True)
    pb.fillPath(fl_path, QColor(24, 30, 44))
    # Hakama shadow trough
    fsh = QPainterPath()
    fsh.moveTo(382, 490); fsh.lineTo(468, 520); fsh.lineTo(464, 558); fsh.lineTo(418, 518); fsh.closeSubpath()
    ps.fillPath(fsh, QColor(8, 12, 28, 130))
    # White kyahan shin wrap with cross-bindings
    fwrap = QPainterPath()
    fwrap.moveTo(466, 558); fwrap.lineTo(506, 558); fwrap.lineTo(494, 614); fwrap.lineTo(463, 614); fwrap.closeSubpath()
    pb.fillPath(fwrap, QColor(232, 238, 246))
    for y_str in [570, 586, 602]:
        draw_tapered_ink(pi, chain_from_polyline([(465, y_str), (503, y_str + 5)]), w_min=1.0, w_max=1.8, color=(20, 26, 38, 220))
    # Red waraji sandal strap
    draw_tapered_ink(pi, chain_from_polyline([(464, 624), (512, 624)]), w_min=2.4, w_max=3.2, color=(155, 36, 44, 255))
    # Rim highlight on front thigh & shin
    draw_tapered_ink(pr, chain_from_polyline([(412, 464), (470, 484), (516, 514), (506, 558), (494, 612)]), w_min=1.4, w_max=4.0, color=(135, 240, 255, 225))
    draw_tapered_ink(pi, fl_segs, w_min=1.5, w_max=3.8, color=(7, 9, 16, 255), shadow_dir=sdir)
    # Hakama pleats
    for ppts in [[(405, 474), (455, 496), (488, 524)], [(394, 484), (442, 508), (472, 534)]]:
        draw_tapered_ink(pi, chain_from_polyline(ppts), w_min=0.8, w_max=2.0, color=(8, 12, 22, 210))

    # --- 3. DYNAMIC FORWARD-LEANING TORSO (CORPS GAKURAN + COLLAR + BELT + HAORI LAPEL) ---
    torso = [
        (414, 344), (464, 342), (488, 376), (462, 452),
        (444, 474), (376, 474), (372, 428), (386, 368)
    ]
    t_segs = chain_from_polyline(torso, tension=0.22, closed=True)
    t_path = path_from_segments(t_segs, closed=True)
    pb.fillPath(t_path, QColor(22, 26, 38))
    # Standing gakuran collar
    collar = QPainterPath()
    collar.moveTo(426, 336); collar.lineTo(462, 338); collar.lineTo(464, 354); collar.lineTo(422, 352); collar.closeSubpath()
    pb.fillPath(collar, QColor(26, 32, 46))
    # Brass uniform buttons
    pb.setPen(Qt.PenStyle.NoPen)
    pb.setBrush(QColor(228, 198, 118))
    for bx, by in [(458, 366), (454, 392), (448, 418)]:
        pb.drawEllipse(QPointF(bx, by), 2.8, 2.8)
    # White corps belt + buckle
    belt = QPainterPath()
    belt.moveTo(374, 452); belt.lineTo(454, 448); belt.lineTo(448, 468); belt.lineTo(375, 471); belt.closeSubpath()
    pb.fillPath(belt, QColor(238, 244, 250))
    pb.setBrush(QColor(180, 192, 206))
    pb.drawRect(QRectF(424, 450, 14, 17))
    draw_tapered_ink(pi, t_segs, w_min=1.4, w_max=3.4, color=(8, 10, 18, 255), shadow_dir=sdir)

    # Haori front shoulder drape & lapel (connects back haori naturally over shoulder!)
    lapel = [(388, 348), (434, 346), (442, 378), (420, 444), (382, 456), (368, 405)]
    lp_segs = chain_from_polyline(lapel, tension=0.25, closed=True)
    lp_path = path_from_segments(lp_segs, closed=True)
    draw_ichimatsu_pattern(pb, lp_path, 400, 395, 8.0, sq=22)
    draw_tapered_ink(pr, chain_from_polyline([(392, 348), (434, 346)]), w_min=1.5, w_max=3.8, color=(145, 244, 255, 220))
    draw_tapered_ink(pi, lp_segs, w_min=1.2, w_max=3.0, color=(8, 10, 18, 255), shadow_dir=sdir)

    # --- 4. HEROIC ANIME HEAD & SHARP 3/4 PROFILE FACE (UFOTABLE PROPORTIONS) ---
    # Neck with sternocleidomastoid shadow
    neck = QPainterPath()
    neck.moveTo(432, 316); neck.lineTo(456, 318); neck.lineTo(458, 344); neck.lineTo(428, 342); neck.closeSubpath()
    pb.fillPath(neck, QColor(242, 210, 190))
    nsh = QPainterPath()
    nsh.moveTo(432, 316); nsh.lineTo(456, 318); nsh.lineTo(446, 334); nsh.lineTo(430, 332); nsh.closeSubpath()
    ps.fillPath(nsh, QColor(120, 68, 78, 130))

    # Crisp angular anime 3/4 face (forehead -> brow dip -> sharp nose -> lips -> pointed chin -> jawline)
    face_pts = [
        (444, 266), (476, 268), (484, 282), (486, 290),
        (492, 298), (486, 302), (487, 308), (483, 314),
        (476, 323), (456, 322), (438, 306), (435, 284)
    ]
    face_segs = chain_from_polyline(face_pts, tension=0.18, closed=True)
    face_path = path_from_segments(face_segs, closed=True)
    pb.fillPath(face_path, QColor(250, 224, 206))

    # Sharp cel shadow on back cheek & under brow
    fsh = QPainterPath()
    fsh.moveTo(435, 284); fsh.lineTo(456, 280); fsh.lineTo(452, 304); fsh.lineTo(474, 322); fsh.lineTo(456, 322); fsh.lineTo(438, 306); fsh.closeSubpath()
    ps.fillPath(fsh, QColor(125, 76, 94, 96))

    # Demon Slayer forehead scar (subtle jagged burgundy-crimson mark on upper brow)
    scar = QPainterPath()
    scar.moveTo(466, 268); scar.lineTo(476, 271); scar.lineTo(473, 276); scar.lineTo(479, 279); scar.lineTo(471, 282); scar.lineTo(465, 276); scar.closeSubpath()
    pb.fillPath(scar, QColor(156, 48, 56, 195))

    # Moonlight cyan edge on nose bridge & forehead
    draw_tapered_ink(pr, chain_from_polyline([(476, 268), (485, 284), (491, 298), (486, 310)]), w_min=1.0, w_max=2.6, color=(185, 248, 255, 225))
    # Colored warm-plum anime face lineart (ufotable technique!)
    draw_tapered_ink(pi, face_segs, w_min=0.9, w_max=2.1, color=(38, 20, 28, 255), shadow_dir=sdir)

    # Sharp, intense ufotable anime eye
    sclera = QPainterPath()
    sclera.moveTo(463, 291); sclera.quadTo(474, 286, 483, 291); sclera.quadTo(475, 298, 464, 296); sclera.closeSubpath()
    pb.fillPath(sclera, QColor(252, 253, 255))
    # Layered crimson-burgundy iris
    iris_g = QRadialGradient(475, 293, 5.2)
    iris_g.setColorAt(0.0, QColor(235, 92, 96))
    iris_g.setColorAt(0.55, QColor(145, 26, 38))
    iris_g.setColorAt(1.0, QColor(52, 10, 20))
    pb.setPen(Qt.PenStyle.NoPen)
    pb.setBrush(iris_g)
    pb.drawEllipse(QPointF(475.5, 292.5), 4.6, 4.9)
    pb.setBrush(QColor(20, 6, 12))
    pb.drawEllipse(QPointF(475.8, 292.8), 2.0, 2.3)
    # Twin sharp catchlights
    pb.setBrush(QColor(255, 255, 255))
    pb.drawEllipse(QPointF(477.8, 290.6), 1.6, 1.3)
    pb.drawEllipse(QPointF(473.5, 294.6), 0.9, 0.9)
    # Winged upper eyelash + fierce angled brow
    draw_tapered_ink(pi, chain_from_polyline([(461, 291), (473, 286.5), (484.5, 291.5)]), w_min=1.5, w_max=3.1, color=(14, 8, 16, 255))
    draw_tapered_ink(pi, chain_from_polyline([(460, 283), (473, 281.5), (485, 286)]), w_min=1.1, w_max=2.4, color=(28, 12, 18, 255))
    # Gritted determined mouth
    draw_tapered_ink(pi, chain_from_polyline([(478, 311), (485, 310)]), w_min=0.9, w_max=1.6, color=(48, 20, 28, 245))

    # --- 5. LAYERED JAGGED ANIME HAIR (INDIVIDUAL TAPERED LOCKS!) ---
    # Base cranial hair mass
    hair_core = [
        (482, 272), (478, 258), (462, 248), (436, 248), (414, 260),
        (408, 282), (422, 304), (442, 304), (446, 284), (458, 274), (474, 274)
    ]
    hc_path = path_from_segments(chain_from_polyline(hair_core, tension=0.25, closed=True), closed=True)
    hgrad = QLinearGradient(485, 245, 385, 310)
    hgrad.setColorAt(0.0, QColor(115, 28, 42))
    hgrad.setColorAt(0.5, QColor(44, 16, 26))
    hgrad.setColorAt(1.0, QColor(16, 9, 16))
    pb.fillPath(hc_path, hgrad)

    # 12 individual dynamic swept-back tapered hair spikes/locks
    locks = [
        # (root1, mid, tip, root2)
        [(476, 260), (460, 242), (438, 236), (456, 252)],
        [(464, 252), (435, 238), (402, 236), (438, 252)],
        [(448, 250), (412, 240), (376, 246), (420, 258)],
        [(434, 256), (395, 252), (358, 262), (410, 268)],
        [(424, 266), (386, 268), (354, 280), (408, 280)],
        [(422, 278), (390, 284), (366, 298), (414, 292)],
        [(426, 290), (400, 298), (382, 314), (424, 304)],
        [(432, 300), (414, 312), (402, 326), (436, 310)],
        # Swept forehead bangs
        [(476, 266), (484, 274), (492, 280), (470, 272)],
        [(462, 264), (468, 278), (466, 290), (452, 274)],
        [(450, 268), (452, 286), (446, 304), (438, 284)],
    ]
    for lk in locks:
        lsegs = chain_from_polyline(lk, tension=0.22, closed=True)
        lpath = path_from_segments(lsegs, closed=True)
        pb.fillPath(lpath, hgrad)
        draw_tapered_ink(pi, lsegs, w_min=1.0, w_max=2.6, color=(10, 7, 14, 255), shadow_dir=sdir)
    # Crisp cyan moonlit hair rim highlights on upper crown spikes
    for rpts in [
        [(478, 262), (460, 243), (438, 236)],
        [(458, 250), (432, 239), (402, 236)],
        [(438, 250), (408, 242), (376, 246)],
    ]:
        draw_tapered_ink(pr, chain_from_polyline(rpts), w_min=1.2, w_max=3.4, color=(160, 245, 255, 235))

    # Trailing Hanafuda earring
    ep = QPainterPath()
    ep.moveTo(438, 304); ep.lineTo(416, 326); ep.lineTo(426, 333); ep.lineTo(445, 309); ep.closeSubpath()
    pb.fillPath(ep, QColor(248, 245, 238))
    pb.setBrush(QColor(208, 42, 48))
    pb.drawEllipse(QPointF(431, 317), 3.6, 3.6)
    draw_tapered_ink(pi, chain_from_polyline([(438, 304), (416, 326), (426, 333), (445, 309)], closed=True), w_min=0.8, w_max=1.5, color=(16, 14, 20, 255))

    # --- 6. ARTICULATED ARMS + DOUBLE-HANDED KATANA GRIP ---
    # Back arm (left arm reaching across to bottom of hilt)
    barm = [(458, 354), (502, 374), (534, 378), (534, 396), (496, 396), (452, 382)]
    ba_segs = chain_from_polyline(barm, tension=0.22, closed=True)
    pb.fillPath(path_from_segments(ba_segs, closed=True), QColor(18, 24, 36))
    draw_tapered_ink(pi, ba_segs, w_min=1.2, w_max=2.8, color=(8, 10, 18, 255))

    # Front arm (flowing wide haori sleeve + tapered forearm cuff)
    farm = [(408, 356), (458, 358), (508, 366), (554, 360), (558, 380), (512, 394), (454, 408), (402, 392)]
    fa_segs = chain_from_polyline(farm, tension=0.26, closed=True)
    fa_path = path_from_segments(fa_segs, closed=True)
    draw_ichimatsu_pattern(pb, fa_path, 470, 380, -4.0, sq=20)
    ps.save(); ps.setClipPath(fa_path)
    ps.fillPath(fa_path, QColor(10, 22, 46, 85))
    ps.restore()
    draw_tapered_ink(pr, chain_from_polyline([(412, 356), (462, 358), (510, 366), (554, 360)]), w_min=1.4, w_max=3.6, color=(145, 244, 255, 230))
    draw_tapered_ink(pi, fa_segs, w_min=1.4, w_max=3.4, color=(8, 10, 18, 255), shadow_dir=sdir)

    # Katana Tsuka (diamond-wrapped hilt) + Tsuba + Curved Black Nichirin Blade
    draw_tapered_ink(pi, chain_from_polyline([(506, 398), (570, 360)]), w_min=8.8, w_max=9.6, color=(16, 16, 24, 255), taper_in=0.02, taper_out=0.02)
    # Diamond tsuka-ito red-crimson wrap accents
    for t in [0.18, 0.36, 0.54, 0.72]:
        hx = 506 + (570 - 506) * t
        hy = 398 + (360 - 398) * t
        pb.setBrush(QColor(168, 36, 44))
        pb.drawEllipse(QPointF(hx, hy), 2.8, 2.2)

    # Two hands gripping hilt
    for hx, hy in [(532, 382), (558, 367)]:
        pb.setBrush(QColor(244, 214, 196))
        pb.drawEllipse(QPointF(hx, hy), 10.5, 9.0)
        draw_tapered_ink(pi, chain_from_polyline([(hx-10, hy-4), (hx+2, hy-9), (hx+11, hy), (hx+2, hy+9), (hx-9, hy+5)], closed=True), w_min=1.0, w_max=2.2, color=(20, 14, 20, 255))

    # Sunburst Tsuba guard
    pb.setBrush(QColor(24, 28, 40))
    pb.drawEllipse(QPointF(572, 358), 5.5, 14.5)
    # Gleaming curved Nichirin blade sweeping up-right
    blade = QPainterPath()
    blade.moveTo(575, 353)
    blade.quadTo(718, 272, 862, 188)
    blade.lineTo(852, 205)
    blade.quadTo(714, 286, 578, 363)
    blade.closeSubpath()
    bgrad = QLinearGradient(575, 358, 862, 188)
    bgrad.setColorAt(0.0, QColor(14, 18, 28))
    bgrad.setColorAt(0.55, QColor(28, 44, 68))
    bgrad.setColorAt(0.9, QColor(145, 228, 255))
    bgrad.setColorAt(1.0, QColor(245, 254, 255))
    pb.fillPath(blade, bgrad)
    draw_tapered_ink(pr, chain_from_polyline([(578, 362), (716, 284), (860, 190)]), w_min=1.8, w_max=4.2, color=(225, 253, 255, 255))
    draw_tapered_ink(pi, chain_from_polyline([(575, 353), (718, 272), (862, 188)]), w_min=1.2, w_max=2.4, color=(10, 14, 24, 255))

    pb.end(); ps.end(); pr.end(); pi.end()
    return base, shad, rim, ink

def draw_hokusai_curl(p, pg, cx, cy, r_init, start_ang, dir_sign=1, seed=1):
    """Draw a curling Hokusai ukiyo-e wave claw crest with lacy white foam & sumi-e contour."""
    rng = np.random.default_rng(seed)
    # Spiral curl spine
    pts = []
    for k in range(18):
        t = k / 17.0
        ang = start_ang + dir_sign * t * 3.45
        rad = r_init * (1.0 - 0.62 * t)
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    segs = chain_from_polyline(pts, tension=0.35)
    # White foam body + cyan inner tint + crisp sumi-e ink outline
    draw_tapered_ink(p, segs, w_min=4.0, w_max=22.0, color=(238, 251, 255, 248), taper_in=0.12, taper_out=0.38)
    draw_tapered_ink(p, segs, w_min=2.0, w_max=10.0, color=(90, 208, 248, 195), taper_in=0.18, taper_out=0.45)
    draw_tapered_ink(p, segs, w_min=1.4, w_max=4.2, color=(8, 14, 26, 245), taper_in=0.08, taper_out=0.35)
    draw_tapered_ink(pg, segs, w_min=6.0, w_max=18.0, color=(120, 235, 255, 130), taper_in=0.1, taper_out=0.35)

    # Hokusai foam fingers branching outward from the curl
    for idx in [3, 6, 9, 12]:
        px, py = pts[idx]
        ang = start_ang + dir_sign * (idx / 17.0) * 3.45 + dir_sign * 0.45
        flen = rng.uniform(18, 42)
        fx = px + math.cos(ang) * flen
        fy = py + math.sin(ang) * flen
        mx = (px + fx) * 0.5 - math.sin(ang) * 10 * dir_sign
        my = (py + fy) * 0.5 + math.cos(ang) * 10 * dir_sign
        fsegs = chain_from_polyline([(px, py), (mx, my), (fx, fy)])
        draw_tapered_ink(p, fsegs, w_min=1.5, w_max=8.5, color=(244, 253, 255, 250), taper_in=0.06, taper_out=0.48)
        draw_tapered_ink(p, fsegs, w_min=0.8, w_max=2.2, color=(10, 18, 32, 235), taper_in=0.05, taper_out=0.4)

def paint_ukiyoe_water_v2():
    """
    Cycle A2 Ufotable / Hokusai Water Breathing:
    Multi-stream interlocking wave ribbons + interior woodblock flow striations +
    6 curling Hokusai foam crests + Strassmann dry-brush sumi-e calligraphy + spray!
    """
    vfx = new_layer_image(W, H)
    glow = new_layer_image(W, H)
    p = make_painter(vfx)
    pg = make_painter(glow)

    # Stream 1 (Primary colossal dragon wave surging from low-left -> high arc -> crashing right)
    spine1 = [
        (195, 588), (345, 545), (510, 465), (675, 325),
        (845, 215), (1025, 228), (1145, 335), (1160, 485), (1055, 585), (915, 592)
    ]
    # Stream 2 (Secondary counter-swirl ribbon weaving through the main arc)
    spine2 = [
        (290, 565), (465, 495), (635, 375), (815, 275),
        (985, 288), (1085, 395), (1025, 515)
    ]

    for spine, w_base, seed_s in [(spine1, 92.0, 11), (spine2, 46.0, 29)]:
        segs = chain_from_polyline(spine, tension=0.36)
        xs, ys, nx, ny, kappa, u = eval_cubic_chain(segs, samples_per_seg=30)
        n = len(xs)
        env = (w_base * (1.0 - 0.42 * u) + 14.0 * u) * np.sin(np.clip(u, 0.0, 1.0) ** 0.52 * math.pi * 0.94 + 0.06)

        # Layered ukiyo-e Prussian -> Cobalt -> Cerulean -> Cyan bands
        for scale, off, col in [
            (1.00,  0.0, QColor(9, 42, 86, 240)),
            (0.76, -0.10, QColor(20, 96, 168, 242)),
            (0.46, -0.18, QColor(64, 188, 240, 238)),
            (0.18, -0.24, QColor(225, 250, 255, 248)),
        ]:
            w_sub = env * scale
            o_sub = env * off
            lx = xs + nx * (w_sub * 0.5 + o_sub)
            ly = ys + ny * (w_sub * 0.5 + o_sub)
            rx = xs - nx * (w_sub * 0.5 - o_sub)
            ry = ys - ny * (w_sub * 0.5 - o_sub)
            path = QPainterPath()
            path.moveTo(lx[0], ly[0])
            for i in range(1, n):
                path.lineTo(lx[i], ly[i])
            for i in range(n - 1, -1, -1):
                path.lineTo(rx[i], ry[i])
            path.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawPath(path)
            if scale < 0.5:
                pg.setPen(Qt.PenStyle.NoPen)
                pg.setBrush(QColor(88, 224, 255, 135))
                pg.drawPath(path)

        # Interior ukiyo-e woodblock parallel flow striations (signature Demon Slayer texture!)
        for frac in [-0.32, -0.14, 0.06, 0.24]:
            st_pts = [(xs[i] + nx[i] * env[i] * frac, ys[i] + ny[i] * env[i] * frac) for i in range(0, n, 6)]
            st_col = (232, 252, 255, 190) if frac < 0 else (7, 24, 52, 210)
            draw_tapered_ink(p, chain_from_polyline(st_pts), w_min=1.0, w_max=3.2, color=st_col, taper_in=0.1, taper_out=0.15)

        # Heavy Strassmann dry-brush sumi-e calligraphy borders!
        top_pts = [(xs[i] + nx[i] * env[i] * 0.50, ys[i] + ny[i] * env[i] * 0.50) for i in range(0, n, 7)]
        bot_pts = [(xs[i] - nx[i] * env[i] * 0.50, ys[i] - ny[i] * env[i] * 0.50) for i in range(0, n, 7)]
        draw_sumie_bristle_ribbon(p, chain_from_polyline(top_pts), w_start=16.0, w_end=4.5, color=(6, 10, 20, 250), bristles=13, dry_start=0.55, seed=seed_s)
        draw_sumie_bristle_ribbon(p, chain_from_polyline(bot_pts), w_start=14.0, w_end=4.0, color=(6, 10, 20, 245), bristles=11, dry_start=0.50, seed=seed_s + 5)

    # 5 dramatic curling Hokusai foam crests!
    for cx, cy, r0, ang0, ds, sd in [
        (735, 275, 42, -2.2, 1, 101),
        (890, 198, 52, -1.8, 1, 102),
        (1065, 252, 48, -1.0, 1, 103),
        (1152, 395, 44, -0.2, 1, 104),
        (980, 565, 38,  1.2, -1, 105),
    ]:
        draw_hokusai_curl(p, pg, cx, cy, r0, ang0, dir_sign=ds, seed=sd)

    # Dynamic curved katana slash smear lines
    for sm_pts, sm_w in [
        ([(555, 382), (710, 298), (878, 182)], 6.5),
        ([(570, 415), (745, 312), (925, 212)], 4.0),
    ]:
        draw_tapered_ink(p, chain_from_polyline(sm_pts), w_min=1.2, w_max=sm_w, color=(235, 253, 255, 230), taper_in=0.15, taper_out=0.25)
        draw_tapered_ink(pg, chain_from_polyline(sm_pts), w_min=3.0, w_max=sm_w * 2.2, color=(115, 238, 255, 180), taper_in=0.15, taper_out=0.25)

    # Crisp foam droplets & glowing water sparks
    rng = np.random.default_rng(88)
    segs1 = chain_from_polyline(spine1, tension=0.36)
    xs1, ys1, nx1, ny1, _, _ = eval_cubic_chain(segs1, samples_per_seg=24)
    for _ in range(135):
        ti = int(rng.integers(int(len(xs1) * 0.08), len(xs1) - 1))
        spread = rng.normal(0.0, 58.0)
        dx = xs1[ti] + nx1[ti] * spread + rng.uniform(-20, 20)
        dy = ys1[ti] + ny1[ti] * spread + rng.uniform(-20, 20)
        r = rng.uniform(1.5, 5.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(238, 252, 255, int(rng.uniform(180, 252))))
        p.drawEllipse(QPointF(dx, dy), r, r * 0.85)
        if r > 3.2:
            p.setPen(QPen(QColor(12, 24, 42, 200), 1.0))
            p.drawEllipse(QPointF(dx, dy), r, r * 0.85)
            pg.setPen(Qt.PenStyle.NoPen)
            pg.setBrush(QColor(115, 238, 255, 175))
            pg.drawEllipse(QPointF(dx, dy), r * 2.2, r * 2.2)

    p.end(); pg.end()
    return vfx, glow

def run(args=None):
    kdoc = KritaCinemaDoc(W, H, "DemonSlayer_CycleA2")
    kdoc.add_qimage_layer("01_Bijutsu_Moonlit_Sky", paint_sky_and_moon(), blend="normal", opacity=255)
    kdoc.add_qimage_layer("02_BG_Bamboo_Grove", paint_bamboo_and_ground(), blend="normal", opacity=255)

    beams_node = kdoc.add_qimage_layer("03_Satsuei_Volumetric_Moonbeams", paint_volumetric_moonbeams(), blend="screen", opacity=220)
    kdoc.apply_gaussian_blur(beams_node, radius=28.0)

    base, shad, rim, ink = paint_swordsman_v2()
    kdoc.add_qimage_layer("04_Cel_Character_Base", base, blend="normal", opacity=255)
    kdoc.add_qimage_layer("05_Cel_Shadow_Notan", shad, blend="multiply", opacity=220)
    kdoc.add_qimage_layer("06_Cel_Rim_Light", rim, blend="screen", opacity=240)
    kdoc.add_qimage_layer("07_Genga_Ink_Lineart", ink, blend="normal", opacity=255)

    vfx, glow = paint_ukiyoe_water_v2()
    kdoc.add_qimage_layer("08_VFX_Ukiyoe_Water_Breathing", vfx, blend="normal", opacity=255)
    bloom_node = kdoc.add_qimage_layer("09_Satsuei_TLight_Bloom", glow, blend="screen", opacity=225)
    kdoc.apply_gaussian_blur(bloom_node, radius=20.0)

    kdoc.add_film_grain_layer("10_Satsuei_FilmGrain", strength=9.5, seed=108, opacity=68)

    kra_out = "/root/krita_studio/out/track_a_cycle2.kra"
    png_out = "/root/krita_studio/out/track_a_cycle2.png"
    kdoc.save_and_export(kra_out, png_out)
    print("RENDERED_A2_OK", os.path.getsize(kra_out), os.path.getsize(png_out), flush=True)
    sys.stdout.flush()
    os._exit(0)
