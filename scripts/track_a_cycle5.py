import os, sys, math, random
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
SHADOW_DIR = (-0.78, 0.62)
INK_SUMI = (8, 12, 22, 252)
INK_SKIN = (88, 42, 42, 225)

def poly_path(pts, closed=True):
    p = QPainterPath()
    if not pts:
        return p
    p.moveTo(pts[0][0], pts[0][1])
    for x, y in pts[1:]:
        p.lineTo(x, y)
    if closed:
        p.closeSubpath()
    return p

def draw_cel_shape(p, pts, base_brush, shadow_polys=None, shadow_color=None,
                   rim_pts=None, rim_color=(158, 248, 255, 240),
                   ink_color=INK_SUMI, w_min=1.2, w_max=2.8, tension=0.30):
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
            sp_segs = chain_from_polyline(sp, tension=0.32, closed=True)
            p.drawPath(path_from_segments(sp_segs, closed=True))
    if rim_pts:
        rseg = chain_from_polyline(rim_pts, tension=0.35, closed=False)
        draw_tapered_ink(p, rseg, w_min=2.2, w_max=6.8, color=rim_color, shadow_dir=SHADOW_DIR)
    p.restore()
    if ink_color is not None:
        draw_tapered_ink(p, segs, w_min=w_min, w_max=w_max, color=ink_color, shadow_dir=SHADOW_DIR)
    return path

def build_sky_and_moon():
    img = new_layer_image(W, H)
    p = make_painter(img)
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.00, QColor(2, 6, 16))
    grad.setColorAt(0.32, QColor(7, 20, 44))
    grad.setColorAt(0.68, QColor(16, 48, 78))
    grad.setColorAt(1.00, QColor(5, 14, 26))
    p.fillRect(0, 0, W, H, grad)

    rng = random.Random(101)
    p.setPen(Qt.PenStyle.NoPen)
    # Soft drifting nocturnal mist clouds
    for _ in range(40):
        cx = rng.uniform(-60, W + 60)
        cy = rng.uniform(35, 360)
        rx = rng.uniform(95, 270)
        ry = rng.uniform(14, 36)
        cg = QRadialGradient(cx, cy, rx)
        cg.setColorAt(0.0, QColor(26, 70, 106, int(rng.uniform(22, 52))))
        cg.setColorAt(1.0, QColor(16, 42, 74, 0))
        p.setBrush(cg)
        p.drawEllipse(QPointF(cx, cy), rx, ry)

    for _ in range(130):
        sx = rng.uniform(0, W)
        sy = rng.uniform(0, 310)
        sr = rng.uniform(0.5, 1.6)
        p.setBrush(QColor(215, 245, 255, int(rng.uniform(35, 185))))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    # Clear, unobstructed luminous full moon in the bamboo clearing!
    mx, my = 945.0, 168.0
    for r, col in [
        (510, QColor(36, 138, 208, 34)),
        (330, QColor(82, 202, 248, 62)),
        (195, QColor(174, 242, 255, 112)),
        (118, QColor(238, 253, 255, 182)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    mg = QRadialGradient(mx - 18, my - 16, 100)
    mg.setColorAt(0.0, QColor(255, 255, 255))
    mg.setColorAt(0.72, QColor(228, 249, 255))
    mg.setColorAt(1.0, QColor(178, 226, 248))
    p.setBrush(mg)
    p.drawEllipse(QPointF(mx, my), 88, 88)

    p.setBrush(QColor(142, 194, 224, 58))
    for cx, cy, rx, ry in [(-24, -18, 22, 16), (22, -26, 16, 13), (14, 18, 26, 20),
                           (-30, 24, 18, 14), (-4, 2, 14, 11), (36, 4, 12, 16)]:
        p.drawEllipse(QPointF(mx + cx, my + cy), rx, ry)
    p.end()
    return img

def build_bamboo_bijutsu():
    bg = new_layer_image(W, H)
    pb = make_painter(bg)
    beams = new_layer_image(W, H)
    pm = make_painter(beams)
    rng = random.Random(405)

    # Volumetric diagonal moonbeams pouring down from the clearing
    pm.setPen(Qt.PenStyle.NoPen)
    for bx, bw, ba in [(920, 230, 48), (670, 260, 36), (390, 200, 26)]:
        pts = [(bx, -30), (bx + bw, -30), (bx - 330 + bw, H + 40), (bx - 330, H + 40)]
        g = QLinearGradient(bx, 0, bx - 270, H)
        g.setColorAt(0.0, QColor(192, 246, 255, ba))
        g.setColorAt(0.55, QColor(115, 214, 248, int(ba * 0.48)))
        g.setColorAt(1.0, QColor(65, 160, 210, 0))
        pm.setBrush(g)
        pm.drawPath(poly_path(pts))
    pm.end()

    # Distant misty bamboo — KEEP MOON CLEARING (x=820..1070) 100% OPEN!
    pb.setPen(Qt.PenStyle.NoPen)
    for sx in range(20, W, 56):
        if 805 <= sx <= 1075:
            continue
        w_s = rng.uniform(7, 13)
        lean = rng.uniform(-18, 16)
        pb.setBrush(QColor(14, 38, 62, 110))
        pb.drawPath(poly_path([(sx, H), (sx + w_s, H), (sx + lean + w_s * 0.85, -20), (sx + lean, -20)]))

    # Hero & mid bamboo stalks framing left and far-right edges (zero overlap on moon!)
    stalks = [
        (48, 42, -16, 0.92), (142, 26, -10, 0.58), (242, 20, 6, 0.45),
        (365, 16, -6, 0.32), (655, 18, 8, 0.36), (780, 24, -12, 0.52),
        (1105, 34, 14, 0.78), (1195, 46, -10, 0.94), (1262, 28, 8, 0.65)
    ]
    for sx, sw, lean, depth in stalks:
        seg_h = 112
        for k in range(7):
            y0 = H + 20 - k * seg_h
            y1 = y0 - seg_h + 3
            x0 = sx + lean * (k / 6.0)
            x1 = sx + lean * ((k + 1) / 6.0)
            c_dark = QColor(5 + int(10 * (1 - depth)), 18 + int(22 * (1 - depth)), 32 + int(26 * (1 - depth)), 245)
            c_mid = QColor(14 + int(16 * (1 - depth)), 46 + int(26 * (1 - depth)), 62 + int(24 * (1 - depth)), 245)
            c_rim = QColor(125, 232, 252, int(135 * depth + 45))
            sg = QLinearGradient(x0 - sw * 0.5, y0, x0 + sw * 0.5, y0)
            sg.setColorAt(0.00, c_dark)
            sg.setColorAt(0.55, c_mid)
            sg.setColorAt(0.86, c_mid.lighter(128))
            sg.setColorAt(1.00, c_rim)
            pb.setBrush(sg)
            pb.drawPath(poly_path([(x0 - sw * 0.5, y0), (x0 + sw * 0.5, y0),
                                   (x1 + sw * 0.47, y1), (x1 - sw * 0.47, y1)]))
            pb.setPen(QPen(QColor(8, 24, 38, 70), 1.0))
            pb.drawLine(QPointF(x0 - sw * 0.15, y0), QPointF(x1 - sw * 0.15, y1))
            pb.drawLine(QPointF(x0 + sw * 0.12, y0), QPointF(x1 + sw * 0.12, y1))
            pb.setPen(Qt.PenStyle.NoPen)

            pb.setBrush(QColor(8, 22, 34, 220))
            pb.drawRoundedRect(QRectF(x1 - sw * 0.55, y1 - 3.5, sw * 1.10, 6.5), 2.5, 2.5)
            pb.setBrush(QColor(168, 242, 255, int(95 * depth + 35)))
            pb.drawRoundedRect(QRectF(x1 - sw * 0.48, y1 - 3.0, sw * 0.96, 2.2), 1.0, 1.0)

            if k >= 3 and (k + int(sx)) % 2 == 0:
                for side in (-1, 1):
                    for li in range(4):
                        ang = side * (0.28 + li * 0.28)
                        llen = rng.uniform(44, 86) * (0.65 + 0.5 * depth)
                        lx0, ly0 = x1 + side * sw * 0.42, y1
                        lx2 = lx0 + math.cos(ang) * llen * side
                        ly2 = ly0 + math.sin(abs(ang)) * llen * 0.52 + 16
                        mx_l = (lx0 + lx2) * 0.5
                        my_l = (ly0 + ly2) * 0.5 - 10
                        leaf = QPainterPath()
                        leaf.moveTo(lx0, ly0)
                        leaf.quadTo(mx_l, my_l - 4.5, lx2, ly2)
                        leaf.quadTo(mx_l, my_l + 6.0, lx0, ly0)
                        pb.setBrush(QColor(14, 46, 62, 225) if li % 2 else QColor(24, 72, 92, 210))
                        pb.drawPath(leaf)

    # Backlit turquoise ground mist behind hero (creates dramatic silhouette separation!)
    back_mist = QRadialGradient(540, 440, 360)
    back_mist.setColorAt(0.0, QColor(42, 148, 198, 95))
    back_mist.setColorAt(0.6, QColor(22, 86, 128, 45))
    back_mist.setColorAt(1.0, QColor(10, 32, 54, 0))
    pb.setBrush(back_mist)
    pb.drawEllipse(QPointF(540, 440), 360, 260)

    mist = QLinearGradient(0, 510, 0, H)
    mist.setColorAt(0.0, QColor(36, 98, 134, 0))
    mist.setColorAt(0.45, QColor(24, 68, 102, 140))
    mist.setColorAt(0.80, QColor(10, 26, 44, 240))
    mist.setColorAt(1.0, QColor(4, 10, 20, 255))
    pb.fillRect(0, 510, W, 210, mist)

    for rx, ry, rw, rh in [(110, 685, 115, 36), (955, 675, 140, 42), (1140, 690, 125, 38)]:
        rock = [(rx - rw, ry + rh), (rx - rw * 0.7, ry - rh * 0.3), (rx, ry - rh),
                (rx + rw * 0.65, ry - rh * 0.4), (rx + rw, ry + rh)]
        rg = QLinearGradient(rx, ry - rh, rx, ry + rh)
        rg.setColorAt(0.0, QColor(46, 96, 124, 235))
        rg.setColorAt(0.4, QColor(16, 36, 54, 245))
        rg.setColorAt(1.0, QColor(5, 12, 22, 255))
        draw_cel_shape(pb, rock, rg, ink_color=(8, 16, 28, 220), w_min=1.0, w_max=2.2)

    pb.end()
    return bg, beams

def draw_organic_foam_plume(p, segs, offset_sign=1.0, scale=1.0, seed=1):
    # Continuous flowing ukiyo-e foam plumes & tapered curling spray tendrils (ZERO stamped banana paws!)
    xs, ys, nxs, nys, _, u_arr = eval_cubic_chain(segs, samples_per_seg=14)
    n_pts = len(xs)
    rng = random.Random(seed)
    # 1. Flowing irregular white foam border hugging the wave edge
    foam_pts = []
    for i in range(2, n_pts - 2, 2):
        u = float(u_arr[i])
        env = math.sin(u * math.pi) ** 0.6
        off = (26.0 + 18.0 * math.sin(u * 26.0 + seed) + rng.uniform(-4, 6)) * env * scale * offset_sign
        foam_pts.append((float(xs[i]) + float(nxs[i]) * off, float(ys[i]) + float(nys[i]) * off))
    if len(foam_pts) >= 4:
        fsegs = chain_from_polyline(foam_pts, tension=0.45)
        draw_sumie_bristle_ribbon(p, fsegs, w_start=26 * scale, w_end=8 * scale,
                                  color=(14, 52, 104, 195), bristles=7, seed=seed + 3)
        draw_sumie_bristle_ribbon(p, fsegs, w_start=18 * scale, w_end=5 * scale,
                                  color=(238, 252, 255, 248), bristles=8, seed=seed + 7)

    # 2. Delicate, asymmetric, whip-thin curling Hokusai spray tendrils peeling off the wave crest!
    for idx in range(8, n_pts - 6, 11):
        u = float(u_arr[idx])
        fx, fy = float(xs[idx]), float(ys[idx])
        nx, ny = float(nxs[idx]) * offset_sign, float(nys[idx]) * offset_sign
        tx, ty = float(nys[idx]), float(-nxs[idx])
        L = rng.uniform(36, 74) * scale * (0.65 + 0.55 * math.sin(u * math.pi))
        curl = rng.uniform(0.6, 1.25)
        # Main whip tendril curving forward and curling inward at tip
        t_pts = [
            (fx + nx * 16, fy + ny * 16),
            (fx + nx * (26 + L * 0.45) + tx * L * 0.45, fy + ny * (26 + L * 0.45) + ty * L * 0.45),
            (fx + nx * (18 + L * 0.65) + tx * L * 0.95, fy + ny * (18 + L * 0.65) + ty * L * 0.95),
            (fx + nx * (8 + L * 0.35 * curl) + tx * L * 1.05, fy + ny * (8 + L * 0.35 * curl) + ty * L * 1.05),
        ]
        tseg = chain_from_polyline(t_pts, tension=0.48)
        # Thin dark ink halo UNDER pure white tapered foam tendril
        draw_tapered_ink(p, tseg, w_min=1.2, w_max=6.8 * scale, color=(12, 36, 74, 210), shadow_dir=SHADOW_DIR)
        draw_tapered_ink(p, tseg, w_min=0.7, w_max=4.6 * scale, color=(246, 254, 255, 252), shadow_dir=SHADOW_DIR)
        # Tiny spray droplets flung off the tip of each tendril
        tip_x, tip_y = t_pts[-1]
        p.setPen(Qt.PenStyle.NoPen)
        for d in range(3):
            ddx = tip_x + tx * rng.uniform(8, 32) + nx * rng.uniform(-12, 16)
            ddy = tip_y + ty * rng.uniform(8, 32) + ny * rng.uniform(-12, 16)
            dr = rng.uniform(1.6, 4.2)
            p.setBrush(QColor(236, 253, 255, 235))
            p.drawEllipse(QPointF(ddx, ddy), dr * 1.3, dr * 0.85)

def build_water_breathing(behind=True):
    img = new_layer_image(W, H)
    p = make_painter(img)
    if behind:
        pts = [(-30, 625), (155, 480), (355, 340), (610, 215), (875, 195), (1120, 295), (1275, 425)]
        segs = chain_from_polyline(pts, tension=0.42)
        draw_sumie_bristle_ribbon(p, segs, w_start=165, w_end=60, color=(8, 34, 82, 232), bristles=12, seed=11)
        draw_sumie_bristle_ribbon(p, segs, w_start=114, w_end=40, color=(22, 118, 196, 238), bristles=10, seed=23)
        draw_sumie_bristle_ribbon(p, segs, w_start=60, w_end=18, color=(86, 212, 248, 242), bristles=8, seed=37)
        draw_sumie_bristle_ribbon(p, segs, w_start=20, w_end=6, color=(236, 252, 255, 245), bristles=5, seed=51)
        draw_organic_foam_plume(p, segs, offset_sign=-1.0, scale=1.05, seed=101)
    else:
        pts = [(40, 715), (310, 645), (615, 520), (880, 355), (1095, 200), (1250, 115)]
        segs = chain_from_polyline(pts, tension=0.42)
        # 1. Thick sumi-e dark calligraphy silhouette underneath
        draw_sumie_bristle_ribbon(p, segs, w_start=176, w_end=64, color=(6, 16, 36, 245), bristles=11, seed=7)
        # 2. Deep Prussian blue -> cerulean -> electric cyan -> white inner caustic
        draw_sumie_bristle_ribbon(p, segs, w_start=148, w_end=50, color=(14, 82, 168, 245), bristles=12, seed=19)
        draw_sumie_bristle_ribbon(p, segs, w_start=96, w_end=30, color=(48, 192, 245, 248), bristles=9, seed=31)
        draw_sumie_bristle_ribbon(p, segs, w_start=38, w_end=12, color=(236, 253, 255, 252), bristles=6, seed=43)
        # 3. Flowing organic foam crest & whip tendrils (ZERO banana paws!)
        draw_organic_foam_plume(p, segs, offset_sign=-1.0, scale=1.15, seed=202)
        draw_organic_foam_plume(p, segs, offset_sign=1.0, scale=0.75, seed=303)

        # 4. Crisp glowing spray droplets & water-mist beads
        xs, ys, _, _, _, _ = eval_cubic_chain(segs, samples_per_seg=10)
        rng = random.Random(888)
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(110):
            i_pt = rng.randint(0, len(xs) - 1)
            dx = float(xs[i_pt]) + rng.uniform(-145, 145)
            dy = float(ys[i_pt]) + rng.uniform(-120, 100)
            dr = rng.uniform(1.5, 5.8)
            p.setBrush(QColor(232, 252, 255, int(rng.uniform(155, 250))))
            p.drawEllipse(QPointF(dx, dy), dr * 1.3, dr * 0.8)
    p.end()
    return img

def build_hero_swordsman_a5():
    # ATHLETIC 16-DEGREE FORWARD BATTLE LEAN! Dynamic flowing hair & crisp ufotable 3-tone cel!
    img = new_layer_image(W, H)
    p = make_painter(img)

    # 1. BILLOWING FLARED ICHIMATSU HAORI COAT TAIL (sweeping dynamically from forward-leaning shoulders!)
    haori_back = [
        (455, 258), (338, 274), (205, 318), (92, 396), (126, 472),
        (218, 514), (178, 572), (305, 570), (422, 518), (498, 445), (512, 278)
    ]
    h_segs = chain_from_polyline(haori_back, tension=0.24, closed=True)
    h_path = path_from_segments(h_segs, closed=True)
    p.save()
    p.setClipPath(h_path)
    hg = QLinearGradient(100, 280, 500, 560)
    hg.setColorAt(0.0, QColor(18, 150, 112))
    hg.setColorAt(0.55, QColor(12, 104, 80))
    hg.setColorAt(1.0, QColor(6, 42, 44))
    p.fillRect(QRectF(70, 230, 480, 360), hg)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(10, 14, 24, 232))
    ts = 36
    for r in range(0, 11):
        for c in range(0, 14):
            if (r + c) % 2 == 0:
                x0 = 80 + c * ts
                y0 = 230 + r * ts + math.sin(c * 0.65) * 14
                p.drawPath(poly_path([
                    (x0, y0), (x0 + ts, y0 + math.cos(c * 0.65) * 6),
                    (x0 + ts - 6, y0 + ts + math.cos(c * 0.65) * 6), (x0 - 6, y0 + ts)
                ]))
    # Hard-edged cel fold shadows
    p.setBrush(QColor(6, 18, 36, 150))
    for fold in [
        [(378, 275), (275, 368), (155, 475), (228, 518), (355, 398)],
        [(442, 322), (362, 455), (268, 570), (368, 558), (474, 428)],
    ]:
        p.drawPath(path_from_segments(chain_from_polyline(fold, tension=0.32, closed=True), closed=True))
    draw_tapered_ink(p, chain_from_polyline([(102, 392), (205, 322), (338, 278), (455, 260)], tension=0.3),
                     w_min=2.2, w_max=6.4, color=(162, 248, 255, 235), shadow_dir=SHADOW_DIR)
    p.restore()
    draw_tapered_ink(p, h_segs, w_min=1.8, w_max=3.8, color=INK_SUMI, shadow_dir=SHADOW_DIR)

    # 2. DEEP ATHLETIC LUNGE LEGS (extends cleanly off bottom frame edge!)
    back_leg = [(432, 468), (348, 568), (258, 730), (324, 735), (412, 595), (488, 495)]
    draw_cel_shape(p, back_leg, QColor(16, 22, 36),
                   shadow_polys=[[(432, 468), (348, 568), (288, 730), (350, 610), (455, 485)]],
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
    # Front shin extends cleanly off bottom of 720p frame (no floating stump!)
    front_shin = [(568, 572), (622, 566), (642, 740), (586, 740)]
    draw_cel_shape(p, front_shin, QColor(234, 246, 254),
                   shadow_polys=[[(568, 572), (596, 570), (612, 740), (586, 740)]],
                   shadow_color=QColor(122, 162, 192, 155), w_min=1.4, w_max=2.6, tension=0.15)
    for wy in (598, 628, 658, 688):
        draw_tapered_ink(p, chain_from_polyline([(574, wy), (628, wy - 6)]),
                         w_min=1.0, w_max=2.0, color=(34, 48, 68, 205))

    # 3. FORWARD-LEANING TORSO (~16° diagonal athletic attack stance!)
    torso = [(462, 244), (560, 266), (558, 372), (528, 476), (432, 478), (434, 362)]
    tr_g = QLinearGradient(434, 250, 562, 476)
    tr_g.setColorAt(0.0, QColor(16, 22, 36))
    tr_g.setColorAt(0.72, QColor(30, 42, 62))
    tr_g.setColorAt(1.0, QColor(118, 228, 252))
    draw_cel_shape(p, torso, tr_g,
                   shadow_polys=[[(434, 255), (488, 265), (476, 478), (432, 478)]],
                   shadow_color=QColor(7, 12, 22, 175),
                   rim_pts=[(556, 270), (556, 372), (526, 468)], w_min=1.6, w_max=3.4, tension=0.22)

    collar = [(492, 224), (554, 240), (552, 272), (484, 258)]
    draw_cel_shape(p, collar, QColor(24, 34, 52),
                   rim_pts=[(552, 242), (550, 270)], w_min=1.3, w_max=2.5, tension=0.15)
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

    # 4. FORWARD-THRUST NECK & FIERCE 3/4 ANIME HEAD (shifted forward to match 16° lunge!)
    neck = [(504, 198), (548, 210), (544, 250), (492, 238)]
    draw_cel_shape(p, neck, QColor(234, 196, 176),
                   shadow_polys=[[(504, 198), (546, 210), (536, 232), (498, 222)]],
                   shadow_color=QColor(152, 108, 104, 180), ink_color=INK_SKIN, w_min=1.1, w_max=2.2, tension=0.2)

    face = [
        (502, 132), (558, 128), (592, 152), (595, 176), (602, 188),
        (593, 196), (594, 206), (586, 216), (566, 230),
        (526, 222), (504, 196), (496, 162)
    ]
    fc_g = QLinearGradient(498, 130, 602, 228)
    fc_g.setColorAt(0.00, QColor(196, 154, 144))
    fc_g.setColorAt(0.58, QColor(246, 212, 192))
    fc_g.setColorAt(0.90, QColor(254, 228, 208))
    fc_g.setColorAt(1.00, QColor(220, 250, 255))
    draw_cel_shape(p, face, fc_g,
                   shadow_polys=[[(496, 148), (534, 150), (538, 220), (504, 196)]],
                   shadow_color=QColor(158, 114, 114, 120),
                   rim_pts=[(592, 154), (600, 188), (590, 212), (566, 228)],
                   ink_color=INK_SKIN, w_min=1.1, w_max=2.3, tension=0.22)

    ear = [(496, 166), (508, 164), (510, 192), (496, 192)]
    draw_cel_shape(p, ear, QColor(232, 188, 170), ink_color=INK_SKIN, w_min=0.9, w_max=1.8, tension=0.35)

    scar = [(536, 132), (568, 135), (576, 150), (562, 158), (554, 150), (542, 155), (532, 142)]
    draw_cel_shape(p, scar, QColor(148, 32, 46, 225),
                   shadow_polys=[[(536, 132), (558, 135), (552, 152), (532, 142)]],
                   shadow_color=QColor(92, 16, 28, 160), ink_color=(72, 14, 24, 190), w_min=0.7, w_max=1.4, tension=0.2)

    # Fierce ufotable crimson eye
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(250, 253, 255))
    p.drawPath(poly_path([(556, 171), (585, 166), (587, 179), (561, 181)]))
    p.setBrush(QColor(168, 188, 212, 140))
    p.drawPath(poly_path([(556, 171), (585, 166), (586, 172), (558, 175)]))
    ir_g = QRadialGradient(575, 174, 9.5)
    ir_g.setColorAt(0.0, QColor(42, 8, 14))
    ir_g.setColorAt(0.45, QColor(158, 24, 42))
    ir_g.setColorAt(0.85, QColor(224, 62, 76))
    ir_g.setColorAt(1.0, QColor(92, 12, 22))
    p.setBrush(ir_g)
    p.drawEllipse(QPointF(575.0, 174.0), 7.6, 7.2)
    p.setBrush(QColor(18, 6, 10))
    p.drawEllipse(QPointF(575.6, 174.0), 3.4, 3.6)
    p.setBrush(QColor(246, 254, 255))
    p.drawEllipse(QPointF(579.0, 170.8), 2.6, 2.4)
    p.setBrush(QColor(155, 244, 255, 225))
    p.drawEllipse(QPointF(571.5, 177.8), 1.6, 1.3)

    draw_tapered_ink(p, chain_from_polyline([(552, 172), (572, 164), (589, 166)]),
                     w_min=1.6, w_max=4.2, color=INK_SUMI, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(562, 181), (583, 180)]),
                     w_min=0.8, w_max=1.6, color=INK_SUMI, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(550, 159), (574, 157), (591, 161)]),
                     w_min=1.4, w_max=3.4, color=(26, 12, 18, 245), shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(578, 206), (590, 205), (596, 207)]),
                     w_min=1.0, w_max=2.1, color=(108, 46, 48, 235), shadow_dir=SHADOW_DIR)

    # Swinging Hanafuda earring trailing back with forward momentum!
    ear_pts = [(498, 194), (512, 194), (492, 234), (476, 234)]
    draw_cel_shape(p, ear_pts, QColor(246, 250, 255), ink_color=INK_SUMI, w_min=1.0, w_max=1.8, tension=0.08)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(218, 42, 48))
    p.drawEllipse(QPointF(496, 208), 5.0, 5.0)
    p.setBrush(QColor(34, 40, 56))
    p.drawPath(poly_path([(480, 229), (490, 219), (496, 227)]))

    # 5. ORGANIC SWEPT-BACK TANJIRO ANIME HAIR (varied sharp & curved locks swept back by velocity — NOT starfish!)
    hair_main = [
        (496, 174), (434, 184), (464, 156), (404, 148), (452, 124),
        (416, 98), (476, 102), (468, 68), (516, 86), (546, 66),
        (566, 92), (602, 86), (588, 118), (612, 128), (592, 152),
        (574, 136), (552, 134), (530, 146), (512, 168)
    ]
    hr_g = QLinearGradient(410, 68, 612, 180)
    hr_g.setColorAt(0.00, QColor(12, 8, 16))
    hr_g.setColorAt(0.55, QColor(58, 14, 24))
    hr_g.setColorAt(0.88, QColor(138, 36, 50))
    hr_g.setColorAt(1.00, QColor(208, 92, 106))
    draw_cel_shape(p, hair_main, hr_g,
                   shadow_polys=[[(404, 148), (476, 102), (512, 168), (434, 184)]],
                   shadow_color=QColor(10, 8, 18, 165),
                   rim_pts=[(546, 70), (598, 90), (610, 128), (592, 150)],
                   w_min=1.4, w_max=3.2, tension=0.22)
    for hline in [
        [(486, 106), (528, 96), (568, 106)],
        [(464, 132), (508, 118), (550, 122)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(hline, tension=0.35),
                         w_min=1.2, w_max=3.4, color=(204, 96, 116, 175), shadow_dir=SHADOW_DIR)

    # 6. WIDE HAORI SLEEVE + TWO-HANDED DIAMOND-WRAPPED NICHIRIN KATANA + BLADE ENERGY!
    sleeve_near = [(476, 260), (556, 286), (618, 342), (582, 392), (504, 376), (456, 328)]
    s_segs = chain_from_polyline(sleeve_near, tension=0.22, closed=True)
    s_path = path_from_segments(s_segs, closed=True)
    p.save()
    p.setClipPath(s_path)
    p.fillRect(QRectF(440, 245, 200, 160), QColor(16, 130, 96))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(12, 16, 24, 232))
    for r in range(0, 6):
        for c in range(0, 7):
            if (r + c) % 2 == 0:
                p.drawRect(QRectF(444 + c * 30, 248 + r * 30, 30, 30))
    p.setBrush(QColor(6, 18, 34, 145))
    p.drawPath(poly_path([(456, 328), (582, 392), (618, 358), (506, 338)]))
    p.restore()
    draw_tapered_ink(p, s_segs, w_min=1.6, w_max=3.4, color=INK_SUMI, shadow_dir=SHADOW_DIR)

    gx, gy = 626.0, 348.0
    ang = -0.50
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx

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
    draw_cel_shape(p, tsuba_pts, QColor(28, 32, 42), ink_color=(232, 194, 102, 245), w_min=1.2, w_max=2.2, tension=0.1)

    tip_x, tip_y = gx + dx * 465, gy + dy * 465
    mid_x, mid_y = gx + dx * 240 + nx * 12, gy + dy * 240 + ny * 12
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
                   rim_color=(240, 254, 255, 255), ink_color=(192, 246, 255, 245), w_min=1.0, w_max=2.5, tension=0.18)

    for h_off in (-16.0, -56.0):
        hx = gx + dx * h_off
        hy = gy + dy * h_off
        hand_pts = [
            (hx - dx * 12 + nx * 13, hy - dy * 12 + ny * 13),
            (hx + dx * 13 + nx * 13, hy + dy * 13 + ny * 13),
            (hx + dx * 14 - nx * 11, hy + dy * 14 - ny * 11),
            (hx - dx * 11 - nx * 11, hy - dy * 11 - ny * 11),
        ]
        draw_cel_shape(p, hand_pts, QColor(242, 204, 184),
                       shadow_polys=[[(hx - dx * 12 + nx * 13, hy - dy * 12 + ny * 13),
                                      (hx + dx * 13 + nx * 13, hy + dy * 13 + ny * 13),
                                      (hx + dx * 13 + nx * 2, hy + dy * 13 + ny * 2),
                                      (hx - dx * 12 + nx * 2, hy - dy * 12 + ny * 2)]],
                       shadow_color=QColor(168, 118, 108, 145),
                       ink_color=INK_SKIN, w_min=1.0, w_max=2.0, tension=0.25)
        for fi in (-5, 1, 7):
            fx = hx + dx * fi
            fy = hy + dy * fi
            draw_tapered_ink(p, chain_from_polyline([(fx + nx * 11, fy + ny * 11), (fx - nx * 9, fy - ny * 9)]),
                             w_min=0.7, w_max=1.3, color=INK_SKIN)

    p.end()
    return img

def build_satsuei_glow_and_vignette():
    glow = new_layer_image(W, H)
    pg = make_painter(glow)
    pg.setPen(Qt.PenStyle.NoPen)
    for gx, gy, gr, col in [
        (840, 385, 340, QColor(48, 214, 255, 128)),
        (1035, 180, 235, QColor(158, 248, 255, 138)),
        (630, 345, 195, QColor(82, 228, 255, 95)),
    ]:
        rg = QRadialGradient(gx, gy, gr)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        pg.setBrush(rg)
        pg.drawEllipse(QPointF(gx, gy), gr, gr)
    pg.end()

    vig = new_layer_image(W, H)
    pv = make_painter(vig)
    vg = QRadialGradient(W * 0.56, H * 0.46, W * 0.68)
    vg.setColorAt(0.00, QColor(0, 0, 0, 0))
    vg.setColorAt(0.62, QColor(2, 6, 16, 25))
    vg.setColorAt(1.00, QColor(2, 5, 14, 165))
    pv.fillRect(0, 0, W, H, vg)
    pv.end()
    return glow, vig

def run(args=None):
    print("[Track A Cycle A5] Building polished 8+/10 Demon Slayer Water Breathing Master in Krita 6.0.1...", flush=True)
    doc = KritaCinemaDoc(W, H, title="TrackA_DemonSlayer_Cycle5_8Plus")
    doc.add_qimage_layer("01_Sky_FullMoon", build_sky_and_moon(), blend="normal", opacity=255)
    bg, beams = build_bamboo_bijutsu()
    doc.add_qimage_layer("02_Bijutsu_Bamboo_Forest", bg, blend="normal", opacity=255)
    beam_node = doc.add_qimage_layer("03_Volumetric_Moonbeams", beams, blend="screen", opacity=228)
    doc.apply_gaussian_blur(beam_node, radius=14.0)
    doc.add_qimage_layer("04_VFX_Water_Behind", build_water_breathing(behind=True), blend="normal", opacity=252)
    doc.add_qimage_layer("05_Hero_Swordsman_3ToneCel", build_hero_swordsman_a5(), blend="normal", opacity=255)
    doc.add_qimage_layer("06_VFX_Water_Front", build_water_breathing(behind=False), blend="normal", opacity=255)
    glow, vig = build_satsuei_glow_and_vignette()
    glow_node = doc.add_qimage_layer("07_Satsuei_Cyan_Bloom", glow, blend="screen", opacity=235)
    doc.apply_gaussian_blur(glow_node, radius=24.0)
    doc.add_qimage_layer("08_Satsuei_Cinematic_Vignette", vig, blend="multiply", opacity=190)
    doc.add_film_grain_layer("09_Satsuei_35mm_Grain", strength=7.5, seed=405, opacity=56)

    out_dir = "/root/krita_studio/out"
    os.makedirs(out_dir, exist_ok=True)
    kra_path = os.path.join(out_dir, "track_a_cycle5.kra")
    png_path = os.path.join(out_dir, "track_a_cycle5.png")
    doc.save_and_export(kra_path, png_path)
    print("RENDERED_A5_OK", os.path.getsize(kra_path), os.path.getsize(png_path), flush=True)
    sys.stdout.flush()
    os._exit(0)
