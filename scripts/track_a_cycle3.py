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
    draw_tapered_ink, draw_sumie_bristle_ribbon
)

W, H = 1280, 720

def paint_sky_and_moon():
    img = new_layer_image(W, H)
    p = make_painter(img)
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.0, QColor(4, 9, 22))
    grad.setColorAt(0.36, QColor(11, 25, 50))
    grad.setColorAt(0.70, QColor(20, 52, 78))
    grad.setColorAt(1.0, QColor(7, 16, 28))
    p.fillRect(0, 0, W, H, grad)

    # Crisp stars
    rng = np.random.default_rng(17)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(110):
        sx = rng.uniform(0, W)
        sy = rng.uniform(0, H * 0.45)
        sr = rng.uniform(0.5, 1.7)
        p.setBrush(QColor(210, 240, 255, int(rng.uniform(40, 175))))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    # Luminous moon + wide atmospheric halo
    mx, my = 965.0, 152.0
    for r, col in [
        (460, QColor(50, 145, 205, 26)),
        (290, QColor(100, 205, 245, 45)),
        (160, QColor(180, 240, 255, 88)),
        (96,  QColor(238, 253, 255, 155)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    moon_path = QPainterPath()
    moon_path.addEllipse(QPointF(mx, my), 74, 74)
    mgrad = QRadialGradient(mx - 14, my - 14, 86)
    mgrad.setColorAt(0.0, QColor(254, 255, 255))
    mgrad.setColorAt(0.76, QColor(224, 246, 255))
    mgrad.setColorAt(1.0, QColor(168, 218, 242))
    p.fillPath(moon_path, mgrad)
    p.save(); p.setClipPath(moon_path)
    for cx, cy, cr, ca in [
        (mx - 22, my - 12, 24, 26), (mx + 14, my - 22, 18, 22),
        (mx + 20, my + 10, 26, 24), (mx - 8, my + 24, 19, 20),
    ]:
        cg = QRadialGradient(cx, cy, cr)
        cg.setColorAt(0.0, QColor(125, 168, 204, ca))
        cg.setColorAt(1.0, QColor(125, 168, 204, 0))
        p.setBrush(cg)
        p.drawEllipse(QPointF(cx, cy), cr, cr)
    p.restore()

    # Soft painterly moonlit clouds (broad layered wisps)
    for cx, cy, span, hc, a in [
        (230, 150, 280, 24, 26), (590, 192, 340, 28, 32),
        (885, 232, 360, 26, 42), (1145, 130, 220, 22, 26),
        (430, 295, 390, 32, 22), (795, 322, 310, 28, 30)
    ]:
        for k in range(22):
            t = k / 21.0
            ox = (t - 0.5) * span + rng.uniform(-24, 24)
            oy = math.sin(t * math.pi) * (-hc * 0.5) + rng.uniform(-8, 8)
            rw = rng.uniform(42, 96)
            rh = rng.uniform(9, 20)
            cg = QLinearGradient(cx + ox, cy + oy - rh, cx + ox, cy + oy + rh)
            cg.setColorAt(0.0, QColor(165, 226, 250, a))
            cg.setColorAt(0.45, QColor(48, 92, 128, int(a * 0.78)))
            cg.setColorAt(1.0, QColor(14, 28, 48, 0))
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx + ox, cy + oy), rw, rh)
    p.end()
    return img

def draw_bamboo_leaf_blade(p, x, y, ang, length, width, fill_col, hi_col=None):
    """Organic curved lanceolate bamboo leaf blade (zero straight-stick artifacts!)."""
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    p1x, p1y = x + dx * length * 0.35 + nx * width, y + dy * length * 0.35 + ny * width
    p2x, p2y = x + dx * length * 0.35 - nx * width * 0.75, y + dy * length * 0.35 - ny * width * 0.75
    tipx, tipy = x + dx * length + nx * width * 0.25, y + dy * length + ny * width * 0.25
    leaf = QPainterPath()
    leaf.moveTo(x, y)
    leaf.quadTo(p1x, p1y, tipx, tipy)
    leaf.quadTo(p2x, p2y, x, y)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(fill_col)
    p.drawPath(leaf)
    if hi_col:
        # Subtle moonlit sheen along upper edge of leaf blade
        hi = QPainterPath()
        hi.moveTo(x + dx * length * 0.12, y + dy * length * 0.12)
        hi.quadTo(p1x * 0.96 + x * 0.04, p1y * 0.96 + y * 0.04, x + dx * length * 0.78, y + dy * length * 0.78)
        hi.quadTo(x + dx * length * 0.35 + nx * width * 0.45, y + dy * length * 0.35 + ny * width * 0.45, x + dx * length * 0.12, y + dy * length * 0.12)
        p.setBrush(hi_col)
        p.drawPath(hi)

def draw_bamboo_canopy_cluster(p, x, y, scale, fill_col, hi_col, side=1, seed=1):
    rng = np.random.default_rng(seed)
    n_leaves = int(rng.integers(5, 8))
    base_ang = 0.25 if side > 0 else math.pi - 0.25
    for i in range(n_leaves):
        ang = base_ang + side * (i * 0.21 - 0.35) + rng.uniform(-0.12, 0.12)
        llen = scale * rng.uniform(34, 62)
        lw = scale * rng.uniform(4.2, 7.2)
        draw_bamboo_leaf_blade(p, x, y, ang, llen, lw, fill_col, hi_col if i < 2 else None)

def draw_bamboo_stalk(p, x_bot, x_top, w, color, rim_color=None, seed=1):
    rng = np.random.default_rng(seed)
    n_seg = 7
    pts = []
    for i in range(n_seg + 1):
        t = i / n_seg
        x = x_bot + (x_top - x_bot) * t + math.sin(t * 2.1 + seed) * 9.0
        y = H + 20 - (H + 65) * t
        pts.append((x, y))
    for i in range(n_seg):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        sw = w * (1.0 - 0.14 * (i / n_seg))
        path = QPainterPath()
        path.moveTo(x0 - sw * 0.5, y0)
        path.lineTo(x1 - sw * 0.48, y1)
        path.lineTo(x1 + sw * 0.48, y1)
        path.lineTo(x0 + sw * 0.5, y0)
        path.closeSubpath()
        grad = QLinearGradient(x0 - sw * 0.5, y0, x0 + sw * 0.5, y0)
        grad.setColorAt(0.0, color.darker(170))
        grad.setColorAt(0.58, color)
        grad.setColorAt(0.90, rim_color if rim_color else color.lighter(120))
        grad.setColorAt(1.0, rim_color.lighter(115) if rim_color else color.lighter(135))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawPath(path)
        p.setPen(QPen(color.darker(200), max(1.6, sw * 0.13)))
        p.drawLine(QPointF(x1 - sw * 0.56, y1), QPointF(x1 + sw * 0.56, y1))
        if rim_color:
            p.setPen(QPen(rim_color, max(1.0, sw * 0.06)))
            p.drawLine(QPointF(x1 - sw * 0.42, y1 - 2.2), QPointF(x1 + sw * 0.52, y1 - 2.2))
        if i >= 3 and rng.random() < 0.72:
            side = 1 if rng.random() < 0.5 else -1
            hi_c = QColor(125, 222, 248, 90) if rim_color else None
            draw_bamboo_canopy_cluster(p, x1 + side * sw * 0.4, y1, w / 22.0, color.darker(125), hi_c, side=side, seed=seed * 37 + i)

def paint_bamboo_and_ground():
    img = new_layer_image(W, H)
    p = make_painter(img)
    for ridge, col1, col2 in [
        ([(0, 468), (210, 402), (440, 446), (695, 380), (945, 434), (1180, 376), (W, 418)],
         QColor(17, 41, 65, 200), QColor(9, 20, 36, 255)),
        ([(0, 522), (260, 476), (520, 506), (810, 460), (1090, 496), (W, 472)],
         QColor(12, 30, 48, 235), QColor(6, 15, 26, 255)),
    ]:
        mp = QPainterPath()
        mp.moveTo(0, H)
        for rx, ry in ridge:
            mp.lineTo(rx, ry)
        mp.lineTo(W, H); mp.closeSubpath()
        mg = QLinearGradient(0, 380, 0, H)
        mg.setColorAt(0.0, col1); mg.setColorAt(1.0, col2)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(mg); p.drawPath(mp)

    for idx, (xb, xt, bw) in enumerate([
        (65, 92, 13), (145, 128, 11), (225, 248, 15), (320, 302, 10),
        (745, 765, 13), (840, 822, 12), (935, 955, 14), (1045, 1030, 12), (1145, 1168, 15)
    ]):
        draw_bamboo_stalk(p, xb, xt, bw, QColor(17, 46, 64, 175), QColor(82, 162, 196, 135), seed=idx + 10)

    for idx, (xb, xt, bw) in enumerate([
        (24, 6, 36), (112, 140, 24), (1105, 1078, 26), (1216, 1248, 38)
    ]):
        draw_bamboo_stalk(p, xb, xt, bw, QColor(10, 30, 44, 250), QColor(125, 224, 250, 225), seed=idx + 70)

    # Rich overhanging corner bamboo canopies (lush organic blades!)
    for cx, cy, sc, side, sd in [
        (45, 38, 1.8, 1, 301), (155, 22, 1.5, 1, 302), (275, 14, 1.2, 1, 303),
        (1235, 36, 1.9, -1, 304), (1115, 20, 1.5, -1, 305), (30, 145, 1.4, 1, 306),
        (1250, 155, 1.5, -1, 307)
    ]:
        draw_bamboo_canopy_cluster(p, cx, cy, sc, QColor(8, 24, 38, 242), QColor(115, 215, 245, 95), side=side, seed=sd)

    # Textured forest floor + kicking dust/grass
    gpath = QPainterPath()
    gpath.moveTo(0, 610); gpath.cubicTo(320, 586, 780, 614, W, 578); gpath.lineTo(W, H); gpath.lineTo(0, H); gpath.closeSubpath()
    gg = QLinearGradient(0, 575, 0, H)
    gg.setColorAt(0.0, QColor(14, 33, 50)); gg.setColorAt(0.5, QColor(8, 18, 30)); gg.setColorAt(1.0, QColor(4, 8, 15))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(gg); p.drawPath(gpath)

    rng = np.random.default_rng(333)
    for _ in range(160):
        gx = rng.uniform(0, W)
        gy = 598 + math.sin(gx * 0.008) * 12 + rng.uniform(0, 55)
        gh = rng.uniform(14, 34)
        lean = rng.uniform(-16, 20)
        gsegs = chain_from_polyline([(gx, gy), (gx + lean * 0.4, gy - gh * 0.55), (gx + lean, gy - gh)])
        draw_tapered_ink(p, gsegs, w_min=0.8, w_max=2.5, color=(9, 22, 34, 230), taper_in=0.05, taper_out=0.65)
    p.end()
    return img

def paint_volumetric_moonbeams():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    for sx, sw, a in [(940, 210, 60), (740, 150, 42), (510, 120, 28), (1120, 140, 36)]:
        beam = QPainterPath()
        beam.moveTo(sx, -20); beam.lineTo(sx + sw, -20); beam.lineTo(sx - 390 + sw * 1.5, H + 20); beam.lineTo(sx - 390, H + 20); beam.closeSubpath()
        bg = QLinearGradient(sx, 0, sx - 330, H)
        bg.setColorAt(0.0, QColor(168, 240, 255, a))
        bg.setColorAt(0.55, QColor(95, 198, 238, int(a * 0.45)))
        bg.setColorAt(1.0, QColor(36, 105, 145, 0))
        p.setBrush(bg); p.drawPath(beam)
    rng = np.random.default_rng(55)
    for _ in range(18):
        x = rng.uniform(-60, W + 60); y = rng.uniform(552, 695)
        rx = rng.uniform(180, 360); ry = rng.uniform(26, 58)
        mg = QRadialGradient(x, y, rx)
        mg.setColorAt(0.0, QColor(142, 222, 248, 52)); mg.setColorAt(1.0, QColor(30, 90, 130, 0))
        p.setBrush(mg); p.drawEllipse(QPointF(x, y), rx, ry)
    p.end()
    return img

def draw_ichimatsu_pattern(p, clip_path, origin_x, origin_y, angle_deg, sq=23):
    p.save(); p.setClipPath(clip_path)
    p.fillPath(clip_path, QColor(20, 132, 98))
    p.translate(origin_x, origin_y); p.rotate(angle_deg)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(14, 19, 25))
    for r in range(-12, 16):
        for c in range(-14, 18):
            if (r + c) % 2 == 0:
                wx = c * sq + math.sin(r * 0.55) * 5.5
                wy = r * sq + math.sin(c * 0.45) * 7.5
                p.drawRect(QRectF(wx, wy, sq + 0.5, sq + 0.5))
    p.restore()

def draw_ukiyoe_wave_ribbon(p, pg, spine, w_base, seed_s=11):
    """Draw a rich ukiyo-e Hokusai wave ribbon with woodblock striations, sumi-e bristles & tangential foam plumes."""
    segs = chain_from_polyline(spine, tension=0.38)
    xs, ys, nx, ny, kappa, u = eval_cubic_chain(segs, samples_per_seg=32)
    n = len(xs)
    env = (w_base * (1.0 - 0.42 * u) + 12.0 * u) * np.sin(np.clip(u, 0.0, 1.0) ** 0.52 * math.pi * 0.94 + 0.06)

    # Layered ukiyo-e Prussian -> Cobalt -> Cerulean -> Luminous Cyan -> White Core
    for scale, off, col in [
        (1.00,  0.00, QColor(8, 38, 82, 242)),
        (0.76, -0.09, QColor(18, 92, 166, 244)),
        (0.46, -0.17, QColor(58, 186, 242, 240)),
        (0.18, -0.24, QColor(232, 252, 255, 250)),
    ]:
        w_sub = env * scale
        o_sub = env * off
        lx = xs + nx * (w_sub * 0.5 + o_sub); ly = ys + ny * (w_sub * 0.5 + o_sub)
        rx = xs - nx * (w_sub * 0.5 - o_sub); ry = ys - ny * (w_sub * 0.5 - o_sub)
        path = QPainterPath(); path.moveTo(lx[0], ly[0])
        for i in range(1, n): path.lineTo(lx[i], ly[i])
        for i in range(n - 1, -1, -1): path.lineTo(rx[i], ry[i])
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawPath(path)
        if scale < 0.5:
            pg.setPen(Qt.PenStyle.NoPen); pg.setBrush(QColor(88, 224, 255, 130)); pg.drawPath(path)

    # Interior woodblock parallel striations
    for frac in [-0.34, -0.14, 0.08, 0.28]:
        st_pts = [(xs[i] + nx[i] * env[i] * frac, ys[i] + ny[i] * env[i] * frac) for i in range(0, n, 6)]
        st_col = (234, 252, 255, 185) if frac < 0 else (6, 22, 48, 215)
        draw_tapered_ink(p, chain_from_polyline(st_pts), w_min=1.0, w_max=3.0, color=st_col, taper_in=0.1, taper_out=0.15)

    # Heavy Strassmann dry-brush sumi-e calligraphy borders
    top_pts = [(xs[i] + nx[i] * env[i] * 0.50, ys[i] + ny[i] * env[i] * 0.50) for i in range(0, n, 7)]
    bot_pts = [(xs[i] - nx[i] * env[i] * 0.50, ys[i] - ny[i] * env[i] * 0.50) for i in range(0, n, 7)]
    draw_sumie_bristle_ribbon(p, chain_from_polyline(top_pts), w_start=15.0, w_end=4.5, color=(6, 10, 20, 250), bristles=13, dry_start=0.55, seed=seed_s)
    draw_sumie_bristle_ribbon(p, chain_from_polyline(bot_pts), w_start=13.0, w_end=4.0, color=(6, 10, 20, 245), bristles=11, dry_start=0.50, seed=seed_s + 5)

    # Tangential Hokusai foam plumes peeling smoothly ALONG the wave direction (no pasted C-centipedes!)
    rng = np.random.default_rng(seed_s + 100)
    for frac_u in [0.22, 0.36, 0.50, 0.64, 0.78, 0.88]:
        idx = min(n - 3, max(2, int(n * frac_u)))
        tx = xs[idx + 1] - xs[idx - 1]; ty = ys[idx + 1] - ys[idx - 1]
        tmag = math.hypot(tx, ty) or 1.0
        tx /= tmag; ty /= tmag
        # Anchor on outer crest edge
        side = -1.0 if frac_u < 0.82 else 1.0
        ax = xs[idx] + nx[idx] * env[idx] * 0.44 * side
        ay = ys[idx] + ny[idx] * env[idx] * 0.44 * side
        # 3 graceful fanning foam tendrils curving along tangent + curling outward
        for k in range(3):
            plen = rng.uniform(34, 68) * (1.0 - 0.18 * k)
            lift = (18 + k * 14) * side
            p1 = (ax, ay)
            p2 = (ax + tx * plen * 0.48 + nx[idx] * lift * 0.65, ay + ty * plen * 0.48 + ny[idx] * lift * 0.65)
            p3 = (ax + tx * plen * 0.92 + nx[idx] * lift * 1.15, ay + ty * plen * 0.92 + ny[idx] * lift * 1.15)
            p4 = (ax + tx * plen * 0.76 + nx[idx] * lift * 1.55, ay + ty * plen * 0.76 + ny[idx] * lift * 1.55)
            fsegs = chain_from_polyline([p1, p2, p3, p4], tension=0.38)
            draw_tapered_ink(p, fsegs, w_min=2.0, w_max=13.5 - k * 2.5, color=(240, 253, 255, 248), taper_in=0.05, taper_out=0.45)
            draw_tapered_ink(p, fsegs, w_min=0.9, w_max=2.6, color=(8, 16, 30, 230), taper_in=0.05, taper_out=0.38)
            draw_tapered_ink(pg, fsegs, w_min=3.0, w_max=12.0, color=(120, 238, 255, 120), taper_in=0.05, taper_out=0.45)

    # Crisp foam droplets + sparkling water spray
    for _ in range(95):
        ti = int(rng.integers(int(n * 0.05), n - 1))
        spread = rng.normal(0.0, env[ti] * 0.78)
        dx = xs[ti] + nx[ti] * spread + rng.uniform(-18, 18)
        dy = ys[ti] + ny[ti] * spread + rng.uniform(-18, 18)
        r = rng.uniform(1.5, 5.2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(240, 253, 255, int(rng.uniform(180, 252))))
        p.drawEllipse(QPointF(dx, dy), r, r * 0.85)
        if r > 3.2:
            p.setPen(QPen(QColor(10, 22, 42, 195), 1.0))
            p.drawEllipse(QPointF(dx, dy), r, r * 0.85)
            pg.setPen(Qt.PenStyle.NoPen)
            pg.setBrush(QColor(115, 238, 255, 175))
            pg.drawEllipse(QPointF(dx, dy), r * 2.1, r * 2.1)

def paint_water_behind():
    """Back-layer trailing water tail sweeping BEHIND the swordsman so hands & katana stay 100% clear!"""
    vfx = new_layer_image(W, H)
    glow = new_layer_image(W, H)
    p = make_painter(vfx); pg = make_painter(glow)
    spine_back = [(145, 585), (275, 558), (415, 505), (555, 430)]
    draw_ukiyoe_wave_ribbon(p, pg, spine_back, w_base=58.0, seed_s=41)
    p.end(); pg.end()
    return vfx, glow

def paint_water_front():
    """Hero front-layer Water Breathing dragon arc erupting cleanly FROM the Nichirin katana blade!"""
    vfx = new_layer_image(W, H)
    glow = new_layer_image(W, H)
    p = make_painter(vfx); pg = make_painter(glow)

    spine1 = [
        (590, 355), (710, 272), (855, 198), (1035, 215),
        (1158, 325), (1168, 478), (1055, 588), (890, 595), (755, 545)
    ]
    spine2 = [
        (640, 345), (795, 265), (968, 272), (1092, 378), (1048, 515), (920, 548)
    ]
    draw_ukiyoe_wave_ribbon(p, pg, spine1, w_base=94.0, seed_s=11)
    draw_ukiyoe_wave_ribbon(p, pg, spine2, w_base=46.0, seed_s=29)

    # Razor-bright katana slash smear arcs tracing the blade swing
    for sm_pts, sm_w in [
        ([(578, 362), (725, 278), (885, 178)], 7.0),
        ([(605, 385), (765, 295), (945, 205)], 4.2),
    ]:
        draw_tapered_ink(p, chain_from_polyline(sm_pts), w_min=1.2, w_max=sm_w, color=(240, 254, 255, 235), taper_in=0.12, taper_out=0.25)
        draw_tapered_ink(pg, chain_from_polyline(sm_pts), w_min=3.0, w_max=sm_w * 2.4, color=(120, 240, 255, 190), taper_in=0.12, taper_out=0.25)
    p.end(); pg.end()
    return vfx, glow

def paint_swordsman_v3():
    """
    Cycle A3 Heroic Swordsman: deeper 40-deg forward combat dash, S-curve billowing haori,
    100% unobstructed double-handed katana grip, cyan water-reflection bounce light on face & clothes!
    """
    base = new_layer_image(W, H)
    shad = new_layer_image(W, H)
    rim  = new_layer_image(W, H)
    ink  = new_layer_image(W, H)
    pb, ps, pr, pi = make_painter(base), make_painter(shad), make_painter(rim), make_painter(ink)
    sdir = (-0.75, 0.66)

    # --- 1. S-CURVE BILLOWING CHECKERED HAORI TAIL ---
    haori_back = [
        (392, 360), (332, 362), (252, 388), (168, 378), (105, 405),
        (132, 438), (195, 434), (162, 476), (235, 495), (322, 474),
        (398, 466), (428, 418), (418, 368)
    ]
    hb_segs = chain_from_polyline(haori_back, tension=0.34, closed=True)
    hb_path = path_from_segments(hb_segs, closed=True)
    draw_ichimatsu_pattern(pb, hb_path, 275, 422, -11.0, sq=23)

    ps.save(); ps.setClipPath(hb_path)
    hg = QLinearGradient(418, 358, 120, 496)
    hg.setColorAt(0.0, QColor(12, 24, 52, 36))
    hg.setColorAt(0.45, QColor(10, 20, 48, 125))
    hg.setColorAt(1.0, QColor(6, 12, 32, 195))
    ps.fillPath(hb_path, hg)
    for fold_poly in [
        [(378, 382), (282, 416), (175, 440), (202, 456), (305, 432), (388, 398)],
        [(395, 418), (318, 454), (222, 482), (252, 492), (344, 468), (404, 436)]
    ]:
        ps.fillPath(path_from_segments(chain_from_polyline(fold_poly, closed=True), closed=True), QColor(6, 14, 38, 140))
    ps.restore()
    draw_tapered_ink(pr, chain_from_polyline([(108, 403), (168, 378), (252, 388), (332, 362), (392, 360)]), w_min=1.6, w_max=4.8, color=(140, 244, 255, 240))
    draw_tapered_ink(pi, hb_segs, w_min=1.4, w_max=3.8, color=(8, 11, 20, 255), shadow_dir=sdir)
    for fpts in [
        [(380, 380), (286, 414), (176, 438)],
        [(394, 416), (314, 452), (218, 480)],
        [(322, 388), (238, 408), (154, 418)],
    ]:
        draw_tapered_ink(pi, chain_from_polyline(fpts), w_min=0.8, w_max=2.4, color=(10, 14, 24, 230))

    # --- 2. DYNAMIC DEEP-LUNGE LEGS (BACK HEEL LIFTED MID-DASH!) ---
    bleg = [
        (372, 468), (330, 502), (282, 538), (242, 568), (204, 608),
        (192, 622), (218, 626), (242, 608), (276, 578), (324, 550),
        (378, 518), (412, 478)
    ]
    bl_segs = chain_from_polyline(bleg, tension=0.22, closed=True)
    pb.fillPath(path_from_segments(bl_segs, closed=True), QColor(18, 22, 34))
    ps.fillPath(path_from_segments(bl_segs, closed=True), QColor(8, 12, 28, 118))
    bwrap = QPainterPath()
    bwrap.moveTo(246, 565); bwrap.lineTo(274, 578); bwrap.lineTo(242, 610); bwrap.lineTo(214, 600); bwrap.closeSubpath()
    pb.fillPath(bwrap, QColor(218, 226, 238))
    draw_tapered_ink(pi, bl_segs, w_min=1.5, w_max=3.6, color=(7, 9, 16, 255), shadow_dir=sdir)

    fleg = [
        (410, 460), (476, 480), (528, 514), (534, 534), (516, 562),
        (502, 618), (528, 625), (472, 628), (474, 566), (478, 536),
        (424, 516), (382, 490)
    ]
    fl_segs = chain_from_polyline(fleg, tension=0.22, closed=True)
    pb.fillPath(path_from_segments(fl_segs, closed=True), QColor(24, 30, 44))
    fsh = QPainterPath()
    fsh.moveTo(386, 488); fsh.lineTo(476, 518); fsh.lineTo(474, 558); fsh.lineTo(424, 516); fsh.closeSubpath()
    ps.fillPath(fsh, QColor(8, 12, 28, 130))
    fwrap = QPainterPath()
    fwrap.moveTo(476, 558); fwrap.lineTo(516, 558); fwrap.lineTo(504, 614); fwrap.lineTo(473, 614); fwrap.closeSubpath()
    pb.fillPath(fwrap, QColor(234, 240, 248))
    for y_str in [570, 586, 602]:
        draw_tapered_ink(pi, chain_from_polyline([(475, y_str), (513, y_str + 5)]), w_min=1.0, w_max=1.8, color=(20, 26, 38, 220))
    draw_tapered_ink(pi, chain_from_polyline([(474, 624), (522, 624)]), w_min=2.4, w_max=3.2, color=(155, 36, 44, 255))
    draw_tapered_ink(pr, chain_from_polyline([(416, 462), (478, 482), (528, 514), (516, 558), (504, 612)]), w_min=1.5, w_max=4.2, color=(140, 244, 255, 235))
    draw_tapered_ink(pi, fl_segs, w_min=1.5, w_max=3.8, color=(7, 9, 16, 255), shadow_dir=sdir)
    for ppts in [[(412, 472), (464, 495), (498, 524)], [(400, 482), (448, 506), (482, 534)]]:
        draw_tapered_ink(pi, chain_from_polyline(ppts), w_min=0.8, w_max=2.0, color=(8, 12, 22, 210))

    # --- 3. FORWARD-LEANING TORSO (40-DEGREE COMBAT DASH ANGLE!) ---
    torso = [
        (430, 342), (482, 344), (504, 378), (470, 452),
        (450, 472), (382, 472), (380, 424), (398, 366)
    ]
    t_segs = chain_from_polyline(torso, tension=0.22, closed=True)
    pb.fillPath(path_from_segments(t_segs, closed=True), QColor(22, 26, 38))
    collar = QPainterPath()
    collar.moveTo(444, 334); collar.lineTo(480, 338); collar.lineTo(480, 354); collar.lineTo(438, 350); collar.closeSubpath()
    pb.fillPath(collar, QColor(26, 32, 46))
    pb.setPen(Qt.PenStyle.NoPen); pb.setBrush(QColor(228, 198, 118))
    for bx, by in [(474, 368), (466, 394), (458, 418)]:
        pb.drawEllipse(QPointF(bx, by), 2.8, 2.8)
    belt = QPainterPath()
    belt.moveTo(380, 450); belt.lineTo(462, 448); belt.lineTo(454, 468); belt.lineTo(381, 470); belt.closeSubpath()
    pb.fillPath(belt, QColor(238, 244, 250))
    pb.setBrush(QColor(180, 192, 206)); pb.drawRect(QRectF(432, 450, 14, 17))
    draw_tapered_ink(pi, t_segs, w_min=1.4, w_max=3.4, color=(8, 10, 18, 255), shadow_dir=sdir)

    lapel = [(402, 348), (448, 346), (454, 378), (430, 442), (390, 454), (378, 404)]
    lp_segs = chain_from_polyline(lapel, tension=0.25, closed=True)
    draw_ichimatsu_pattern(pb, path_from_segments(lp_segs, closed=True), 414, 395, 12.0, sq=22)
    draw_tapered_ink(pr, chain_from_polyline([(406, 348), (448, 346)]), w_min=1.5, w_max=3.8, color=(150, 246, 255, 225))
    draw_tapered_ink(pi, lp_segs, w_min=1.2, w_max=3.0, color=(8, 10, 18, 255), shadow_dir=sdir)

    # --- 4. HEAD & SHARP 3/4 PROFILE FACE (LEANING FORWARD INTO SLASH) ---
    neck = QPainterPath()
    neck.moveTo(450, 314); neck.lineTo(474, 318); neck.lineTo(474, 344); neck.lineTo(444, 340); neck.closeSubpath()
    pb.fillPath(neck, QColor(242, 210, 190))
    nsh = QPainterPath()
    nsh.moveTo(450, 314); nsh.lineTo(474, 318); nsh.lineTo(462, 334); nsh.lineTo(446, 330); nsh.closeSubpath()
    ps.fillPath(nsh, QColor(120, 68, 78, 130))

    face_pts = [
        (462, 264), (494, 267), (502, 281), (504, 289),
        (510, 297), (504, 301), (505, 307), (501, 313),
        (494, 322), (474, 320), (456, 304), (453, 282)
    ]
    face_segs = chain_from_polyline(face_pts, tension=0.18, closed=True)
    pb.fillPath(path_from_segments(face_segs, closed=True), QColor(250, 224, 206))
    fsh = QPainterPath()
    fsh.moveTo(453, 282); fsh.lineTo(474, 278); fsh.lineTo(470, 302); fsh.lineTo(492, 320); fsh.lineTo(474, 320); fsh.lineTo(456, 304); fsh.closeSubpath()
    ps.fillPath(fsh, QColor(125, 76, 94, 96))
    scar = QPainterPath()
    scar.moveTo(484, 267); scar.lineTo(494, 270); scar.lineTo(491, 275); scar.lineTo(497, 278); scar.lineTo(489, 281); scar.lineTo(483, 275); scar.closeSubpath()
    pb.fillPath(scar, QColor(156, 48, 56, 195))
    draw_tapered_ink(pr, chain_from_polyline([(494, 267), (503, 283), (509, 297), (504, 309)]), w_min=1.2, w_max=3.0, color=(185, 248, 255, 240))
    draw_tapered_ink(pi, face_segs, w_min=0.9, w_max=2.1, color=(38, 20, 28, 255), shadow_dir=sdir)

    # Sharp intense eye
    sclera = QPainterPath()
    sclera.moveTo(481, 290); sclera.quadTo(492, 285, 501, 290); sclera.quadTo(493, 297, 482, 295); sclera.closeSubpath()
    pb.fillPath(sclera, QColor(252, 253, 255))
    iris_g = QRadialGradient(493, 292, 5.2)
    iris_g.setColorAt(0.0, QColor(240, 96, 98)); iris_g.setColorAt(0.55, QColor(148, 26, 38)); iris_g.setColorAt(1.0, QColor(52, 10, 20))
    pb.setPen(Qt.PenStyle.NoPen); pb.setBrush(iris_g); pb.drawEllipse(QPointF(493.5, 291.5), 4.6, 4.9)
    pb.setBrush(QColor(20, 6, 12)); pb.drawEllipse(QPointF(493.8, 291.8), 2.0, 2.3)
    pb.setBrush(QColor(255, 255, 255))
    pb.drawEllipse(QPointF(495.8, 289.6), 1.6, 1.3); pb.drawEllipse(QPointF(491.5, 293.6), 0.9, 0.9)
    draw_tapered_ink(pi, chain_from_polyline([(479, 290), (491, 285.5), (502.5, 290.5)]), w_min=1.5, w_max=3.1, color=(14, 8, 16, 255))
    draw_tapered_ink(pi, chain_from_polyline([(478, 282), (491, 280.5), (503, 285)]), w_min=1.1, w_max=2.4, color=(28, 12, 18, 255))
    draw_tapered_ink(pi, chain_from_polyline([(496, 310), (503, 309)]), w_min=0.9, w_max=1.6, color=(48, 20, 28, 245))

    # Layered swept-back jagged anime hair
    hair_core = [
        (500, 270), (496, 256), (480, 246), (454, 246), (432, 258),
        (426, 280), (440, 302), (460, 302), (464, 282), (476, 272), (492, 272)
    ]
    hgrad = QLinearGradient(502, 244, 400, 308)
    hgrad.setColorAt(0.0, QColor(118, 28, 42)); hgrad.setColorAt(0.5, QColor(44, 16, 26)); hgrad.setColorAt(1.0, QColor(16, 9, 16))
    pb.fillPath(path_from_segments(chain_from_polyline(hair_core, tension=0.25, closed=True), closed=True), hgrad)
    locks = [
        [(494, 258), (478, 240), (456, 234), (474, 250)],
        [(482, 250), (453, 236), (420, 234), (456, 250)],
        [(466, 248), (430, 238), (394, 244), (438, 256)],
        [(452, 254), (413, 250), (376, 260), (428, 266)],
        [(442, 264), (404, 266), (372, 278), (426, 278)],
        [(440, 276), (408, 282), (384, 296), (432, 290)],
        [(444, 288), (418, 296), (400, 312), (442, 302)],
        [(450, 298), (432, 310), (420, 324), (454, 308)],
        [(494, 264), (502, 272), (510, 278), (488, 270)],
        [(480, 262), (486, 276), (484, 288), (470, 272)],
        [(468, 266), (470, 284), (464, 302), (456, 282)],
    ]
    for lk in locks:
        lsegs = chain_from_polyline(lk, tension=0.22, closed=True)
        pb.fillPath(path_from_segments(lsegs, closed=True), hgrad)
        draw_tapered_ink(pi, lsegs, w_min=1.0, w_max=2.6, color=(10, 7, 14, 255), shadow_dir=sdir)
    for rpts in [
        [(496, 260), (478, 241), (456, 234)],
        [(476, 248), (450, 237), (420, 234)],
        [(456, 248), (426, 240), (394, 244)],
    ]:
        draw_tapered_ink(pr, chain_from_polyline(rpts), w_min=1.2, w_max=3.4, color=(165, 248, 255, 240))

    # Hanafuda earring
    ep = QPainterPath()
    ep.moveTo(456, 302); ep.lineTo(434, 324); ep.lineTo(444, 331); ep.lineTo(463, 307); ep.closeSubpath()
    pb.fillPath(ep, QColor(248, 245, 238))
    pb.setBrush(QColor(208, 42, 48)); pb.drawEllipse(QPointF(449, 315), 3.6, 3.6)
    draw_tapered_ink(pi, chain_from_polyline([(456, 302), (434, 324), (444, 331), (463, 307)], closed=True), w_min=0.8, w_max=1.5, color=(16, 14, 20, 255))

    # --- 5. UNOBSTRUCTED ARMS + DOUBLE-HANDED NICHIRIN KATANA ---
    barm = [(476, 356), (518, 376), (550, 380), (550, 398), (512, 398), (470, 384)]
    ba_segs = chain_from_polyline(barm, tension=0.22, closed=True)
    pb.fillPath(path_from_segments(ba_segs, closed=True), QColor(18, 24, 36))
    draw_tapered_ink(pi, ba_segs, w_min=1.2, w_max=2.8, color=(8, 10, 18, 255))

    farm = [(422, 356), (472, 358), (522, 366), (568, 360), (572, 380), (526, 394), (468, 408), (416, 392)]
    fa_segs = chain_from_polyline(farm, tension=0.26, closed=True)
    fa_path = path_from_segments(fa_segs, closed=True)
    draw_ichimatsu_pattern(pb, fa_path, 484, 380, -4.0, sq=20)
    ps.save(); ps.setClipPath(fa_path); ps.fillPath(fa_path, QColor(10, 22, 46, 85)); ps.restore()
    draw_tapered_ink(pr, chain_from_polyline([(426, 356), (476, 358), (524, 366), (568, 360)]), w_min=1.4, w_max=3.8, color=(150, 246, 255, 235))
    draw_tapered_ink(pi, fa_segs, w_min=1.4, w_max=3.4, color=(8, 10, 18, 255), shadow_dir=sdir)

    # Katana hilt + crimson diamond wraps + two hands + sunburst tsuba + gleaming Nichirin blade
    draw_tapered_ink(pi, chain_from_polyline([(522, 398), (586, 360)]), w_min=8.8, w_max=9.6, color=(16, 16, 24, 255), taper_in=0.02, taper_out=0.02)
    for t in [0.18, 0.36, 0.54, 0.72]:
        pb.setBrush(QColor(168, 36, 44)); pb.drawEllipse(QPointF(522 + 64 * t, 398 - 38 * t), 2.8, 2.2)
    for hx, hy in [(548, 382), (574, 367)]:
        pb.setBrush(QColor(244, 214, 196)); pb.drawEllipse(QPointF(hx, hy), 10.5, 9.0)
        draw_tapered_ink(pi, chain_from_polyline([(hx-10, hy-4), (hx+2, hy-9), (hx+11, hy), (hx+2, hy+9), (hx-9, hy+5)], closed=True), w_min=1.0, w_max=2.2, color=(20, 14, 20, 255))
    pb.setBrush(QColor(24, 28, 40)); pb.drawEllipse(QPointF(588, 358), 5.5, 14.5)

    blade = QPainterPath()
    blade.moveTo(591, 353); blade.quadTo(732, 270, 876, 184); blade.lineTo(866, 202); blade.quadTo(728, 285, 594, 363); blade.closeSubpath()
    bgrad = QLinearGradient(591, 358, 876, 184)
    bgrad.setColorAt(0.0, QColor(14, 18, 28)); bgrad.setColorAt(0.52, QColor(28, 44, 68))
    bgrad.setColorAt(0.88, QColor(150, 232, 255)); bgrad.setColorAt(1.0, QColor(248, 254, 255))
    pb.fillPath(blade, bgrad)
    draw_tapered_ink(pr, chain_from_polyline([(594, 362), (730, 282), (874, 186)]), w_min=2.0, w_max=4.4, color=(230, 254, 255, 255))
    draw_tapered_ink(pi, chain_from_polyline([(591, 353), (732, 270), (876, 184)]), w_min=1.2, w_max=2.4, color=(10, 14, 24, 255))

    pb.end(); ps.end(); pr.end(); pi.end()
    return base, shad, rim, ink

def run(args=None):
    kdoc = KritaCinemaDoc(W, H, "DemonSlayer_CycleA3_Master")
    kdoc.add_qimage_layer("01_Bijutsu_Moonlit_Sky", paint_sky_and_moon(), blend="normal", opacity=255)
    kdoc.add_qimage_layer("02_BG_Bamboo_Grove", paint_bamboo_and_ground(), blend="normal", opacity=255)
    beams_node = kdoc.add_qimage_layer("03_Satsuei_Volumetric_Moonbeams", paint_volumetric_moonbeams(), blend="screen", opacity=225)
    kdoc.apply_gaussian_blur(beams_node, radius=28.0)

    vfx_b, glow_b = paint_water_behind()
    kdoc.add_qimage_layer("03b_VFX_Water_Behind", vfx_b, blend="normal", opacity=255)

    base, shad, rim, ink = paint_swordsman_v3()
    kdoc.add_qimage_layer("04_Cel_Character_Base", base, blend="normal", opacity=255)
    kdoc.add_qimage_layer("05_Cel_Shadow_Notan", shad, blend="multiply", opacity=220)
    kdoc.add_qimage_layer("06_Cel_Rim_Light", rim, blend="screen", opacity=245)
    kdoc.add_qimage_layer("07_Genga_Ink_Lineart", ink, blend="normal", opacity=255)

    vfx_f, glow_f = paint_water_front()
    kdoc.add_qimage_layer("08_VFX_Water_Front", vfx_f, blend="normal", opacity=255)

    # Combine front & back glow into Krita Gaussian Blur T-Light Bloom!
    pg = make_painter(glow_f)
    pg.drawImage(0, 0, glow_b)
    pg.end()
    bloom_node = kdoc.add_qimage_layer("09_Satsuei_TLight_Bloom", glow_f, blend="screen", opacity=230)
    kdoc.apply_gaussian_blur(bloom_node, radius=20.0)

    kdoc.add_film_grain_layer("10_Satsuei_FilmGrain", strength=9.5, seed=108, opacity=68)

    kra_out = "/root/krita_studio/out/track_a_cycle3.kra"
    png_out = "/root/krita_studio/out/track_a_cycle3.png"
    kdoc.save_and_export(kra_out, png_out)
    print("RENDERED_A3_OK", os.path.getsize(kra_out), os.path.getsize(png_out), flush=True)
    sys.stdout.flush()
    os._exit(0)
