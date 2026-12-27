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
INK_BLUE = (18, 42, 72, 220)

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
        (420, QColor(50, 145, 205, 28)),
        (260, QColor(100, 205, 245, 48)),
        (150, QColor(180, 240, 255, 92)),
        (92,  QColor(238, 253, 255, 160)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    # Full cratered moon disc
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

    # Volumetric diagonal moonbeams drifting gently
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

    # Moonlit bamboo forest stalks swaying in the night wind (zero V-stick artifacts!)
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
            # Bamboo node ring
            pb.setBrush(QColor(135, 225, 245, 80))
            pb.drawRoundedRect(QRectF(x1 - sw * 0.54, y1 - 2.5, sw * 1.08, 4.5), 2, 2)

            # Organic curved lanceolate bamboo leaf clusters (smooth Bezier blades, zero V-sticks!)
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

    # Moonlit misty forest floor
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
    # Wave erupts starting frame 24, peaks frames 68..88, cascades through 143
    surge = ease_out_cubic((frame_idx - 18.0) / 52.0)
    if surge <= 0.01:
        p.end()
        return img

    phase = t_sec * 4.2
    boil_seed = frame_idx // 2

    if behind:
        # Sweeping background wave ribbon curling behind the swordsman's shoulders
        base_pts = [
            (90 - cam_x, 620 - cam_y),
            (250 - cam_x, 515 + math.sin(phase) * 14 - cam_y),
            (465 - cam_x, 420 + math.cos(phase * 1.1) * 16 - cam_y),
            (695 - cam_x, 315 + math.sin(phase * 0.9) * 18 - cam_y),
            (935 - cam_x, 275 + math.cos(phase) * 14 - cam_y),
            (1165 - cam_x, 365 + math.sin(phase * 1.2) * 16 - cam_y),
        ]
        n_active = max(2, int(2 + surge * (len(base_pts) - 2)))
        pts = base_pts[:n_active]
        segs = chain_from_polyline(pts, tension=0.4)
        # Deep Prussian blue ukiyo-e water body
        draw_sumie_bristle_ribbon(p, segs, width_start=72 * surge, width_end=26 * surge,
                                  color=(14, 72, 138, 225), bristles=9, seed=11 + boil_seed)
        draw_sumie_bristle_ribbon(p, segs, width_start=44 * surge, width_end=16 * surge,
                                  color=(42, 158, 218, 230), bristles=7, seed=23 + boil_seed)
        draw_sumie_bristle_ribbon(p, segs, width_start=18 * surge, width_end=6 * surge,
                                  color=(188, 245, 255, 235), bristles=5, seed=37 + boil_seed)
    else:
        # Foreground crashing Water Breathing arc sweeping across the katana blade tip!
        # Starts around frame 38 and rushes across the lower-right & upper-right
        f_surge = ease_out_cubic((frame_idx - 34.0) / 40.0)
        if f_surge <= 0.01:
            p.end()
            return img
        adv = (frame_idx - 34.0) * 3.4
        pts = [
            (180 + adv * 0.25 - cam_x, 650 - cam_y),
            (420 + adv * 0.35 - cam_x, 595 + math.sin(phase + 1.0) * 12 - cam_y),
            (670 + adv * 0.45 - cam_x, 470 + math.cos(phase) * 16 - cam_y),
            (890 + adv * 0.55 - cam_x, 305 + math.sin(phase * 1.2) * 14 - cam_y),
            (1080 + adv * 0.60 - cam_x, 220 + math.cos(phase * 0.8) * 12 - cam_y),
        ]
        segs = chain_from_polyline(pts, tension=0.42)
        # 1. Outer sumi-e dark ink UNDERNEATH the water ribbon (Track A3 polish fix!)
        draw_sumie_bristle_ribbon(p, segs, width_start=88 * f_surge, width_end=34 * f_surge,
                                  color=(8, 18, 36, 235), bristles=8, seed=5 + boil_seed)
        # 2. Mid Hokusai cobalt & turquoise body
        draw_sumie_bristle_ribbon(p, segs, width_start=74 * f_surge, width_end=26 * f_surge,
                                  color=(18, 96, 178, 240), bristles=9, seed=19 + boil_seed)
        draw_sumie_bristle_ribbon(p, segs, width_start=48 * f_surge, width_end=18 * f_surge,
                                  color=(68, 198, 242, 242), bristles=7, seed=31 + boil_seed)

        # 3. Tangential Hokusai white foam crests — dark ink outline drawn UNDERNEATH white fill!
        e_pts, e_tangs, _, _ = eval_cubic_chain(segs, samples_per_seg=10)
        for idx in range(4, len(e_pts) - 2, 5):
            fx, fy = e_pts[idx]
            tx, ty = e_tangs[idx]
            nx, ny = -ty, tx
            claw_len = (24.0 + 18.0 * math.sin(idx + phase)) * f_surge
            claw_pts = [
                (fx + nx * 16, fy + ny * 16),
                (fx + nx * (22 + claw_len * 0.45) + tx * claw_len * 0.55,
                 fy + ny * (22 + claw_len * 0.45) + ty * claw_len * 0.55),
                (fx + nx * (14 + claw_len * 0.75) + tx * claw_len * 1.1,
                 fy + ny * (14 + claw_len * 0.75) + ty * claw_len * 1.1),
            ]
            cseg = chain_from_polyline(claw_pts, tension=0.4)
            # Dark sumi-e outer border FIRST (wider)
            draw_tapered_ink(p, cseg, w_min=5.5, w_max=13.5, color=(12, 32, 62, 230), shadow_dir=SHADOW_DIR)
            # Crisp white foam fill ON TOP (slightly narrower -> clean outer ink outline!)
            draw_tapered_ink(p, cseg, w_min=3.0, w_max=9.5, color=(240, 252, 255, 250), shadow_dir=SHADOW_DIR)

        # 4. Flying cyan/white water droplets & mist sparkles on 1s
        rng = random.Random(500 + frame_idx)
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(int(48 * f_surge)):
            dx = rng.uniform(300, 1220)
            dy = rng.uniform(130, 620)
            dr = rng.uniform(1.8, 6.2)
            p.setBrush(QColor(225, 250, 255, int(rng.uniform(130, 245))))
            p.drawEllipse(QPointF(dx, dy), dr * 1.35, dr * 0.85)
    p.end()
    return img

def paint_swordsman(frame_idx, cam_x, cam_y):
    # Animate character on 2s (authentic anime sakuga cadence!)
    f2 = (frame_idx // 2) * 2
    img = new_layer(W, H)
    p = make_painter(img)

    # Lunge progression: coiled (0..35) -> explosive forward dash (36..72) -> dramatic follow-through (74..143)
    if f2 < 36:
        coil = ease_in_out_sine(f2 / 35.0)
        dash_x = -22.0 * coil
        dash_y = 14.0 * coil
        slash_ang = -0.35 - 0.25 * coil
    elif f2 <= 74:
        p_slash = ease_out_cubic((f2 - 36.0) / 36.0)
        dash_x = -22.0 + 135.0 * p_slash
        dash_y = 14.0 - 20.0 * p_slash
        slash_ang = -0.60 + 1.55 * p_slash
    else:
        p_hold = ease_out_cubic((f2 - 74.0) / 68.0)
        dash_x = 113.0 + 16.0 * p_hold
        dash_y = -6.0 + 6.0 * p_hold
        slash_ang = 0.95 + 0.14 * p_hold

    # Overlapping drag on haori & hair (4-frame lag!)
    f_lag = max(0, f2 - 6)
    lag_wave = math.sin(f_lag * 0.24) * 14.0 + (22.0 if f2 > 42 else 0.0)
    ox = 445.0 + dash_x - cam_x
    oy = 365.0 + dash_y - cam_y
    boil_seed = f2 // 3

    # 1. Trailing checkered green-and-black haori (back wing billowing dynamically!)
    haori_back = [
        (ox - 18, oy - 38), (ox - 115 - lag_wave, oy - 12),
        (ox - 172 - lag_wave * 1.4, oy + 58 + math.sin(f_lag * 0.3) * 12),
        (ox - 132 - lag_wave, oy + 122), (ox - 28, oy + 92), (ox + 18, oy + 42)
    ]
    hb_grad = QLinearGradient(ox - 170, oy - 20, ox + 20, oy + 120)
    hb_grad.setColorAt(0.0, QColor(14, 92, 74))
    hb_grad.setColorAt(0.6, QColor(10, 56, 48))
    hb_grad.setColorAt(1.0, QColor(8, 24, 30))
    draw_smooth_poly(p, haori_back, hb_grad, outline_color=INK_DARK, w_min=1.6, w_max=3.4,
                     shadow_dir=SHADOW_DIR, boil_seed=boil_seed, boil_amp=0.6)

    # Checkered haori pattern accents
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(10, 14, 22, 185))
    for cx, cy in [(-72, 18), (-118, 42), (-92, 78), (-46, 56)]:
        p.drawPolygon(poly_path([
            (ox + cx - lag_wave * 0.6, oy + cy),
            (ox + cx + 22 - lag_wave * 0.6, oy + cy - 6),
            (ox + cx + 18 - lag_wave * 0.6, oy + cy + 18),
            (ox + cx - 4 - lag_wave * 0.6, oy + cy + 24),
        ]).toFillPolygon())

    # 2. Deep 40-deg lunge legs (hakama trousers + white kyahan wraps)
    back_leg = [
        (ox - 12, oy + 76), (ox - 68, oy + 146), (ox - 126, oy + 215),
        (ox - 92, oy + 228), (ox - 34, oy + 165), (ox + 22, oy + 92)
    ]
    draw_smooth_poly(p, back_leg, QColor(16, 20, 32), outline_color=INK_DARK, w_min=1.5, w_max=3.0)

    front_leg = [
        (ox + 10, oy + 72), (ox + 88, oy + 128), (ox + 114, oy + 218),
        (ox + 78, oy + 224), (ox + 56, oy + 148), (ox - 16, oy + 98)
    ]
    fl_g = QLinearGradient(ox - 10, oy + 75, ox + 114, oy + 218)
    fl_g.setColorAt(0.0, QColor(20, 24, 38))
    fl_g.setColorAt(0.82, QColor(34, 46, 68))
    fl_g.setColorAt(1.0, QColor(108, 218, 248))  # cyan moonlit rim
    draw_smooth_poly(p, front_leg, fl_g, outline_color=INK_DARK, w_min=1.6, w_max=3.2)

    # 3. Torso (Demon Slayer Corps dark uniform + white belt)
    torso = [
        (ox - 24, oy - 48), (ox + 42, oy - 36), (ox + 34, oy + 78), (ox - 26, oy + 82)
    ]
    t_g = QLinearGradient(ox - 24, oy - 40, ox + 42, oy + 78)
    t_g.setColorAt(0.0, QColor(18, 22, 34))
    t_g.setColorAt(0.75, QColor(30, 38, 56))
    t_g.setColorAt(1.0, QColor(102, 212, 244))
    draw_smooth_poly(p, torso, t_g, outline_color=INK_DARK, w_min=1.5, w_max=3.0)
    # White corps belt
    draw_smooth_poly(p, [(ox - 26, oy + 62), (ox + 36, oy + 58), (ox + 36, oy + 74), (ox - 26, oy + 78)],
                     QColor(224, 236, 246), outline_color=INK_DARK, w_min=1.1, w_max=2.2)

    # 4. Heroic 1:6.5 anime head + intense furrowed brow + forehead scar + hanafuda earring
    hx, hy = ox + 32, oy - 86
    head = [
        (hx - 24, hy - 28), (hx + 18, hy - 32), (hx + 34, hy - 6),
        (hx + 28, hy + 24), (hx + 6, hy + 36), (hx - 20, hy + 24), (hx - 28, hy - 4)
    ]
    hd_g = QLinearGradient(hx - 24, hy - 20, hx + 34, hy + 24)
    hd_g.setColorAt(0.0, QColor(182, 146, 134))
    hd_g.setColorAt(0.65, QColor(238, 204, 186))
    hd_g.setColorAt(1.0, QColor(218, 246, 255))
    draw_smooth_poly(p, head, hd_g, outline_color=INK_DARK, w_min=1.2, w_max=2.4)

    # Forehead scar & intense crimson eye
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

    # Hanafuda earring trailing with motion
    ex, ey = hx - 14, hy + 22
    draw_smooth_poly(p, [(ex, ey), (ex + 10, ey - 2), (ex + 4 - lag_wave * 0.25, ey + 24),
                         (ex - 6 - lag_wave * 0.25, ey + 26)],
                     QColor(246, 248, 252), outline_color=INK_DARK, w_min=0.8, w_max=1.5)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(210, 42, 48))
    p.drawEllipse(QPointF(ex + 2 - lag_wave * 0.12, ey + 9), 3.4, 3.4)

    # Jagged windswept burgundy-black anime hair spikes (10+ locks)
    hair_pts = [
        (hx - 26, hy + 8), (hx - 54 - lag_wave * 0.5, hy - 10), (hx - 34, hy - 18),
        (hx - 56 - lag_wave * 0.6, hy - 36), (hx - 24, hy - 38), (hx - 34 - lag_wave * 0.4, hy - 58),
        (hx - 4, hy - 46), (hx + 14, hy - 58), (hx + 22, hy - 38), (hx + 38, hy - 34),
        (hx + 28, hy - 16), (hx + 16, hy - 22), (hx - 6, hy - 20), (hx - 18, hy - 2)
    ]
    hr_g = QLinearGradient(hx - 50, hy - 55, hx + 38, hy + 8)
    hr_g.setColorAt(0.0, QColor(14, 10, 18))
    hr_g.setColorAt(0.65, QColor(68, 18, 28))
    hr_g.setColorAt(1.0, QColor(146, 52, 62))
    draw_smooth_poly(p, hair_pts, hr_g, outline_color=INK_DARK, w_min=1.3, w_max=2.8, tension=0.22)

    # 5. DOUBLE-HANDED KATANA GRIP & SWEEPING BLADE (100% unobstructed!)
    grip_x = ox + 58 + math.cos(slash_ang) * 24
    grip_y = oy - 6 + math.sin(slash_ang) * 28
    # Arms reaching to hilt
    draw_smooth_poly(p, [(ox + 14, oy - 32), (grip_x + 8, grip_y - 10), (grip_x - 4, grip_y + 12), (ox + 2, oy - 6)],
                     QColor(16, 98, 78), outline_color=INK_DARK, w_min=1.4, w_max=2.8)
    # Hilt + tsuba guard
    bx_dir = math.cos(slash_ang - 0.65)
    by_dir = math.sin(slash_ang - 0.65)
    hilt_tail = (grip_x - bx_dir * 42, grip_y - by_dir * 42)
    blade_tip = (grip_x + bx_dir * 320, grip_y + by_dir * 320)
    blade_mid = (grip_x + bx_dir * 165 - by_dir * 12, grip_y + by_dir * 165 + bx_dir * 12)

    p.setPen(QPen(QColor(18, 22, 32), 9.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(*hilt_tail), QPointF(grip_x, grip_y))
    # Nichirin black blade with gleaming cyan moonlit edge!
    blade_poly = [
        (grip_x - by_dir * 5, grip_y + bx_dir * 5),
        (blade_mid[0] - by_dir * 4.5, blade_mid[1] + bx_dir * 4.5),
        blade_tip,
        (blade_mid[0] + by_dir * 3.5, blade_mid[1] - bx_dir * 3.5),
        (grip_x + by_dir * 4.5, grip_y - bx_dir * 4.5),
    ]
    bl_g = QLinearGradient(grip_x, grip_y, blade_tip[0], blade_tip[1])
    bl_g.setColorAt(0.0, QColor(18, 26, 38))
    bl_g.setColorAt(0.6, QColor(42, 76, 108))
    bl_g.setColorAt(1.0, QColor(225, 252, 255))
    draw_smooth_poly(p, blade_poly, bl_g, outline_color=(210, 248, 255, 240), w_min=1.0, w_max=2.2, tension=0.2)

    # Hands gripping hilt
    p.setPen(QPen(QColor(*INK_DARK), 1.6))
    p.setBrush(QColor(232, 196, 178))
    p.drawEllipse(QPointF(grip_x - bx_dir * 10, grip_y - by_dir * 10), 9.5, 8.5)
    p.drawEllipse(QPointF(grip_x - bx_dir * 26, grip_y - by_dir * 26), 8.5, 8.0)

    p.end()
    return img

def render_impact_frame(frame_idx):
    # Authentic 2-frame high-contrast ufotable B&W + Electric Cyan Sakuga Impact Frame!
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
    # Explosive radial ink speedlines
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

    # Blinding diagonal katana slash flash across entire frame
    slash = poly_path([(80, 650), (1240, 80), (1280, 155), (140, 710)])
    p.setBrush(acc_col if invert else QColor(255, 255, 255))
    p.drawPath(slash)
    p.end()
    arr = qimage_to_rgba_float(img)
    return (np.clip(arr[..., :3], 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)

def render_frame(frame_idx, out_path):
    # Frames 72-73: Authentic 2-frame B&W sakuga impact frames!
    if frame_idx in (72, 73):
        save_rgb_png(render_impact_frame(frame_idx), out_path)
        return

    t_sec = frame_idx / 24.0
    # Subtle camera push-in + damped impact camera shake after frame 73!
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

    # ufotable Satsuei T-light cyan bloom from water VFX
    bloom = blur_rgba(w_front, sigma=16.0)

    rgb = composite_layers([
        (sky, "normal", 1.0),
        (bg_a, "normal", 1.0),
        (beams_a, "screen", 0.78),
        (w_back, "normal", 0.96),
        (hero, "normal", 1.0),
        (w_front, "normal", 1.0),
        (bloom, "screen", 0.45),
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
            print(f"[Track A Shard {args.shard}] Rendered frame {f:04d}/{TOTAL_FRAMES}", flush=True)

if __name__ == "__main__":
    main()
