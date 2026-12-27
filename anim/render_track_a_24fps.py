import os, sys, math, random, argparse
import numpy as np
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QGuiApplication, QImage, QColor, QPainter, QPainterPath, QPen, QBrush,
    QLinearGradient, QRadialGradient
)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_draw_core import (
    new_layer_image, make_painter, qimage_to_rgba, rgba_to_qimage,
    blur_qimage, screen_composite, add_film_grain,
    chain_from_polyline, path_from_segments, eval_cubic_chain,
    draw_tapered_ink, draw_sumie_bristle_ribbon
)

W, H = 1280, 720
TOTAL_FRAMES = 144
INK_SUMI = (10, 14, 24, 250)
INK_SKIN = (72, 34, 34, 238)
SHADOW_DIR = (0.72, 0.69)

def poly_path(pts, closed=True):
    p = QPainterPath()
    p.moveTo(pts[0][0], pts[0][1])
    for x, y in pts[1:]:
        p.lineTo(x, y)
    if closed:
        p.closeSubpath()
    return p

def draw_cel_shape(p, pts, base_brush, shadow_polys=None, shadow_color=None,
                   rim_pts=None, rim_color=(165, 248, 255, 245),
                   ink_color=INK_SUMI, w_min=1.3, w_max=3.0, tension=0.25):
    segs = chain_from_polyline(pts, tension=tension, closed=True)
    path = path_from_segments(segs, closed=True)
    p.save()
    p.setClipPath(path)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(base_brush)
    p.drawPath(path)
    if shadow_polys and shadow_color is not None:
        p.setBrush(shadow_color)
        for sp in shadow_polys:
            s_segs = chain_from_polyline(sp, tension=0.25, closed=True)
            p.drawPath(path_from_segments(s_segs, closed=True))
    if rim_pts and len(rim_pts) >= 2:
        r_segs = chain_from_polyline(rim_pts, tension=0.3, closed=False)
        draw_tapered_ink(p, r_segs, w_min=1.8, w_max=5.0, color=rim_color, shadow_dir=SHADOW_DIR)
    p.restore()
    if ink_color is not None:
        draw_tapered_ink(p, segs, w_min=w_min, w_max=w_max, color=ink_color, shadow_dir=SHADOW_DIR)
    return path

def draw_sky_and_moon(p, t):
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.00, QColor(4, 10, 22))
    grad.setColorAt(0.36, QColor(9, 26, 48))
    grad.setColorAt(0.72, QColor(14, 48, 72))
    grad.setColorAt(1.00, QColor(6, 18, 30))
    p.fillRect(0, 0, W, H, grad)

    rng = random.Random(707)
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(110):
        sx = rng.uniform(20, W - 20)
        sy = rng.uniform(10, 390)
        r = rng.uniform(0.6, 1.8)
        tw = 0.72 + 0.28 * math.sin(t * 7.0 + i)
        p.setBrush(QColor(215, 244, 255, int(rng.uniform(45, 160) * tw)))
        p.drawEllipse(QPointF(sx, sy), r, r)

    mx, my = 945.0 - t * 14.0, 170.0 - t * 6.0
    for rad, col in [
        (295, QColor(78, 198, 228, 30)),
        (195, QColor(152, 232, 248, 56)),
        (120, QColor(222, 248, 255, 110)),
    ]:
        rg = QRadialGradient(mx, my, rad)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), rad, rad)

    mg = QRadialGradient(mx - 14, my - 12, 88)
    mg.setColorAt(0.00, QColor(254, 255, 252))
    mg.setColorAt(0.84, QColor(232, 246, 252))
    mg.setColorAt(1.00, QColor(186, 224, 242))
    p.setBrush(mg)
    p.drawEllipse(QPointF(mx, my), 86, 86)

    p.setBrush(QColor(178, 206, 222, 58))
    for cx, cy, rx, ry in [
        (mx - 22, my - 16, 22, 16), (mx + 20, my - 6, 18, 15),
        (mx - 6, my + 24, 25, 13), (mx + 30, my + 22, 11, 9),
    ]:
        p.drawEllipse(QPointF(cx, cy), rx, ry)

    for rx0, rx1, alpha in [(820, 420, 26), (920, 610, 32), (1020, 820, 22)]:
        ray = poly_path([(rx0 - 65 - t * 12, 0), (rx0 + 65 - t * 12, 0), (rx1 + 145, H), (rx1 - 145, H)])
        rg2 = QLinearGradient(rx0, 0, rx1, H)
        rg2.setColorAt(0.0, QColor(168, 238, 255, alpha))
        rg2.setColorAt(0.7, QColor(68, 182, 212, int(alpha * 0.45)))
        rg2.setColorAt(1.0, QColor(10, 30, 52, 0))
        p.setBrush(rg2)
        p.drawPath(ray)

def draw_bamboo_bijutsu(p, t):
    rng = random.Random(42)
    par_bg = -t * 32.0
    for bx in list(range(20, 800, 38)) + list(range(1095, 1275, 42)):
        w = rng.uniform(10, 18)
        x = bx + rng.uniform(-10, 10) + par_bg
        if 805 < x < 1075:
            continue
        g = QLinearGradient(x - w/2, 0, x + w/2, 0)
        g.setColorAt(0.0, QColor(6, 20, 34, 175))
        g.setColorAt(0.7, QColor(14, 44, 62, 175))
        g.setColorAt(1.0, QColor(36, 98, 120, 165))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawRect(QRectF(x - w/2, 0, w, H))
        p.setPen(QPen(QColor(8, 28, 42, 160), 1.6))
        for ny in range(int(rng.uniform(35, 95)), H, int(rng.uniform(75, 105))):
            p.drawLine(QPointF(x - w/2 - 1, ny), QPointF(x + w/2 + 1, ny))

    par_mid = -t * 58.0
    for bx, w in [(36, 36), (132, 28), (248, 24), (362, 20), (770, 26), (1126, 30), (1228, 38)]:
        x = bx + par_mid
        if 815 < x < 1060:
            continue
        g = QLinearGradient(x - w/2, 0, x + w/2, 0)
        g.setColorAt(0.00, QColor(5, 15, 26))
        g.setColorAt(0.55, QColor(14, 48, 60))
        g.setColorAt(0.88, QColor(34, 108, 124))
        g.setColorAt(1.00, QColor(102, 212, 232))
        p.setPen(QPen(QColor(6, 16, 24, 225), 1.5))
        p.setBrush(g)
        p.drawRect(QRectF(x - w/2, 0, w, H))
        for ny in range(72, H, 112):
            p.setPen(QPen(QColor(8, 24, 34), 2.5))
            p.drawLine(QPointF(x - w/2 - 2, ny), QPointF(x + w/2 + 2, ny))
            p.setPen(QPen(QColor(112, 224, 242, 160), 1.2))
            p.drawLine(QPointF(x - w/2, ny + 2.5), QPointF(x + w/2, ny + 2.5))
        p.setPen(Qt.PenStyle.NoPen)
        sway = math.sin(t * 5.0 + bx * 0.02) * 5.0
        for ly in (110, 222, 345):
            for side in (-1, 1):
                for a_deg in (18, 36, 56):
                    ang = math.radians(a_deg)
                    lx = x + side * (w * 0.45)
                    ex = lx + side * math.cos(ang) * 58 + sway
                    ey = ly + math.sin(ang) * 58
                    mx2 = (lx + ex) * 0.5
                    my2 = (ly + ey) * 0.5 - 6
                    p.setBrush(QColor(14, 52, 66, 205))
                    p.drawPath(poly_path([(lx, ly), (mx2, my2), (ex, ey), (mx2, my2 + 9)]))

    mist = QRadialGradient(690 + math.sin(t * 2.5) * 35, 415, 495)
    mist.setColorAt(0.0, QColor(68, 208, 242, 78))
    mist.setColorAt(0.55, QColor(24, 102, 138, 42))
    mist.setColorAt(1.0, QColor(6, 18, 32, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(mist)
    p.drawRect(0, 0, W, H)

    for pts in [
        [(-20, 725), (85, 650), (265, 635), (425, 690), (495, 730)],
        [(775, 730), (925, 622), (1120, 645), (1295, 725)],
        [(1015, 730), (1160, 648), (1300, 682), (1300, 735)],
    ]:
        spts = [(px + par_mid * 0.5, py) for px, py in pts]
        g_rock = QLinearGradient(0, 620, 0, 735)
        g_rock.setColorAt(0.0, QColor(26, 62, 82))
        g_rock.setColorAt(0.35, QColor(12, 28, 42))
        g_rock.setColorAt(1.0, QColor(5, 11, 20))
        draw_cel_shape(p, spts, g_rock, rim_pts=spts[1:3],
                       rim_color=(98, 212, 236, 145), w_min=1.4, w_max=2.8)

def draw_ukiyoe_foam_and_flicks(p, segs, offset_sign=1.0, scale=1.0, seed=1, phase=0.0):
    xs, ys, nxs, nys, _, u_arr = eval_cubic_chain(segs, samples_per_seg=14)
    n_pts = len(xs)
    rng = random.Random(seed)
    foam_pts = []
    for i in range(2, n_pts - 2, 2):
        u = float(u_arr[i])
        env = math.sin(u * math.pi) ** 0.55
        scallop = 16.0 * abs(math.sin(u * 22.0 - phase * 6.5 + seed))
        off = (22.0 + scallop + rng.uniform(-3, 5)) * env * scale * offset_sign
        foam_pts.append((float(xs[i]) + float(nxs[i]) * off, float(ys[i]) + float(nys[i]) * off))
    if len(foam_pts) >= 4:
        fsegs = chain_from_polyline(foam_pts, tension=0.45)
        draw_sumie_bristle_ribbon(p, fsegs, w_start=26 * scale, w_end=8 * scale,
                                  color=(8, 24, 54, 215), bristles=7, seed=seed + 3, samples_per_seg=14)
        draw_sumie_bristle_ribbon(p, fsegs, w_start=18 * scale, w_end=5 * scale,
                                  color=(240, 253, 255, 250), bristles=8, seed=seed + 7, samples_per_seg=14)

    for idx in range(10, n_pts - 8, 13):
        u = float(u_arr[idx])
        fx, fy = float(xs[idx]), float(ys[idx])
        nx, ny = float(nxs[idx]) * offset_sign, float(nys[idx]) * offset_sign
        tx, ty = float(nys[idx]), float(-nxs[idx])
        L = rng.uniform(34, 66) * scale * (0.65 + 0.5 * math.sin(u * math.pi + phase * 3.0))
        crest_pts = [
            (fx + nx * 12, fy + ny * 12),
            (fx + nx * (26 + L * 0.48) + tx * L * 0.32, fy + ny * (26 + L * 0.48) + ty * L * 0.32),
            (fx + nx * (22 + L * 0.56) + tx * L * 0.85, fy + ny * (22 + L * 0.56) + ty * L * 0.85),
            (fx + nx * (14 + L * 0.25) + tx * L * 1.02, fy + ny * (14 + L * 0.25) + ty * L * 1.02),
        ]
        cseg = chain_from_polyline(crest_pts, tension=0.42)
        draw_sumie_bristle_ribbon(p, cseg, w_start=10.5 * scale, w_end=1.2 * scale,
                                  color=(10, 28, 62, 225), bristles=4, seed=seed + idx, samples_per_seg=10)
        draw_sumie_bristle_ribbon(p, cseg, w_start=7.5 * scale, w_end=0.8 * scale,
                                  color=(246, 254, 255, 252), bristles=4, seed=seed + idx + 1, samples_per_seg=10)
        tip_x, tip_y = crest_pts[-1]
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(3):
            ddx = tip_x + tx * rng.uniform(8, 28) + nx * rng.uniform(-10, 14)
            ddy = tip_y + ty * rng.uniform(8, 28) + ny * rng.uniform(-10, 14)
            dr = rng.uniform(1.6, 4.0)
            p.setBrush(QColor(238, 253, 255, 240))
            p.drawEllipse(QPointF(ddx, ddy), dr * 1.35, dr * 0.8)

def draw_water_breathing(p, f, behind=True):
    t = f / float(TOTAL_FRAMES)
    surge = 0.65 + 0.55 * min(1.0, max(0.0, (f - 36) / 36.0))
    wave_y = math.sin(t * 14.0) * 18.0
    if behind:
        pts = [
            (-30, 625 + wave_y * 0.4), (155, 480 - wave_y * 0.6), (355, 340 + wave_y * 0.5),
            (610, 215 - wave_y * 0.8), (875, 195 + wave_y * 0.7), (1120, 295 - wave_y * 0.5), (1275, 425)
        ]
        segs = chain_from_polyline(pts, tension=0.42)
        draw_sumie_bristle_ribbon(p, segs, w_start=168 * surge, w_end=62 * surge, color=(6, 28, 72, 238), bristles=10, seed=11)
        draw_sumie_bristle_ribbon(p, segs, w_start=118 * surge, w_end=42 * surge, color=(20, 114, 194, 242), bristles=9, seed=23)
        draw_sumie_bristle_ribbon(p, segs, w_start=62 * surge, w_end=18 * surge, color=(86, 214, 250, 244), bristles=7, seed=37)
        draw_sumie_bristle_ribbon(p, segs, w_start=20 * surge, w_end=6 * surge, color=(238, 253, 255, 248), bristles=5, seed=51)
        draw_ukiyoe_foam_and_flicks(p, segs, offset_sign=-1.0, scale=1.05 * surge, seed=101, phase=t * 4.0)
    else:
        pts = [
            (40, 715), (310, 645 - wave_y * 0.6), (615, 520 + wave_y * 0.7),
            (880, 355 - wave_y * 0.9), (1095, 200 + wave_y * 0.6), (1250, 115 - wave_y * 0.4)
        ]
        segs = chain_from_polyline(pts, tension=0.42)
        draw_sumie_bristle_ribbon(p, segs, w_start=182 * surge, w_end=66 * surge, color=(5, 14, 32, 248), bristles=10, seed=7)
        draw_sumie_bristle_ribbon(p, segs, w_start=152 * surge, w_end=52 * surge, color=(14, 80, 168, 246), bristles=10, seed=19)
        draw_sumie_bristle_ribbon(p, segs, w_start=98 * surge, w_end=32 * surge, color=(48, 194, 246, 248), bristles=8, seed=31)
        draw_sumie_bristle_ribbon(p, segs, w_start=38 * surge, w_end=12 * surge, color=(240, 254, 255, 254), bristles=5, seed=43)
        draw_ukiyoe_foam_and_flicks(p, segs, offset_sign=-1.0, scale=1.15 * surge, seed=202, phase=t * 5.0)
        draw_ukiyoe_foam_and_flicks(p, segs, offset_sign=1.0, scale=0.75 * surge, seed=303, phase=t * 5.0)

        # Diagonal Satsuei katana energy slash streaks
        slash_a = 1.0 if f >= 66 else 0.45 + 0.55 * (f / 66.0)
        for sy_off, alpha, w0 in [(-18, int(185 * slash_a), 5.0), (12, int(165 * slash_a), 4.0), (36, int(130 * slash_a), 3.2)]:
            s_pts = [(640, 342 + sy_off), (890, 212 + sy_off * 0.8), (1180, 82 + sy_off * 0.6)]
            draw_tapered_ink(p, chain_from_polyline(s_pts, tension=0.3),
                             w_min=0.6, w_max=w0, color=(200, 248, 255, alpha), shadow_dir=SHADOW_DIR)

        # Animated spray droplets flung along the slash velocity!
        xs, ys, _, _, _, _ = eval_cubic_chain(segs, samples_per_seg=10)
        rng = random.Random(888)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(125):
            i_pt = rng.randint(0, len(xs) - 1)
            vx = rng.uniform(55, 190)
            vy = rng.uniform(-110, -20)
            cyc = ((t * 1.8 + i * 0.037) % 1.0)
            dx = float(xs[i_pt]) + rng.uniform(-125, 125) + vx * (cyc - 0.35)
            dy = float(ys[i_pt]) + rng.uniform(-100, 90) + vy * (cyc - 0.35)
            dr = rng.uniform(1.4, 5.4)
            p.setBrush(QColor(236, 253, 255, int(rng.uniform(160, 252))))
            p.drawEllipse(QPointF(dx, dy), dr * 1.35, dr * 0.8)

def draw_hero_swordsman_a6(p, f):
    # Motion curves: anticipation (0..48) -> surge lunge (48..72) -> follow-through settle (72..143)
    t2 = (f // 2) / 72.0  # on-2s cloth & hair ripple!
    if f < 48:
        u = f / 48.0
        ox = -22.0 * math.sin(u * math.pi * 0.5)
        oy = 8.0 * math.sin(u * math.pi * 0.5)
        katana_ang = -0.50 - 0.24 * math.sin(u * math.pi * 0.5)
    elif f < 72:
        u = (f - 48) / 24.0
        ease = u * u * (3 - 2 * u)
        ox = -22.0 + 54.0 * ease
        oy = 8.0 - 14.0 * ease
        katana_ang = -0.74 + 0.36 * ease
    else:
        u = (f - 72) / 72.0
        ox = 32.0 - 8.0 * math.sin(u * math.pi * 0.5)
        oy = -6.0 + 4.0 * math.sin(u * math.pi * 0.5)
        katana_ang = -0.38 - 0.10 * math.sin(u * math.pi * 0.5)

    p.save()
    p.translate(ox, oy)
    flutter = math.sin(t2 * 18.0) * 14.0
    flutter2 = math.cos(t2 * 14.0) * 10.0

    # 1. BILLOWING FLARED ICHIMATSU HAORI COAT TAIL
    haori_back = [
        (455, 258), (338, 274 + flutter * 0.3), (205, 318 + flutter * 0.7),
        (92 + flutter2 * 0.8, 396 + flutter), (126 + flutter2 * 0.5, 472 + flutter * 0.8),
        (218, 514 + flutter2 * 0.6), (178, 572 + flutter * 0.7), (305, 570 + flutter2 * 0.4),
        (422, 518), (498, 445), (512, 278)
    ]
    h_segs = chain_from_polyline(haori_back, tension=0.24, closed=True)
    h_path = path_from_segments(h_segs, closed=True)
    p.save()
    p.setClipPath(h_path)
    hg = QLinearGradient(100, 280, 500, 560)
    hg.setColorAt(0.0, QColor(18, 152, 114))
    hg.setColorAt(0.55, QColor(12, 106, 82))
    hg.setColorAt(1.0, QColor(6, 42, 44))
    p.fillRect(QRectF(60, 220, 500, 380), hg)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(10, 14, 24, 234))
    ts = 36
    for r in range(0, 11):
        for c in range(0, 14):
            if (r + c) % 2 == 0:
                x0 = 80 + c * ts
                y0 = 230 + r * ts + math.sin(c * 0.65 + t2 * 6.0) * 14
                p.drawPath(poly_path([
                    (x0, y0), (x0 + ts, y0 + math.cos(c * 0.65) * 6),
                    (x0 + ts - 6, y0 + ts + math.cos(c * 0.65) * 6), (x0 - 6, y0 + ts)
                ]))
    p.setBrush(QColor(6, 16, 34, 160))
    for fold in [
        [(378, 275), (275, 368 + flutter * 0.3), (155, 475 + flutter * 0.6), (228, 518), (355, 398)],
        [(442, 322), (362, 455), (268, 570 + flutter2 * 0.4), (368, 558), (474, 428)],
        [(312, 284), (195, 360 + flutter * 0.5), (112, 435 + flutter * 0.8), (145, 468), (295, 336)],
    ]:
        p.drawPath(path_from_segments(chain_from_polyline(fold, tension=0.32, closed=True), closed=True))
    draw_tapered_ink(p, chain_from_polyline([(102 + flutter2 * 0.6, 392 + flutter), (205, 322 + flutter * 0.6), (338, 278), (455, 260)], tension=0.3),
                     w_min=2.2, w_max=6.4, color=(165, 248, 255, 240), shadow_dir=SHADOW_DIR)
    p.restore()
    draw_tapered_ink(p, h_segs, w_min=1.8, w_max=3.8, color=INK_SUMI, shadow_dir=SHADOW_DIR)

    # 2. DEEP ATHLETIC LUNGE LEGS
    back_leg = [(432, 468), (348, 568), (258, 745), (324, 750), (412, 595), (488, 495)]
    draw_cel_shape(p, back_leg, QColor(16, 22, 36),
                   shadow_polys=[[(432, 468), (348, 568), (288, 745), (350, 610), (455, 485)]],
                   shadow_color=QColor(8, 12, 22, 165), w_min=1.5, w_max=3.2)

    front_thigh = [(465, 460), (602, 512), (628, 568), (566, 598), (448, 522)]
    ft_g = QLinearGradient(455, 465, 628, 595)
    ft_g.setColorAt(0.0, QColor(18, 24, 38))
    ft_g.setColorAt(0.75, QColor(32, 46, 68))
    ft_g.setColorAt(1.0, QColor(98, 202, 238))
    draw_cel_shape(p, front_thigh, ft_g,
                   shadow_polys=[[(455, 518), (566, 595), (620, 565), (548, 545)]],
                   shadow_color=QColor(8, 14, 26, 175),
                   rim_pts=[(482, 468), (598, 516), (624, 560)], w_min=1.6, w_max=3.4)

    front_shin = [(568, 572), (622, 566), (642, 755), (586, 755)]
    draw_cel_shape(p, front_shin, QColor(234, 246, 254),
                   shadow_polys=[[(568, 572), (596, 570), (612, 755), (586, 755)]],
                   shadow_color=QColor(122, 162, 192, 155), w_min=1.4, w_max=2.6, tension=0.15)
    for wy in (598, 628, 658, 688):
        draw_tapered_ink(p, chain_from_polyline([(574, wy), (628, wy - 6)]),
                         w_min=1.0, w_max=2.0, color=(34, 48, 68, 205))

    # 3. TORSO & BELT
    torso = [(462, 244), (560, 266), (558, 372), (528, 476), (432, 478), (434, 362)]
    tr_g = QLinearGradient(434, 250, 562, 476)
    tr_g.setColorAt(0.0, QColor(16, 22, 36))
    tr_g.setColorAt(0.72, QColor(30, 42, 62))
    tr_g.setColorAt(1.0, QColor(118, 228, 252))
    draw_cel_shape(p, torso, tr_g,
                   shadow_polys=[[(434, 255), (488, 265), (476, 478), (432, 478)]],
                   shadow_color=QColor(7, 12, 22, 175),
                   rim_pts=[(556, 270), (556, 372), (526, 468)], w_min=1.6, w_max=3.4, tension=0.22)
    collar = [(492, 226), (552, 242), (550, 272), (484, 258)]
    draw_cel_shape(p, collar, QColor(24, 34, 52), rim_pts=[(550, 244), (548, 270)], w_min=1.3, w_max=2.5, tension=0.15)
    p.setPen(QPen(QColor(*INK_SUMI), 1.2))
    p.setBrush(QColor(242, 206, 122))
    for bx, by in [(532, 294), (526, 340), (520, 386)]:
        p.drawEllipse(QPointF(bx, by), 5.2, 5.2)
    belt = [(426, 444), (536, 436), (538, 466), (428, 474)]
    draw_cel_shape(p, belt, QColor(236, 246, 254),
                   shadow_polys=[[(426, 444), (476, 442), (478, 472), (428, 474)]],
                   shadow_color=QColor(136, 172, 202, 155), w_min=1.3, w_max=2.5, tension=0.15)
    draw_cel_shape(p, [(492, 434), (518, 432), (520, 468), (494, 470)],
                   QColor(186, 212, 230), w_min=1.2, w_max=2.0, tension=0.1)

    # 4. LAYERED BACK HAIR + V-JAW ANIME FACE + EXPRESSIVE CRIMSON EYE
    hf = flutter * 0.35
    back_hair = [
        (518, 175), (464, 212 + hf), (480, 186), (428, 202 + hf), (458, 166),
        (414, 152 + hf * 0.7), (464, 134), (434, 102 + hf * 0.5), (492, 110), (526, 138)
    ]
    draw_cel_shape(p, back_hair, QColor(20, 10, 18),
                   shadow_polys=[[(414, 152), (464, 134), (492, 182), (428, 202)]],
                   shadow_color=QColor(8, 6, 14, 180), w_min=1.3, w_max=2.8, tension=0.28)

    neck = [(508, 198), (542, 208), (538, 248), (498, 238)]
    draw_cel_shape(p, neck, QColor(234, 194, 174),
                   shadow_polys=[[(508, 198), (542, 208), (534, 232), (502, 224)]],
                   shadow_color=QColor(148, 102, 98, 190), ink_color=INK_SKIN, w_min=1.0, w_max=2.0, tension=0.2)

    face = [
        (508, 130), (562, 126), (590, 148), (593, 169), (604, 184),
        (593, 192), (594, 201), (586, 211), (574, 225),
        (556, 224), (526, 208), (508, 182), (504, 154)
    ]
    fc_g = QLinearGradient(504, 128, 604, 225)
    fc_g.setColorAt(0.00, QColor(198, 154, 144))
    fc_g.setColorAt(0.55, QColor(248, 214, 194))
    fc_g.setColorAt(0.90, QColor(255, 232, 214))
    fc_g.setColorAt(1.00, QColor(224, 250, 255))
    draw_cel_shape(p, face, fc_g,
                   shadow_polys=[
                       [(504, 144), (534, 146), (538, 212), (508, 182)],
                       [(570, 185), (594, 186), (588, 194), (576, 191)]
                   ],
                   shadow_color=QColor(156, 110, 110, 125),
                   rim_pts=[(590, 150), (602, 184), (590, 208), (574, 223)],
                   ink_color=INK_SKIN, w_min=1.0, w_max=2.1, tension=0.18)

    ear = [(502, 166), (514, 164), (516, 190), (504, 192)]
    draw_cel_shape(p, ear, QColor(236, 192, 174), ink_color=INK_SKIN, w_min=0.9, w_max=1.7, tension=0.35)

    scar = [(544, 130), (572, 134), (578, 148), (566, 155), (558, 147), (546, 152), (538, 140)]
    draw_cel_shape(p, scar, QColor(150, 32, 46, 230),
                   shadow_polys=[[(544, 130), (564, 134), (556, 149), (538, 140)]],
                   shadow_color=QColor(92, 16, 28, 165), ink_color=(72, 14, 24, 195), w_min=0.7, w_max=1.4, tension=0.2)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(250, 253, 255))
    p.drawPath(poly_path([(556, 168), (586, 163), (588, 179), (562, 181)]))
    p.setBrush(QColor(162, 182, 208, 150))
    p.drawPath(poly_path([(556, 168), (586, 163), (587, 170), (558, 173)]))
    ir_g = QRadialGradient(575.5, 172.5, 10.5)
    ir_g.setColorAt(0.00, QColor(34, 6, 12))
    ir_g.setColorAt(0.42, QColor(156, 22, 40))
    ir_g.setColorAt(0.80, QColor(232, 68, 82))
    ir_g.setColorAt(1.00, QColor(78, 10, 20))
    p.setBrush(ir_g)
    p.drawEllipse(QPointF(575.5, 172.5), 7.8, 8.2)
    p.setBrush(QColor(18, 5, 10))
    p.drawEllipse(QPointF(576.0, 172.5), 3.3, 3.8)
    p.setBrush(QColor(248, 254, 255))
    p.drawEllipse(QPointF(579.2, 168.8), 2.8, 2.5)
    p.setBrush(QColor(148, 244, 255, 235))
    p.drawEllipse(QPointF(572.0, 177.2), 2.0, 1.5)
    draw_tapered_ink(p, chain_from_polyline([(558, 162), (576, 159), (588, 161)]), w_min=0.6, w_max=1.3, color=INK_SKIN)
    draw_tapered_ink(p, chain_from_polyline([(551, 170), (572, 162), (590, 164)]), w_min=1.8, w_max=4.6, color=INK_SUMI)
    draw_tapered_ink(p, chain_from_polyline([(562, 181), (584, 180)]), w_min=0.8, w_max=1.6, color=INK_SUMI)
    draw_tapered_ink(p, chain_from_polyline([(550, 155), (574, 154), (592, 159)]), w_min=1.4, w_max=3.4, color=(26, 12, 18, 248))
    draw_tapered_ink(p, chain_from_polyline([(578, 202), (589, 201), (595, 203)]), w_min=1.0, w_max=2.0, color=(104, 44, 46, 240))

    # Swinging Hanafuda earring
    es = math.sin(t2 * 16.0) * 7.0
    ear_pts = [(504, 192), (518, 192), (498 + es, 232), (482 + es, 232)]
    draw_cel_shape(p, ear_pts, QColor(246, 250, 255), ink_color=INK_SUMI, w_min=1.0, w_max=1.8, tension=0.08)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(218, 42, 48))
    p.drawEllipse(QPointF(502 + es * 0.4, 206), 5.0, 5.0)
    p.setBrush(QColor(34, 40, 56))
    p.drawPath(poly_path([(486 + es * 0.8, 227), (496 + es * 0.8, 217), (502 + es * 0.8, 225)]))

    # Layered organic crown hair + overlapping bangs
    hair_crown = [
        (506, 174), (452, 170 + hf * 0.4), (478, 148), (434, 128 + hf * 0.5), (484, 114),
        (466, 86 + hf * 0.3), (514, 92), (528, 68), (558, 86), (590, 78),
        (586, 108), (610, 116), (594, 138), (576, 130), (552, 130), (526, 146), (512, 168)
    ]
    hr_g = QLinearGradient(434, 68, 610, 176)
    hr_g.setColorAt(0.00, QColor(14, 8, 18))
    hr_g.setColorAt(0.50, QColor(64, 16, 28))
    hr_g.setColorAt(0.86, QColor(146, 38, 54))
    hr_g.setColorAt(1.00, QColor(216, 98, 112))
    draw_cel_shape(p, hair_crown, hr_g,
                   shadow_polys=[[(434, 128), (484, 114), (516, 168), (452, 170)]],
                   shadow_color=QColor(12, 8, 18, 155),
                   rim_pts=[(528, 70), (588, 82), (608, 116), (594, 138)],
                   w_min=1.3, w_max=2.8, tension=0.30)
    for lock_pts in [
        [(574, 122), (596, 134), (604, 154), (588, 142), (568, 132)],
        [(548, 118), (570, 138), (564, 156), (550, 140), (538, 128)],
        [(526, 130), (542, 154), (534, 184), (522, 168), (516, 146)],
        [(514, 144), (522, 172), (516, 198), (506, 180), (506, 158)],
    ]:
        draw_cel_shape(p, lock_pts, QColor(98, 24, 38),
                       rim_pts=lock_pts[0:2], rim_color=(212, 110, 126, 185),
                       w_min=0.9, w_max=2.0, tension=0.28)
    for hline in [[(496, 102), (538, 92), (576, 102)], [(482, 124), (522, 112), (562, 116)]]:
        draw_tapered_ink(p, chain_from_polyline(hline, tension=0.35),
                         w_min=1.2, w_max=3.2, color=(224, 116, 134, 185))

    # 5. HAORI SLEEVE + SCULPTED FISTS + NICHIRIN KATANA + SMEAR FRAMES (68..71)!
    cuff_cavity = [(578, 326), (624, 344), (594, 396), (558, 376)]
    draw_cel_shape(p, cuff_cavity, QColor(8, 12, 22), w_min=1.2, w_max=2.2, tension=0.2)
    sleeve_near = [(476, 260), (556, 286), (618, 342), (582, 392), (504, 376), (456, 328)]
    s_segs = chain_from_polyline(sleeve_near, tension=0.22, closed=True)
    s_path = path_from_segments(s_segs, closed=True)
    p.save()
    p.setClipPath(s_path)
    p.fillRect(QRectF(440, 245, 200, 160), QColor(16, 132, 98))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(12, 16, 24, 234))
    for r in range(0, 6):
        for c in range(0, 7):
            if (r + c) % 2 == 0:
                p.drawRect(QRectF(444 + c * 30, 248 + r * 30, 30, 30))
    p.setBrush(QColor(6, 18, 34, 150))
    p.drawPath(poly_path([(456, 328), (582, 392), (618, 358), (506, 338)]))
    p.restore()
    draw_tapered_ink(p, s_segs, w_min=1.6, w_max=3.4, color=INK_SUMI, shadow_dir=SHADOW_DIR)

    gx, gy = 626.0, 348.0
    dx, dy = math.cos(katana_ang), math.sin(katana_ang)
    nx, ny = -dy, dx

    # 4-Frame Anime Katana Crescent Smear Arc on frames 68..71!
    if 68 <= f <= 71:
        p.setPen(Qt.PenStyle.NoPen)
        for da, col in [(-0.26, QColor(52, 212, 255, 110)), (-0.14, QColor(168, 248, 255, 165)), (-0.05, QColor(246, 254, 255, 215))]:
            a1, a2 = katana_ang + da, katana_ang + da + 0.14
            sm = [
                (gx + math.cos(a1) * 90,  gy + math.sin(a1) * 90),
                (gx + math.cos(a1) * 490, gy + math.sin(a1) * 490),
                (gx + math.cos(a2) * 510, gy + math.sin(a2) * 510),
                (gx + math.cos(a2) * 110, gy + math.sin(a2) * 110),
            ]
            p.setBrush(col)
            p.drawPath(poly_path(sm))

    tail_x, tail_y = gx - dx * 92, gy - dy * 92
    hilt_poly = [
        (tail_x + nx * 7.5, tail_y + ny * 7.5), (gx + nx * 8.0, gy + ny * 8.0),
        (gx - nx * 8.0, gy - ny * 8.0), (tail_x - nx * 7.5, tail_y - ny * 7.5)
    ]
    draw_cel_shape(p, hilt_poly, QColor(16, 18, 26), ink_color=INK_SUMI, w_min=1.2, w_max=2.2, tension=0.05)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(178, 36, 48))
    for k in range(1, 6):
        tx = tail_x + dx * (k * 15)
        ty = tail_y + dy * (k * 15)
        p.drawPolygon(poly_path([
            (tx + dx * 4.5, ty + dy * 4.5), (tx + nx * 4.2, ty + ny * 4.2),
            (tx - dx * 4.5, ty - dy * 4.5), (tx - nx * 4.2, ty - ny * 4.2)
        ]).toFillPolygon())

    tsuba_pts = [
        (gx + nx * 21, gy + ny * 21), (gx + dx * 6 + nx * 17, gy + dy * 6 + ny * 17),
        (gx + dx * 6 - nx * 17, gy + dy * 6 - ny * 17), (gx - nx * 21, gy - ny * 21)
    ]
    draw_cel_shape(p, tsuba_pts, QColor(28, 32, 42), ink_color=(232, 194, 102, 248), w_min=1.2, w_max=2.2, tension=0.1)

    tip_x, tip_y = gx + dx * 472, gy + dy * 472
    mid_x, mid_y = gx + dx * 244 + nx * 12, gy + dy * 244 + ny * 12
    blade_pts = [
        (gx + dx * 6 + nx * 7.8, gy + dy * 6 + ny * 7.8),
        (mid_x + nx * 6.8, mid_y + ny * 6.8),
        (tip_x, tip_y),
        (mid_x - nx * 5.2, mid_y - ny * 5.2),
        (gx + dx * 6 - nx * 6.8, gy + dy * 6 - ny * 6.8),
    ]
    bl_g = QLinearGradient(gx, gy, tip_x, tip_y)
    bl_g.setColorAt(0.00, QColor(14, 20, 32))
    bl_g.setColorAt(0.42, QColor(28, 56, 88))
    bl_g.setColorAt(0.82, QColor(98, 208, 244))
    bl_g.setColorAt(1.00, QColor(246, 254, 255))
    draw_cel_shape(p, blade_pts, bl_g,
                   rim_pts=[(gx + dx * 8 - nx * 5.5, gy + dy * 8 - ny * 5.5), (mid_x - nx * 4.5, mid_y - ny * 4.5), (tip_x, tip_y)],
                   rim_color=(244, 254, 255, 255), ink_color=(196, 248, 255, 248), w_min=1.0, w_max=2.5, tension=0.18)

    for h_off in (-16.0, -56.0):
        hx = gx + dx * h_off
        hy = gy + dy * h_off
        for fi in (-9.0, -3.0, 3.0, 9.0):
            fx = hx + dx * fi
            fy = hy + dy * fi
            f_pts = [
                (fx - dx * 3.1 + nx * 12.5, fy - dy * 3.1 + ny * 12.5),
                (fx + dx * 3.1 + nx * 12.5, fy + dy * 3.1 + ny * 12.5),
                (fx + dx * 3.2 - nx * 9.5,  fy + dy * 3.2 - ny * 9.5),
                (fx - dx * 3.2 - nx * 9.5,  fy - dy * 3.2 - ny * 9.5),
            ]
            draw_cel_shape(p, f_pts, QColor(244, 206, 186),
                           shadow_polys=[[(fx - dx * 3.1 + nx * 12.5, fy - dy * 3.1 + ny * 12.5),
                                          (fx + dx * 3.1 + nx * 12.5, fy + dy * 3.1 + ny * 12.5),
                                          (fx + dx * 3.1 + nx * 3.0,  fy + dy * 3.1 + ny * 3.0),
                                          (fx - dx * 3.1 + nx * 3.0,  fy - dy * 3.1 + ny * 3.0)]],
                           shadow_color=QColor(168, 118, 108, 155),
                           ink_color=INK_SKIN, w_min=0.8, w_max=1.5, tension=0.25)
        thumb_pts = [
            (hx - dx * 10 - nx * 7, hy - dy * 10 - ny * 7),
            (hx + dx * 8 - nx * 12, hy + dy * 8 - ny * 12),
            (hx + dx * 10 - nx * 4, hy + dy * 10 - ny * 4),
            (hx - dx * 9 - nx * 2,  hy - dy * 9 - ny * 2),
        ]
        draw_cel_shape(p, thumb_pts, QColor(250, 216, 196), ink_color=INK_SKIN, w_min=0.8, w_max=1.6, tension=0.3)

    p.restore()

def render_frame(f, out_path):
    t = f / float(TOTAL_FRAMES)
    # Camera push-in + damped shockwave shake after impact frame 72!
    zoom = 1.00 + 0.055 * (1.0 - math.cos(t * math.pi * 0.5))
    shx, shy = 0.0, 0.0
    if 72 <= f <= 98:
        dt = (f - 72) / 24.0
        amp = 16.0 * math.exp(-dt * 4.8)
        shx = amp * math.sin(dt * 42.0)
        shy = amp * math.cos(dt * 35.0) * 0.7

    base = new_layer_image(W, H)
    p = make_painter(base)
    p.save()
    p.translate(W * 0.5 + shx, H * 0.5 + shy)
    p.scale(zoom, zoom)
    p.translate(-W * 0.5, -H * 0.5)

    draw_sky_and_moon(p, t)
    draw_bamboo_bijutsu(p, t)
    draw_water_breathing(p, f, behind=True)
    draw_hero_swordsman_a6(p, f)
    draw_water_breathing(p, f, behind=False)
    p.restore()

    # Vignette
    vg = QRadialGradient(W * 0.54, H * 0.44, W * 0.65)
    vg.setColorAt(0.00, QColor(0, 0, 0, 0))
    vg.setColorAt(0.65, QColor(4, 10, 22, 26))
    vg.setColorAt(1.00, QColor(2, 6, 16, 178))
    p.fillRect(0, 0, W, H, vg)
    p.end()

    # Satsuei screen bloom
    glow = new_layer_image(W, H)
    pg = make_painter(glow)
    pg.setPen(Qt.PenStyle.NoPen)
    boost = 1.35 if 70 <= f <= 76 else 1.0
    for gx, gy, gr, col in [
        (840, 385, 345, QColor(48, 214, 255, min(255, int(134 * boost)))),
        (1035, 180, 240, QColor(162, 248, 255, min(255, int(145 * boost)))),
        (615, 345, 225, QColor(58, 198, 246, min(255, int(98 * boost)))),
    ]:
        rg = QRadialGradient(gx, gy, gr)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        pg.setBrush(rg)
        pg.drawEllipse(QPointF(gx, gy), gr, gr)
    pg.end()

    base_rgb = qimage_to_rgba(base)[:, :, :3].astype(np.float32) / 255.0
    glow_arr = qimage_to_rgba(blur_qimage(glow, sigma=14.0))
    comp = screen_composite(base_rgb, glow_arr, opacity=0.72)

    # 2-Frame ufotable High-Contrast B&W + Electric Cyan Impact Frames (72 & 73)!
    if f in (72, 73):
        lum = 0.299 * comp[:, :, 0] + 0.587 * comp[:, :, 1] + 0.114 * comp[:, :, 2]
        mask = (lum > 0.34).astype(np.float32)
        if f == 72:
            # High-contrast ink black & electric cyan-white flash!
            comp[:, :, 0] = mask * 0.85
            comp[:, :, 1] = mask * 0.98
            comp[:, :, 2] = np.clip(mask * 1.0 + (1.0 - mask) * 0.12, 0, 1)
        else:
            # Inverted ufotable negative flash!
            inv = 1.0 - mask
            comp[:, :, 0] = inv * 0.92
            comp[:, :, 1] = np.clip(inv * 0.96 + mask * 0.32, 0, 1)
            comp[:, :, 2] = np.clip(inv * 1.00 + mask * 0.55, 0, 1)

    comp = add_film_grain(comp, strength=0.018, seed=600 + f)
    out_rgba = np.ones((H, W, 4), dtype=np.uint8) * 255
    out_rgba[:, :, :3] = np.clip(comp * 255.0, 0, 255).astype(np.uint8)
    rgba_to_qimage(out_rgba).save(out_path, "PNG")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=8)
    ap.add_argument("--out-dir", type=str, default="frames_a")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    app = QGuiApplication(sys.argv)
    frames = [f for f in range(TOTAL_FRAMES) if f % args.num_shards == args.shard]
    for f in frames:
        render_frame(f, os.path.join(args.out_dir, f"frame_{f:04d}.png"))
    print(f"Track A shard {args.shard}/{args.num_shards} complete ({len(frames)} frames)")

if __name__ == "__main__":
    main()
