import os, sys, math, random, argparse
import numpy as np
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QGuiApplication, QImage, QPainter, QPainterPath, QColor, QBrush, QPen,
    QLinearGradient, QRadialGradient
)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_compositor import (
    new_layer, make_painter, qimage_to_rgba_float, blur_rgba,
    composite_layers, save_rgb_png, chain_from_polyline, path_from_segments,
    eval_cubic_chain, draw_tapered_ink, draw_sumie_bristle_ribbon,
    poly_path, draw_smooth_poly
)

W, H = 1280, 720
TOTAL_FRAMES = 144
SHADOW_DIR = (-0.78, 0.62)
INK_DARK = (10, 14, 24, 248)

def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3

def ease_in_out_sine(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)

def paint_sky_moon(cam_x, cam_y):
    img = new_layer(W, H)
    p = make_painter(img)
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.0, QColor(4, 9, 22))
    grad.setColorAt(0.36, QColor(11, 25, 50))
    grad.setColorAt(0.70, QColor(20, 52, 78))
    grad.setColorAt(1.0, QColor(7, 16, 28))
    p.fillRect(0, 0, W, H, grad)

    rng = random.Random(17)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(110):
        sx = rng.uniform(0, W) - cam_x * 0.08
        sy = rng.uniform(0, H * 0.45) - cam_y * 0.08
        sr = rng.uniform(0.5, 1.7)
        p.setBrush(QColor(210, 240, 255, int(rng.uniform(40, 175))))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    mx, my = 965.0 - cam_x * 0.12, 152.0 - cam_y * 0.12
    for r, col in [
        (430, QColor(50, 145, 205, 30)),
        (265, QColor(100, 205, 245, 52)),
        (150, QColor(180, 240, 255, 96)),
        (92,  QColor(238, 253, 255, 165)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    mg = QRadialGradient(mx - 14, my - 12, 76)
    mg.setColorAt(0.0, QColor(252, 255, 255))
    mg.setColorAt(0.75, QColor(225, 246, 255))
    mg.setColorAt(1.0, QColor(178, 224, 246))
    p.setBrush(mg)
    p.drawEllipse(QPointF(mx, my), 68, 68)
    p.setBrush(QColor(152, 198, 224, 65))
    for cx, cy, cr in [(-18, -14, 15), (16, -22, 11), (10, 14, 19), (-24, 20, 12)]:
        p.drawEllipse(QPointF(mx + cx, my + cy), cr, cr * 0.85)
    p.end()
    return img

def paint_bamboo_and_beams(t_sec, cam_x, cam_y):
    bg = new_layer(W, H)
    pb = make_painter(bg)
    beams = new_layer(W, H)
    pm = make_painter(beams)

    pm.setPen(Qt.PenStyle.NoPen)
    for bx, bw, ba in [(880, 180, 34), (620, 220, 28), (340, 175, 22)]:
        drift = math.sin(t_sec * 0.6 + bx * 0.01) * 18.0
        pts = [(bx + drift - cam_x * 0.2, -20), (bx + bw + drift - cam_x * 0.2, -20),
               (bx - 260 + bw + drift - cam_x * 0.2, H + 40), (bx - 260 + drift - cam_x * 0.2, H + 40)]
        g = QLinearGradient(bx, 0, bx - 220, H)
        g.setColorAt(0.0, QColor(175, 238, 255, ba))
        g.setColorAt(0.65, QColor(115, 205, 242, int(ba * 0.45)))
        g.setColorAt(1.0, QColor(75, 165, 210, 0))
        pm.setBrush(g)
        pm.drawPath(poly_path(pts))
    pm.end()

    rng = random.Random(303)
    pb.setPen(Qt.PenStyle.NoPen)
    stalks = [
        (85, 24, 0.35), (175, 18, 0.25), (270, 28, 0.42), (430, 16, 0.22),
        (560, 14, 0.20), (760, 15, 0.22), (890, 22, 0.34), (1045, 26, 0.40),
        (1175, 32, 0.48), (1245, 20, 0.30)
    ]
    for sx, sw, depth in stalks:
        sway = math.sin(t_sec * 1.45 + sx * 0.02) * (10.0 * depth)
        bx = sx - cam_x * depth
        col_dark = QColor(8 + int(12 * (1 - depth)), 26 + int(22 * (1 - depth)), 42 + int(25 * (1 - depth)), 235)
        col_rim = QColor(95, 208, 238, int(115 * depth + 45))
        seg_h = 115
        for k in range(7):
            y0 = H + 20 - k * seg_h
            y1 = y0 - seg_h + 4
            x0 = bx + sway * (k / 6.0) ** 1.4
            x1 = bx + sway * ((k + 1) / 6.0) ** 1.4
            st_g = QLinearGradient(x0 - sw * 0.5, y0, x0 + sw * 0.5, y0)
            st_g.setColorAt(0.0, col_dark)
            st_g.setColorAt(0.75, col_dark.lighter(128))
            st_g.setColorAt(1.0, col_rim)
            pb.setBrush(st_g)
            pb.drawPath(poly_path([(x0 - sw * 0.5, y0), (x0 + sw * 0.5, y0),
                                   (x1 + sw * 0.46, y1), (x1 - sw * 0.46, y1)]))
            pb.setBrush(QColor(135, 225, 245, 80))
            pb.drawRoundedRect(QRectF(x1 - sw * 0.54, y1 - 2.5, sw * 1.08, 4.5), 2, 2)

            if k >= 3 and (k + int(sx)) % 2 == 0:
                for side in (-1, 1):
                    for li in range(3):
                        ang = side * (0.45 + li * 0.32) + math.sin(t_sec * 2.4 + sx + li) * 0.08
                        llen = rng.uniform(34, 62) * (0.7 + 0.5 * depth)
                        lx0, ly0 = x1 + side * sw * 0.45, y1
                        lx2 = lx0 + math.cos(ang) * llen * side
                        ly2 = ly0 + math.sin(abs(ang)) * llen * 0.55 + 12
                        mx_l = (lx0 + lx2) * 0.5
                        my_l = (ly0 + ly2) * 0.5 - 8
                        leaf = QPainterPath()
                        leaf.moveTo(lx0, ly0)
                        leaf.quadTo(mx_l, my_l - 4, lx2, ly2)
                        leaf.quadTo(mx_l, my_l + 5, lx0, ly0)
                        pb.setBrush(QColor(16, 48, 66, 215))
                        pb.drawPath(leaf)

    floor_g = QLinearGradient(0, 560, 0, H)
    floor_g.setColorAt(0.0, QColor(12, 34, 52, 0))
    floor_g.setColorAt(0.35, QColor(12, 30, 48, 210))
    floor_g.setColorAt(1.0, QColor(5, 12, 24, 255))
    pb.fillRect(0, 560, W, 160, floor_g)
    pb.end()
    return bg, beams

def paint_hokusai_wave(frame_idx, t_sec, behind=True, cam_x=0.0, cam_y=0.0):
    img = new_layer(W, H)
    p = make_painter(img)
    surge = ease_out_cubic((frame_idx - 16.0) / 48.0)
    if surge <= 0.01:
        p.end()
        return img

    phase = t_sec * 4.5
    boil_seed = frame_idx // 2

    if behind:
        # Massive curling Hokusai Water Breathing wave behind the swordsman
        pts = [
            (40 - cam_x, 650 - cam_y),
            (215 - cam_x, 515 + math.sin(phase) * 14 - cam_y),
            (435 - cam_x, 380 + math.cos(phase * 1.1) * 16 - cam_y),
            (695 - cam_x, 265 + math.sin(phase * 0.9) * 18 - cam_y),
            (960 - cam_x, 245 + math.cos(phase) * 15 - cam_y),
            (1195 - cam_x, 355 + math.sin(phase * 1.2) * 16 - cam_y),
        ]
        n_active = max(2, int(2 + surge * (len(pts) - 2)))
        segs = chain_from_polyline(pts[:n_active], tension=0.42)
        draw_sumie_bristle_ribbon(p, segs, width_start=115 * surge, width_end=42 * surge,
                                  color=(10, 46, 98, 225), bristles=11, seed=11 + boil_seed)
        draw_sumie_bristle_ribbon(p, segs, width_start=72 * surge, width_end=24 * surge,
                                  color=(34, 148, 214, 230), bristles=9, seed=23 + boil_seed)
        draw_sumie_bristle_ribbon(p, segs, width_start=28 * surge, width_end=9 * surge,
                                  color=(198, 248, 255, 238), bristles=6, seed=37 + boil_seed)
    else:
        f_surge = ease_out_cubic((frame_idx - 30.0) / 38.0)
        if f_surge <= 0.01:
            p.end()
            return img
        adv = (frame_idx - 30.0) * 3.0
        pts = [
            (120 + adv * 0.20 - cam_x, 675 - cam_y),
            (385 + adv * 0.30 - cam_x, 608 + math.sin(phase + 1.0) * 12 - cam_y),
            (665 + adv * 0.42 - cam_x, 478 + math.cos(phase) * 16 - cam_y),
            (920 + adv * 0.52 - cam_x, 310 + math.sin(phase * 1.2) * 14 - cam_y),
            (1130 + adv * 0.55 - cam_x, 210 + math.cos(phase * 0.8) * 12 - cam_y),
        ]
        segs = chain_from_polyline(pts, tension=0.42)
        # 1. Thick dark sumi-e calligraphy silhouette UNDERNEATH
        draw_sumie_bristle_ribbon(p, segs, width_start=132 * f_surge, width_end=50 * f_surge,
                                  color=(8, 18, 38, 240), bristles=10, seed=5 + boil_seed)
        # 2. Prussian blue & turquoise Hokusai body
        draw_sumie_bristle_ribbon(p, segs, width_start=112 * f_surge, width_end=38 * f_surge,
                                  color=(16, 92, 176, 242), bristles=11, seed=19 + boil_seed)
        draw_sumie_bristle_ribbon(p, segs, width_start=72 * f_surge, width_end=24 * f_surge,
                                  color=(64, 202, 246, 245), bristles=8, seed=31 + boil_seed)
        # 3. White inner foam ribbon
        draw_sumie_bristle_ribbon(p, segs, width_start=26 * f_surge, width_end=10 * f_surge,
                                  color=(236, 252, 255, 245), bristles=5, seed=41 + boil_seed)

        # 4. Lush tangential Hokusai foam plumes & curling claws (dark ink UNDER white fill!)
        e_pts, e_tangs, _, _ = eval_cubic_chain(segs, samples_per_seg=10)
        for idx in range(3, len(e_pts) - 2, 4):
            fx, fy = e_pts[idx]
            tx, ty = e_tangs[idx]
            nx, ny = -ty, tx
            claw_len = (34.0 + 22.0 * math.sin(idx + phase)) * f_surge
            claw_pts = [
                (fx + nx * 24, fy + ny * 24),
                (fx + nx * (36 + claw_len * 0.45) + tx * claw_len * 0.55,
                 fy + ny * (36 + claw_len * 0.45) + ty * claw_len * 0.55),
                (fx + nx * (22 + claw_len * 0.85) + tx * claw_len * 1.15,
                 fy + ny * (22 + claw_len * 0.85) + ty * claw_len * 1.15),
            ]
            cseg = chain_from_polyline(claw_pts, tension=0.42)
            draw_tapered_ink(p, cseg, w_min=6.5, w_max=16.5, color=(10, 28, 58, 235), shadow_dir=SHADOW_DIR)
            draw_tapered_ink(p, cseg, w_min=3.5, w_max=11.5, color=(244, 253, 255, 252), shadow_dir=SHADOW_DIR)

        # 5. Flying cyan/white water droplets & mist sparkles on 1s
        rng = random.Random(500 + frame_idx)
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(int(65 * f_surge)):
            dx = rng.uniform(240, 1240)
            dy = rng.uniform(110, 640)
            dr = rng.uniform(2.0, 6.8)
            p.setBrush(QColor(225, 250, 255, int(rng.uniform(140, 248))))
            p.drawEllipse(QPointF(dx, dy), dr * 1.4, dr * 0.85)
    p.end()
    return img

def paint_swordsman(frame_idx, cam_x, cam_y):
    # Authentic anime sakuga 2s cadence with structured flared ichimatsu haori & proper legs/kyahan!
    f2 = (frame_idx // 2) * 2
    img = new_layer(W, H)
    p = make_painter(img)

    if f2 < 36:
        coil = ease_in_out_sine(f2 / 35.0)
        dash_x = -26.0 * coil
        dash_y = 14.0 * coil
        slash_ang = -0.32 - 0.28 * coil
    elif f2 <= 74:
        p_slash = ease_out_cubic((f2 - 36.0) / 36.0)
        dash_x = -26.0 + 142.0 * p_slash
        dash_y = 14.0 - 22.0 * p_slash
        slash_ang = -0.60 + 1.55 * p_slash
    else:
        p_hold = ease_out_cubic((f2 - 74.0) / 68.0)
        dash_x = 116.0 + 16.0 * p_hold
        dash_y = -8.0 + 6.0 * p_hold
        slash_ang = 0.95 + 0.14 * p_hold

    f_lag = max(0, f2 - 6)
    lag = math.sin(f_lag * 0.26) * 14.0 + (26.0 if f2 > 42 else 0.0)
    ox = 445.0 + dash_x - cam_x
    oy = 365.0 + dash_y - cam_y
    boil_seed = f2 // 3

    # 1. STRUCTURED FLARED ICHIMATSU HAORI COAT TAIL (sharp angular anime fabric folds, NOT a beanbag!)
    haori_pts = [
        (ox - 10, oy - 48), (ox - 68 - lag * 0.4, oy - 22),
        (ox - 148 - lag * 0.9, oy + 12 + math.sin(f_lag * 0.3) * 10),
        (ox - 196 - lag * 1.25, oy + 92 + math.cos(f_lag * 0.25) * 12),
        (ox - 118 - lag * 0.8, oy + 114),
        (ox - 46 - lag * 0.4, oy + 102),
        (ox + 16, oy + 68), (ox + 18, oy - 30)
    ]
    haori_segs = chain_from_polyline(haori_pts, tension=0.22, closed=True)
    haori_path = path_from_segments(haori_segs, closed=True)
    p.save()
    p.setClipPath(haori_path)
    # Emerald teal base
    hb_g = QLinearGradient(ox - 195, oy - 30, ox + 20, oy + 110)
    hb_g.setColorAt(0.0, QColor(14, 122, 92))
    hb_g.setColorAt(0.65, QColor(10, 84, 66))
    hb_g.setColorAt(1.0, QColor(8, 36, 40))
    p.fillRect(QRectF(ox - 240, oy - 70, 300, 220), hb_g)
    # Crisp ichimatsu black checkerboard tiles clipped cleanly inside haori!
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(12, 16, 24, 225))
    tile = 26
    for r in range(-2, 7):
        for c in range(-8, 2):
            if (r + c) % 2 == 0:
                tx = ox + c * tile - lag * (0.25 + 0.08 * max(0, r))
                ty = oy + r * tile
                p.drawRect(QRectF(tx, ty, tile, tile))
    p.restore()
    draw_tapered_ink(p, haori_segs, w_min=1.6, w_max=3.4, color=INK_DARK,
                     shadow_dir=SHADOW_DIR, boil_seed=boil_seed, boil_amp=0.5)

    # 2. DEEP 40-DEG LUNGE LEGS (dark hakama + white kyahan leg wraps + zori sandals!)
    # Back leg
    back_thigh = [(ox - 14, oy + 70), (ox - 66, oy + 135), (ox - 42, oy + 152), (ox + 18, oy + 88)]
    draw_smooth_poly(p, back_thigh, QColor(18, 22, 34), outline_color=INK_DARK, w_min=1.4, w_max=2.8, tension=0.25)
    back_shin = [(ox - 62, oy + 134), (ox - 118, oy + 204), (ox - 94, oy + 218), (ox - 42, oy + 148)]
    draw_smooth_poly(p, back_shin, QColor(224, 238, 246), outline_color=INK_DARK, w_min=1.2, w_max=2.4, tension=0.2)
    # Back sandal
    draw_smooth_poly(p, [(ox - 126, oy + 208), (ox - 88, oy + 214), (ox - 90, oy + 228), (ox - 134, oy + 222)],
                     QColor(34, 24, 22), outline_color=INK_DARK, w_min=1.1, w_max=2.0, tension=0.2)

    # Front leg (bent knee lunge)
    front_thigh = [(ox + 10, oy + 68), (ox + 92, oy + 116), (ox + 78, oy + 146), (ox - 12, oy + 96)]
    fl_g = QLinearGradient(ox - 10, oy + 70, ox + 92, oy + 145)
    fl_g.setColorAt(0.0, QColor(20, 24, 38))
    fl_g.setColorAt(0.85, QColor(36, 52, 74))
    fl_g.setColorAt(1.0, QColor(115, 224, 250))
    draw_smooth_poly(p, front_thigh, fl_g, outline_color=INK_DARK, w_min=1.5, w_max=3.0, tension=0.25)
    front_shin = [(ox + 88, oy + 122), (ox + 108, oy + 212), (ox + 80, oy + 216), (ox + 64, oy + 136)]
    draw_smooth_poly(p, front_shin, QColor(232, 244, 252), outline_color=INK_DARK, w_min=1.2, w_max=2.4, tension=0.2)
    # Kyahan horizontal wrap lines on front shin
    for wy in (148, 168, 188):
        draw_tapered_ink(p, chain_from_polyline([(ox + 68, oy + wy), (ox + 98, oy + wy - 4)]),
                         w_min=0.9, w_max=1.7, color=(42, 54, 72, 200))
    # Front sandal
    draw_smooth_poly(p, [(ox + 76, oy + 214), (ox + 128, oy + 214), (ox + 132, oy + 228), (ox + 74, oy + 228)],
                     QColor(34, 24, 22), outline_color=INK_DARK, w_min=1.1, w_max=2.0, tension=0.2)

    # 3. TORSO (Demon Slayer Corps gakuran uniform + gold buttons + white belt)
    torso = [(ox - 24, oy - 48), (ox + 44, oy - 36), (ox + 34, oy + 76), (ox - 26, oy + 80)]
    t_g = QLinearGradient(ox - 24, oy - 40, ox + 44, oy + 76)
    t_g.setColorAt(0.0, QColor(16, 20, 32))
    t_g.setColorAt(0.75, QColor(30, 40, 58))
    t_g.setColorAt(1.0, QColor(108, 218, 248))
    draw_smooth_poly(p, torso, t_g, outline_color=INK_DARK, w_min=1.5, w_max=3.0, tension=0.22)
    # White corps belt
    draw_smooth_poly(p, [(ox - 26, oy + 60), (ox + 36, oy + 56), (ox + 36, oy + 72), (ox - 26, oy + 76)],
                     QColor(230, 242, 250), outline_color=INK_DARK, w_min=1.1, w_max=2.2, tension=0.2)

    # 4. HEROIC ANIME HEAD + FOREHEAD SCAR + CRIMSON EYE + HANAFUDA EARRING + JAGGED HAIR
    hx, hy = ox + 34, oy - 86
    head = [
        (hx - 24, hy - 28), (hx + 18, hy - 32), (hx + 34, hy - 6),
        (hx + 28, hy + 24), (hx + 6, hy + 36), (hx - 20, hy + 24), (hx - 28, hy - 4)
    ]
    hd_g = QLinearGradient(hx - 24, hy - 20, hx + 34, hy + 24)
    hd_g.setColorAt(0.0, QColor(182, 146, 134))
    hd_g.setColorAt(0.65, QColor(238, 204, 186))
    hd_g.setColorAt(1.0, QColor(218, 246, 255))
    draw_smooth_poly(p, head, hd_g, outline_color=INK_DARK, w_min=1.2, w_max=2.4)

    draw_smooth_poly(p, [(hx - 8, hy - 24), (hx + 10, hy - 22), (hx + 6, hy - 10), (hx - 10, hy - 14)],
                     QColor(148, 36, 48, 210))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(250, 252, 255))
    p.drawPolygon(poly_path([(hx + 6, hy - 4), (hx + 24, hy - 7), (hx + 22, hy + 3), (hx + 8, hy + 3)]).toFillPolygon())
    p.setBrush(QColor(156, 24, 38))
    p.drawEllipse(QPointF(hx + 17, hy - 2), 4.2, 4.4)
    p.setBrush(QColor(255, 255, 255))
    p.drawEllipse(QPointF(hx + 19, hy - 4), 1.6, 1.6)
    draw_tapered_ink(p, chain_from_polyline([(hx + 4, hy - 11), (hx + 18, hy - 8), (hx + 27, hy - 11)]),
                     w_min=1.4, w_max=3.2, color=INK_DARK)

    ex, ey = hx - 14, hy + 22
    draw_smooth_poly(p, [(ex, ey), (ex + 10, ey - 2), (ex + 4 - lag * 0.25, ey + 24),
                         (ex - 6 - lag * 0.25, ey + 26)],
                     QColor(246, 248, 252), outline_color=INK_DARK, w_min=0.8, w_max=1.5, tension=0.15)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(210, 42, 48))
    p.drawEllipse(QPointF(ex + 2 - lag * 0.12, ey + 9), 3.4, 3.4)

    hair_pts = [
        (hx - 26, hy + 8), (hx - 58 - lag * 0.5, hy - 10), (hx - 34, hy - 18),
        (hx - 60 - lag * 0.6, hy - 36), (hx - 24, hy - 38), (hx - 36 - lag * 0.4, hy - 60),
        (hx - 4, hy - 46), (hx + 14, hy - 60), (hx + 22, hy - 38), (hx + 40, hy - 34),
        (hx + 28, hy - 16), (hx + 16, hy - 22), (hx - 6, hy - 20), (hx - 18, hy - 2)
    ]
    hr_g = QLinearGradient(hx - 54, hy - 58, hx + 40, hy + 8)
    hr_g.setColorAt(0.0, QColor(14, 10, 18))
    hr_g.setColorAt(0.65, QColor(72, 18, 28))
    hr_g.setColorAt(1.0, QColor(156, 54, 66))
    draw_smooth_poly(p, hair_pts, hr_g, outline_color=INK_DARK, w_min=1.3, w_max=2.8, tension=0.2)

    # 5. WIDE HAORI SLEEVE + DOUBLE-HANDED KATANA GRIP & SWEEPING BLADE (100% unobstructed!)
    grip_x = ox + 62 + math.cos(slash_ang) * 24
    grip_y = oy - 4 + math.sin(slash_ang) * 28
    sleeve_pts = [(ox + 12, oy - 36), (grip_x + 8, grip_y - 12), (grip_x - 2, grip_y + 18), (ox - 4, oy + 14)]
    draw_smooth_poly(p, sleeve_pts, QColor(14, 114, 88), outline_color=INK_DARK, w_min=1.4, w_max=2.8, tension=0.22)

    bx_dir = math.cos(slash_ang - 0.65)
    by_dir = math.sin(slash_ang - 0.65)
    hilt_tail = (grip_x - bx_dir * 42, grip_y - by_dir * 42)
    blade_tip = (grip_x + bx_dir * 335, grip_y + by_dir * 335)
    blade_mid = (grip_x + bx_dir * 170 - by_dir * 12, grip_y + by_dir * 170 + bx_dir * 12)

    p.setPen(QPen(QColor(18, 22, 32), 9.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(*hilt_tail), QPointF(grip_x, grip_y))
    blade_poly = [
        (grip_x - by_dir * 5.2, grip_y + bx_dir * 5.2),
        (blade_mid[0] - by_dir * 4.6, blade_mid[1] + bx_dir * 4.6),
        blade_tip,
        (blade_mid[0] + by_dir * 3.6, blade_mid[1] - bx_dir * 3.6),
        (grip_x + by_dir * 4.6, grip_y - bx_dir * 4.6),
    ]
    bl_g = QLinearGradient(grip_x, grip_y, blade_tip[0], blade_tip[1])
    bl_g.setColorAt(0.0, QColor(18, 26, 38))
    bl_g.setColorAt(0.6, QColor(42, 76, 108))
    bl_g.setColorAt(1.0, QColor(232, 253, 255))
    draw_smooth_poly(p, blade_poly, bl_g, outline_color=(215, 250, 255, 245), w_min=1.0, w_max=2.3, tension=0.2)

    p.setPen(QPen(QColor(*INK_DARK), 1.6))
    p.setBrush(QColor(232, 196, 178))
    p.drawEllipse(QPointF(grip_x - bx_dir * 10, grip_y - by_dir * 10), 9.5, 8.5)
    p.drawEllipse(QPointF(grip_x - bx_dir * 26, grip_y - by_dir * 26), 8.5, 8.0)

    p.end()
    return img

def render_impact_frame(frame_idx):
    invert = (frame_idx % 2 == 1)
    img = new_layer(W, H)
    p = make_painter(img)
    bg_col = QColor(246, 252, 255) if invert else QColor(6, 10, 18)
    fg_col = QColor(6, 10, 18) if invert else QColor(246, 252, 255)
    acc_col = QColor(0, 224, 255)
    p.fillRect(0, 0, W, H, bg_col)

    cx, cy = 720.0, 340.0
    rng = random.Random(990 + frame_idx)
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(64):
        ang = (i / 64.0) * 2.0 * math.pi + rng.uniform(-0.02, 0.02)
        r0 = rng.uniform(95, 240)
        r1 = 950.0
        w_ang = rng.uniform(0.008, 0.026)
        tri = poly_path([
            (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
            (cx + math.cos(ang - w_ang) * r1, cy + math.sin(ang - w_ang) * r1),
            (cx + math.cos(ang + w_ang) * r1, cy + math.sin(ang + w_ang) * r1),
        ])
        p.setBrush(acc_col if i % 5 == 0 else fg_col)
        p.drawPath(tri)

    slash = poly_path([(80, 650), (1240, 80), (1280, 155), (140, 710)])
    p.setBrush(acc_col if invert else QColor(255, 255, 255))
    p.drawPath(slash)
    p.end()
    arr = qimage_to_rgba_float(img)
    return (np.clip(arr[..., :3], 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)

def render_frame(frame_idx, out_path):
    if frame_idx in (72, 73):
        save_rgb_png(render_impact_frame(frame_idx), out_path)
        return

    t_sec = frame_idx / 24.0
    cam_x = 18.0 * (frame_idx / float(TOTAL_FRAMES))
    cam_y = -8.0 * (frame_idx / float(TOTAL_FRAMES))
    if 74 <= frame_idx <= 88:
        decay = math.exp(-(frame_idx - 74) * 0.28)
        cam_x += math.sin((frame_idx - 74) * 2.7) * 18.0 * decay
        cam_y += math.cos((frame_idx - 74) * 3.1) * 14.0 * decay

    sky = qimage_to_rgba_float(paint_sky_moon(cam_x, cam_y))
    bg, beams = paint_bamboo_and_beams(t_sec, cam_x, cam_y)
    bg_a = qimage_to_rgba_float(bg)
    beams_a = blur_rgba(qimage_to_rgba_float(beams), sigma=10.0)
    w_back = qimage_to_rgba_float(paint_hokusai_wave(frame_idx, t_sec, behind=True, cam_x=cam_x, cam_y=cam_y))
    hero = qimage_to_rgba_float(paint_swordsman(frame_idx, cam_x, cam_y))
    w_front = qimage_to_rgba_float(paint_hokusai_wave(frame_idx, t_sec, behind=False, cam_x=cam_x, cam_y=cam_y))
    bloom = blur_rgba(w_front, sigma=16.0)

    rgb = composite_layers([
        (sky, "normal", 1.0),
        (bg_a, "normal", 1.0),
        (beams_a, "screen", 0.78),
        (w_back, "normal", 0.96),
        (hero, "normal", 1.0),
        (w_front, "normal", 1.0),
        (bloom, "screen", 0.48),
    ], grain_strength=0.022, grain_seed=1000 + frame_idx)
    save_rgb_png(rgb, out_path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=8)
    ap.add_argument("--out-dir", type=str, default="frames_a")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    app = QGuiApplication([])
    for f in range(args.shard, TOTAL_FRAMES, args.num_shards):
        out_p = os.path.join(args.out_dir, f"frame_{f:04d}.png")
        render_frame(f, out_p)
        if f % 8 == args.shard:
            print(f"[Track A v2 Shard {args.shard}] Rendered frame {f:04d}/{TOTAL_FRAMES}", flush=True)

if __name__ == "__main__":
    main()
