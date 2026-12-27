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
    draw_tapered_ink, poly_path, draw_smooth_poly
)

W, H = 1280, 720
TOTAL_FRAMES = 144
INK_WARM = (44, 20, 18, 240)
INK_SOFT = (74, 36, 26, 205)
INK_SKIN = (122, 62, 46, 190)
SHADOW_DIR = (-0.75, 0.55)

def build_sky(t_sec, cam_x):
    img = new_layer(W, H)
    p = make_painter(img)
    grad = QLinearGradient(0, 0, 0, H * 0.78)
    grad.setColorAt(0.00, QColor(20, 24, 58))
    grad.setColorAt(0.22, QColor(52, 40, 92))
    grad.setColorAt(0.46, QColor(128, 66, 102))
    grad.setColorAt(0.70, QColor(218, 122, 92))
    grad.setColorAt(0.88, QColor(252, 188, 118))
    grad.setColorAt(1.00, QColor(255, 224, 156))
    p.fillRect(0, 0, W, H, grad)

    sun = QRadialGradient(910 - cam_x * 0.12, 430, 440)
    sun.setColorAt(0.0, QColor(255, 246, 202, 220))
    sun.setColorAt(0.32, QColor(255, 204, 122, 145))
    sun.setColorAt(0.68, QColor(242, 134, 88, 55))
    sun.setColorAt(1.0, QColor(242, 134, 88, 0))
    p.fillRect(0, 0, W, H, sun)

    rng = random.Random(42)
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(70):
        sx = rng.uniform(15, W - 15) - cam_x * 0.08
        sy = rng.uniform(10, 225)
        sr = rng.uniform(0.6, 1.7)
        twinkle = 0.72 + 0.28 * math.sin(t_sec * 2.8 + i * 1.3)
        alpha = int(rng.uniform(55, 195) * max(0.0, 1.0 - sy / 235.0) * twinkle)
        p.setBrush(QColor(255, 248, 228, alpha))
        p.drawEllipse(QPointF(sx, sy), sr, sr)
    p.end()
    return img

def build_clouds(t_sec, cam_x):
    img = new_layer(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    rng = random.Random(303)
    drift = t_sec * 8.5 - cam_x * 0.18

    decks = [
        (220, 145, 420, 44, QColor(88, 58, 112, 105), QColor(245, 158, 116, 110)),
        (680, 118, 480, 48, QColor(84, 54, 108, 100), QColor(248, 174, 124, 115)),
        (1080, 162, 420, 46, QColor(112, 68, 110, 105), QColor(255, 198, 136, 135)),
        (420, 232, 460, 34, QColor(136, 78, 112, 95),  QColor(255, 190, 126, 125)),
        (920, 248, 520, 36, QColor(152, 86, 110, 100), QColor(255, 212, 144, 145)),
    ]
    for cx, cy, span, ch, top_c, rim_c in decks:
        for i in range(18):
            t = (i / 17.0) - 0.5
            px = cx + t * span + rng.uniform(-22, 22) + drift
            py = cy - math.cos(t * math.pi) * ch * 0.45 + rng.uniform(-8, 8)
            rx = rng.uniform(55, 125) * (1.0 - 0.35 * abs(t))
            ry = rng.uniform(14, 30) * (1.0 - 0.25 * abs(t))

            rg1 = QRadialGradient(px, py - ry * 0.2, rx)
            rg1.setColorAt(0.0, top_c)
            rg1.setColorAt(1.0, QColor(top_c.red(), top_c.green(), top_c.blue(), 0))
            p.setBrush(rg1)
            p.drawEllipse(QPointF(px, py - ry * 0.2), rx, ry * 1.3)

            rg2 = QRadialGradient(px + 12, py + ry * 0.45, rx * 0.92)
            rg2.setColorAt(0.0, rim_c)
            rg2.setColorAt(1.0, QColor(rim_c.red(), rim_c.green(), rim_c.blue(), 0))
            p.setBrush(rg2)
            p.drawEllipse(QPointF(px + 12, py + ry * 0.45), rx * 0.92, ry * 0.85)
    p.end()
    return img

def build_mountains_river_cliff(t_sec, cam_x):
    img = new_layer(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    # Multiplane Plane 1: Far alpine peaks
    dx1 = -cam_x * 0.22
    far_ridge = [
        (-60 + dx1, 465), (90 + dx1, 342), (185 + dx1, 386), (315 + dx1, 286), (435 + dx1, 358),
        (560 + dx1, 272), (690 + dx1, 352), (815 + dx1, 316), (935 + dx1, 376), (1075 + dx1, 284),
        (1195 + dx1, 344), (1360 + dx1, 304), (1360 + dx1, 740), (-60 + dx1, 740)
    ]
    far_grad = QLinearGradient(0, 270, 0, 560)
    far_grad.setColorAt(0.0, QColor(108, 78, 126, 230))
    far_grad.setColorAt(0.5, QColor(152, 102, 132, 225))
    far_grad.setColorAt(1.0, QColor(214, 152, 134, 215))
    draw_smooth_poly(p, far_ridge, far_grad)

    # Multiplane Plane 2: Mid valley & shimmering river
    dx2 = -cam_x * 0.45
    mid_left = [
        (-60 + dx2, 412), (125 + dx2, 384), (295 + dx2, 422), (465 + dx2, 456), (625 + dx2, 492),
        (755 + dx2, 518), (755 + dx2, 740), (-60 + dx2, 740)
    ]
    ml_grad = QLinearGradient(0, 384, 0, 720)
    ml_grad.setColorAt(0.0, QColor(64, 54, 102, 250))
    ml_grad.setColorAt(0.55, QColor(42, 38, 74, 255))
    ml_grad.setColorAt(1.0, QColor(26, 26, 52, 255))
    draw_smooth_poly(p, mid_left, ml_grad)

    mid_right = [
        (680 + dx2, 514), (835 + dx2, 472), (985 + dx2, 424), (1145 + dx2, 378), (1360 + dx2, 344),
        (1360 + dx2, 740), (680 + dx2, 740)
    ]
    mr_grad = QLinearGradient(850, 344, 1180, 720)
    mr_grad.setColorAt(0.0, QColor(82, 60, 106, 250))
    mr_grad.setColorAt(0.45, QColor(54, 46, 86, 255))
    mr_grad.setColorAt(1.0, QColor(24, 24, 48, 255))
    draw_smooth_poly(p, mid_right, mr_grad)

    rng = random.Random(909)
    forest_pts = [(695 + dx2, 535)]
    tx = 700
    while tx <= 1340:
        t = (tx - 700) / 600.0
        ridge_y = 512 - t * 145
        peak_h = rng.uniform(10, 34) * (0.55 + 0.65 * t) * (0.65 + 0.55 * math.sin(tx * 0.025) ** 2)
        forest_pts.append((tx + dx2, ridge_y - peak_h))
        forest_pts.append((tx + rng.uniform(6, 12) + dx2, ridge_y - peak_h * rng.uniform(0.25, 0.55)))
        tx += rng.uniform(12, 22)
    forest_pts.extend([(1360 + dx2, 740), (695 + dx2, 740)])
    f_grad = QLinearGradient(700, 350, 1280, 720)
    f_grad.setColorAt(0.0, QColor(34, 34, 66, 245))
    f_grad.setColorAt(1.0, QColor(18, 20, 42, 255))
    p.setBrush(f_grad)
    p.drawPath(poly_path(forest_pts))

    haze = QLinearGradient(0, 445, 0, 585)
    haze.setColorAt(0.0, QColor(255, 204, 146, 0))
    haze.setColorAt(0.45, QColor(255, 204, 146, 82))
    haze.setColorAt(1.0, QColor(255, 184, 126, 0))
    p.fillRect(0, 445, W, 140, haze)

    river_pts = [
        (852 + dx2, 474), (824 + dx2, 488), (764 + dx2, 508), (792 + dx2, 534), (724 + dx2, 568),
        (618 + dx2, 624), (535 + dx2, 740), (775 + dx2, 740), (848 + dx2, 626), (892 + dx2, 562),
        (848 + dx2, 524), (882 + dx2, 492), (878 + dx2, 474)
    ]
    riv_grad = QLinearGradient(750, 474, 690, 730)
    riv_grad.setColorAt(0.00, QColor(255, 232, 166, 235))
    riv_grad.setColorAt(0.30, QColor(246, 174, 112, 230))
    riv_grad.setColorAt(0.68, QColor(168, 102, 116, 225))
    riv_grad.setColorAt(1.00, QColor(78, 56, 94, 235))
    draw_smooth_poly(p, river_pts, riv_grad)

    # Shimmering animated water reflections
    for i in range(38):
        ry = rng.uniform(484, 710)
        t = (ry - 484) / 226.0
        cx = 842 - t * 155 + math.sin(t * 7.2) * 28 + dx2 + math.sin(t_sec * 2.5 + i) * 4.5
        rw = rng.uniform(18, 64) * (0.35 + 0.85 * t) * (0.85 + 0.15 * math.sin(t_sec * 3.8 + i * 2.1))
        rg = QRadialGradient(cx, ry, rw * 0.55)
        rg.setColorAt(0.0, QColor(255, 238, 176, int(rng.uniform(75, 155))))
        rg.setColorAt(1.0, QColor(255, 210, 130, 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(cx, ry), rw * 0.55, rng.uniform(2.0, 4.5))

    # Multiplane Plane 3: Hero cliff overlook & swaying wind grass
    dx3 = -cam_x * 0.85
    cliff_pts = [
        (-60 + dx3, 568), (95 + dx3, 560), (225 + dx3, 574), (365 + dx3, 594), (495 + dx3, 626),
        (595 + dx3, 674), (665 + dx3, 740), (-60 + dx3, 740)
    ]
    cl_grad = QLinearGradient(0, 555, 380, 735)
    cl_grad.setColorAt(0.0, QColor(48, 50, 70))
    cl_grad.setColorAt(0.45, QColor(28, 30, 50))
    cl_grad.setColorAt(1.0, QColor(14, 16, 32))
    draw_smooth_poly(p, cliff_pts, cl_grad, outline_color=(20, 16, 28, 180), w_min=1.0, w_max=2.2)

    grass_rim = chain_from_polyline([(10 + dx3, 566), (115 + dx3, 562), (245 + dx3, 576),
                                     (385 + dx3, 598), (505 + dx3, 630)], tension=0.38)
    draw_tapered_ink(p, grass_rim, w_min=2.0, w_max=5.5, color=(246, 182, 112, 135), shadow_dir=SHADOW_DIR)

    for i in range(72):
        gx = rng.uniform(5, 555) + dx3
        t = (gx - dx3) / 555.0
        gy = 564 + t * 78 + rng.uniform(0, 42)
        gh = rng.uniform(14, 36)
        sway = math.sin(t_sec * 2.6 + gx * 0.03) * 6.5
        lean = rng.uniform(7, 20) + sway
        blade = chain_from_polyline([(gx, gy), (gx + lean * 0.5, gy - gh * 0.55), (gx + lean, gy - gh)], tension=0.4)
        col = (42, 62, 58, 220) if i % 3 else (126, 98, 66, 205)
        draw_tapered_ink(p, blade, w_min=0.7, w_max=2.2, color=col, shadow_dir=SHADOW_DIR)
        if i % 7 == 0:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 224, 148, 215))
            p.drawEllipse(QPointF(gx + lean, gy - gh), 2.5, 2.5)
    p.end()
    return img

def draw_lantern(p, cx, cy, scale, glow_alpha=155):
    rad = 44 * scale
    halo = QRadialGradient(cx, cy, rad)
    halo.setColorAt(0.0, QColor(255, 234, 148, glow_alpha))
    halo.setColorAt(0.42, QColor(255, 168, 70, int(glow_alpha * 0.48)))
    halo.setColorAt(1.0, QColor(255, 132, 44, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(halo)
    p.drawEllipse(QPointF(cx, cy), rad, rad)

    w_top = 8.2 * scale
    w_bot = 6.2 * scale
    h_lan = 19.5 * scale
    body = poly_path([
        (cx - w_top, cy - h_lan * 0.5),
        (cx + w_top, cy - h_lan * 0.5),
        (cx + w_bot, cy + h_lan * 0.5),
        (cx - w_bot, cy + h_lan * 0.5),
    ])
    b_grad = QLinearGradient(cx, cy - h_lan * 0.5, cx, cy + h_lan * 0.5)
    b_grad.setColorAt(0.0, QColor(242, 146, 56, 245))
    b_grad.setColorAt(0.45, QColor(255, 206, 102, 250))
    b_grad.setColorAt(0.82, QColor(255, 246, 188, 255))
    b_grad.setColorAt(1.0, QColor(255, 222, 128, 245))
    p.setBrush(b_grad)
    p.drawPath(body)

    if scale >= 0.75:
        p.setPen(QPen(QColor(168, 86, 36, 135), max(0.7, 0.85 * scale)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(body)
        p.drawLine(QPointF(cx, cy - h_lan * 0.48), QPointF(cx, cy + h_lan * 0.48))

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 232, 255))
    p.drawEllipse(QPointF(cx, cy + h_lan * 0.28), 2.4 * scale, 3.0 * scale)

def build_lanterns_mid(t_sec, cam_x):
    img = new_layer(W, H)
    p = make_painter(img)
    rng = random.Random(2026)

    lanterns = []
    for i in range(85):
        t = i / 84.0
        base_x = 470 + t * 775 + rng.uniform(-165, 165)
        base_y = 610 - t * 540 + rng.uniform(-52, 52)
        sc = rng.uniform(0.28, 0.96) * (0.65 + 0.55 * (1.0 - abs(t - 0.5)))
        rise_spd = 16.0 + sc * 24.0
        sway = math.sin(t_sec * (1.1 + sc * 0.8) + i * 0.9) * (9.0 * sc + 3.0)
        lx = base_x + sway - cam_x * (0.35 + sc * 0.35)
        ly = base_y - t_sec * rise_spd
        flicker = 0.88 + 0.12 * math.sin(t_sec * 9.0 + i * 2.3)
        lanterns.append((sc, lx, ly, flicker))

    lanterns.sort(key=lambda x: x[0])
    for sc, lx, ly, fl in lanterns:
        if -60 <= ly <= H + 60:
            draw_lantern(p, lx, ly, sc, glow_alpha=int((120 + sc * 55) * fl))
    p.end()
    return img

def build_heroine(frame_idx, cam_x):
    # Animate Disney heroine on 2s with phase-lagged billowing cloak & windswept hair + natural 3-frame blink!
    f2 = (frame_idx // 2) * 2
    t2 = f2 / 24.0
    dx = -cam_x * 0.85
    breath = math.sin(t2 * 1.9) * 2.6
    arm_lift = math.sin(t2 * 0.85) * 8.0 - t2 * 3.8  # follows rising hero lantern!
    # Phase-lagged wind wave for cloak & hair (3-5 frame overlap!)
    w1 = math.sin(t2 * 2.6) * 14.0
    w2 = math.sin(t2 * 2.6 - 0.85) * 20.0
    w3 = math.sin(t2 * 2.6 - 1.55) * 16.0
    blinking = frame_idx in (56, 57, 58, 118, 119, 120)

    img = new_layer(W, H)
    p = make_painter(img)

    # 1. FAR BILLOWING CRIMSON CLOAK (trailing wave motion)
    cloak_back = [
        (322 + dx, 306 + breath), (255 + dx + w1 * 0.4, 344 + w1 * 0.2),
        (176 + dx + w2 * 0.6, 412 + w2 * 0.35), (102 + dx + w2 * 0.9, 488 + w3 * 0.5),
        (74 + dx + w3 * 1.1, 562 + w3 * 0.4), (134 + dx + w2 * 0.6, 586 + w3 * 0.3),
        (218 + dx + w1 * 0.4, 574), (312 + dx, 594), (376 + dx, 548), (358 + dx, 368)
    ]
    cb_grad = QLinearGradient(85 + dx, 315, 360 + dx, 585)
    cb_grad.setColorAt(0.0, QColor(136, 26, 40))
    cb_grad.setColorAt(0.55, QColor(98, 18, 32))
    cb_grad.setColorAt(1.0, QColor(62, 12, 24))
    draw_smooth_poly(p, cloak_back, cb_grad, outline_color=INK_WARM, w_min=1.2, w_max=2.6)

    # 2. BACK FLOWING CHESTNUT-AUBURN HAIR LOCKS
    hair_back = [
        (348 + dx, 224 + breath), (294 + dx + w1 * 0.4, 248 + w1 * 0.25),
        (236 + dx + w2 * 0.7, 306 + w2 * 0.35), (174 + dx + w3 * 1.1, 376 + w3 * 0.55),
        (196 + dx + w3 * 0.9, 398 + w3 * 0.45), (246 + dx + w2 * 0.5, 372 + w2 * 0.3),
        (298 + dx + w1 * 0.3, 336), (352 + dx, 294 + breath)
    ]
    hb_grad = QLinearGradient(180 + dx, 228, 355 + dx, 395)
    hb_grad.setColorAt(0.0, QColor(118, 54, 30))
    hb_grad.setColorAt(0.6, QColor(80, 34, 20))
    hb_grad.setColorAt(1.0, QColor(52, 20, 14))
    draw_smooth_poly(p, hair_back, hb_grad, outline_color=INK_WARM, w_min=1.0, w_max=2.2)

    # 3. OPAQUE FLOWING TEAL-EMERALD GOWN SKIRT
    skirt_pts = [
        (322 + dx, 412 + breath * 0.4), (376 + dx, 410 + breath * 0.4),
        (416 + dx + w1 * 0.15, 492), (452 + dx + w2 * 0.25, 608),
        (392 + dx, 628), (316 + dx, 622), (242 + dx + w2 * 0.25, 604), (284 + dx, 502)
    ]
    sk_grad = QLinearGradient(250 + dx, 412, 452 + dx, 620)
    sk_grad.setColorAt(0.00, QColor(24, 78, 88))
    sk_grad.setColorAt(0.52, QColor(38, 114, 120))
    sk_grad.setColorAt(0.86, QColor(86, 158, 148))
    sk_grad.setColorAt(1.00, QColor(186, 204, 148))
    draw_smooth_poly(p, skirt_pts, sk_grad, outline_color=INK_WARM, w_min=1.2, w_max=2.6)

    for fpts in [
        [(336 + dx, 424), (318 + dx, 514), (294 + dx + w2 * 0.15, 610)],
        [(356 + dx, 422), (362 + dx, 514), (370 + dx, 618)],
        [(374 + dx, 424), (402 + dx, 512), (428 + dx + w2 * 0.18, 602)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(fpts, tension=0.38), w_min=0.8, w_max=1.8,
                         color=(20, 52, 60, 175), shadow_dir=SHADOW_DIR)

    # 4. SLENDER FITTED VELVET BODICE & GOLDEN CORSET SASH
    bodice_pts = [
        (332 + dx, 308 + breath), (374 + dx, 312 + breath), (386 + dx, 354 + breath * 0.7),
        (376 + dx, 414 + breath * 0.4), (322 + dx, 414 + breath * 0.4), (318 + dx, 356 + breath * 0.7)
    ]
    bd_grad = QLinearGradient(318 + dx, 308, 386 + dx, 414)
    bd_grad.setColorAt(0.0, QColor(28, 72, 84))
    bd_grad.setColorAt(0.65, QColor(46, 108, 116))
    bd_grad.setColorAt(1.0, QColor(134, 162, 138))
    draw_smooth_poly(p, bodice_pts, bd_grad, outline_color=INK_WARM, w_min=1.1, w_max=2.3)

    sash_pts = [(321 + dx, 398 + breath * 0.4), (378 + dx, 396 + breath * 0.4),
                (380 + dx, 414 + breath * 0.4), (320 + dx, 416 + breath * 0.4)]
    sash_grad = QLinearGradient(320 + dx, 396, 380 + dx, 415)
    sash_grad.setColorAt(0.0, QColor(186, 132, 52))
    sash_grad.setColorAt(0.65, QColor(246, 200, 96))
    sash_grad.setColorAt(1.0, QColor(255, 236, 152))
    draw_smooth_poly(p, sash_pts, sash_grad, outline_color=INK_SOFT, w_min=0.8, w_max=1.7)

    # 5. NECK
    neck_pts = [(346 + dx, 274 + breath), (368 + dx, 276 + breath),
                (370 + dx, 314 + breath), (340 + dx, 314 + breath)]
    nk_grad = QLinearGradient(340 + dx, 276, 370 + dx, 312)
    nk_grad.setColorAt(0.0, QColor(216, 162, 134))
    nk_grad.setColorAt(0.65, QColor(248, 200, 168))
    nk_grad.setColorAt(1.0, QColor(255, 226, 188))
    draw_smooth_poly(p, neck_pts, nk_grad, outline_color=INK_SKIN, w_min=0.8, w_max=1.6)

    # 6. DRAPED FRONT CRIMSON CLOAK CAPELET
    cloak_front = [
        (320 + dx, 306 + breath), (354 + dx, 312 + breath), (344 + dx, 344 + breath),
        (312 + dx + w1 * 0.25, 414), (254 + dx + w2 * 0.45, 492 + w2 * 0.2),
        (188 + dx + w3 * 0.65, 536 + w3 * 0.3), (176 + dx + w3 * 0.6, 512 + w3 * 0.25),
        (226 + dx + w2 * 0.35, 424), (274 + dx + w1 * 0.2, 342)
    ]
    cf_grad = QLinearGradient(180 + dx, 306, 354 + dx, 526)
    cf_grad.setColorAt(0.0, QColor(148, 30, 44))
    cf_grad.setColorAt(0.52, QColor(198, 48, 60))
    cf_grad.setColorAt(0.90, QColor(238, 110, 74))
    cf_grad.setColorAt(1.0, QColor(255, 178, 108))
    draw_smooth_poly(p, cloak_front, cf_grad, outline_color=INK_WARM, w_min=1.1, w_max=2.5)

    p.setPen(QPen(QColor(*INK_SOFT), 1.2))
    p.setBrush(QColor(250, 208, 100))
    p.drawEllipse(QPointF(352 + dx, 314 + breath), 5.8, 5.8)

    # 7. OUTSTRETCHED ARM & SCULPTED HAND (gently lifting toward the rising hero lantern!)
    sleeve_pts = [
        (362 + dx, 314 + breath), (392 + dx, 312 + breath + arm_lift * 0.15),
        (432 + dx, 326 + breath + arm_lift * 0.35), (426 + dx, 354 + breath + arm_lift * 0.35),
        (384 + dx, 352 + breath + arm_lift * 0.15), (358 + dx, 338 + breath)
    ]
    sl_grad = QLinearGradient(360 + dx, 312, 432 + dx, 354)
    sl_grad.setColorAt(0.0, QColor(224, 202, 184))
    sl_grad.setColorAt(0.6, QColor(250, 236, 214))
    sl_grad.setColorAt(1.0, QColor(255, 248, 224))
    draw_smooth_poly(p, sleeve_pts, sl_grad, outline_color=INK_SOFT, w_min=0.9, w_max=1.9)

    hy = breath + arm_lift
    forearm_pts = [
        (422 + dx, 330 + breath + arm_lift * 0.35), (476 + dx, 316 + breath + arm_lift * 0.72),
        (512 + dx, 305 + hy), (516 + dx, 318 + hy),
        (480 + dx, 334 + breath + arm_lift * 0.72), (422 + dx, 350 + breath + arm_lift * 0.35)
    ]
    fa_grad = QLinearGradient(422 + dx, 316, 516 + dx, 344)
    fa_grad.setColorAt(0.0, QColor(226, 174, 144))
    fa_grad.setColorAt(0.65, QColor(250, 204, 172))
    fa_grad.setColorAt(1.0, QColor(255, 234, 194))
    draw_smooth_poly(p, forearm_pts, fa_grad, outline_color=INK_SKIN, w_min=0.8, w_max=1.6)

    palm_pts = [(508 + dx, 305 + hy), (528 + dx, 297 + hy), (542 + dx, 305 + hy),
                (534 + dx, 318 + hy), (514 + dx, 318 + hy)]
    draw_smooth_poly(p, palm_pts, QColor(255, 218, 184), outline_color=INK_SKIN, w_min=0.75, w_max=1.4)
    thumb_pts = [(514 + dx, 304 + hy), (524 + dx, 290 + hy), (534 + dx, 288 + hy),
                 (533 + dx, 296 + hy), (522 + dx, 305 + hy)]
    draw_smooth_poly(p, thumb_pts, QColor(255, 228, 192), outline_color=INK_SKIN, w_min=0.65, w_max=1.2)
    for fpts in [
        [(528 + dx, 299 + hy), (549 + dx, 289 + hy), (557 + dx, 291 + hy), (554 + dx, 296 + hy), (534 + dx, 304 + hy)],
        [(534 + dx, 303 + hy), (557 + dx, 296 + hy), (563 + dx, 299 + hy), (559 + dx, 304 + hy), (537 + dx, 308 + hy)],
        [(535 + dx, 308 + hy), (555 + dx, 305 + hy), (559 + dx, 309 + hy), (554 + dx, 312 + hy), (535 + dx, 313 + hy)],
        [(532 + dx, 313 + hy), (548 + dx, 314 + hy), (551 + dx, 317 + hy), (546 + dx, 320 + hy), (530 + dx, 318 + hy)],
    ]:
        draw_smooth_poly(p, fpts, QColor(255, 224, 188), outline_color=INK_SKIN, w_min=0.6, w_max=1.15)

    # 8. HEAD & EXPRESSIVE FACE (with 3-frame Disney blink!)
    head_pts = [
        (344 + dx, 222 + breath), (370 + dx, 215 + breath), (392 + dx, 228 + breath),
        (397 + dx, 247 + breath), (395 + dx, 263 + breath), (384 + dx, 279 + breath),
        (366 + dx, 286 + breath), (348 + dx, 278 + breath), (338 + dx, 255 + breath)
    ]
    face_grad = QLinearGradient(340 + dx, 222, 397 + dx, 278)
    face_grad.setColorAt(0.0, QColor(224, 170, 142))
    face_grad.setColorAt(0.55, QColor(252, 208, 178))
    face_grad.setColorAt(0.88, QColor(255, 226, 192))
    face_grad.setColorAt(1.0, QColor(255, 246, 208))
    draw_smooth_poly(p, head_pts, face_grad, outline_color=INK_SKIN, w_min=0.85, w_max=1.75)

    blush = QRadialGradient(379 + dx, 260 + breath, 12)
    blush.setColorAt(0.0, QColor(242, 128, 114, 110))
    blush.setColorAt(1.0, QColor(242, 128, 114, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(blush)
    p.drawEllipse(QPointF(379 + dx, 260 + breath), 12, 8.5)

    if blinking:
        # Closed happy Disney eyelash arc during 3-frame blink!
        draw_tapered_ink(p, chain_from_polyline([(375 + dx, 248 + breath), (383 + dx, 251 + breath), (391 + dx, 248 + breath)], tension=0.4),
                         w_min=1.0, w_max=2.5, color=INK_WARM, shadow_dir=SHADOW_DIR)
    else:
        p.setBrush(QColor(255, 252, 248))
        p.drawEllipse(QPointF(383 + dx, 248 + breath), 7.6, 6.0)
        iris_grad = QRadialGradient(385 + dx, 248 + breath, 5.2)
        iris_grad.setColorAt(0.0, QColor(74, 42, 22))
        iris_grad.setColorAt(0.55, QColor(148, 86, 36))
        iris_grad.setColorAt(1.0, QColor(228, 162, 74))
        p.setBrush(iris_grad)
        p.drawEllipse(QPointF(385.2 + dx, 248 + breath), 4.5, 5.0)
        p.setBrush(QColor(26, 16, 14))
        p.drawEllipse(QPointF(385.8 + dx, 248 + breath), 2.1, 2.6)
        p.setBrush(QColor(255, 250, 220))
        p.drawEllipse(QPointF(387.0 + dx, 245.6 + breath), 1.8, 1.8)
        p.drawEllipse(QPointF(383.2 + dx, 250.2 + breath), 0.85, 0.85)
        draw_tapered_ink(p, chain_from_polyline([(375 + dx, 247 + breath), (382 + dx, 242 + breath), (391 + dx, 244 + breath)], tension=0.4),
                         w_min=0.9, w_max=2.4, color=INK_WARM, shadow_dir=SHADOW_DIR)

    draw_tapered_ink(p, chain_from_polyline([(375 + dx, 237 + breath), (384 + dx, 233 + breath), (392 + dx, 236 + breath)], tension=0.4),
                     w_min=0.7, w_max=1.7, color=(92, 42, 24, 220), shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(393 + dx, 247 + breath), (400 + dx, 256 + breath), (395 + dx, 260 + breath)], tension=0.38),
                     w_min=0.65, w_max=1.3, color=INK_SKIN, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(386 + dx, 270 + breath), (391 + dx, 271 + breath), (396 + dx, 268 + breath)], tension=0.4),
                     w_min=0.75, w_max=1.4, color=(174, 78, 72, 225), shadow_dir=SHADOW_DIR)

    # 9. LAYERED FRONT WINDSWEPT HAIR LOCKS
    hair_crown = [
        (338 + dx, 246 + breath), (332 + dx, 220 + breath), (350 + dx, 204 + breath),
        (378 + dx, 204 + breath), (397 + dx, 219 + breath), (391 + dx, 229 + breath),
        (370 + dx, 225 + breath), (356 + dx, 240 + breath), (348 + dx, 272 + breath),
        (324 + dx + w1 * 0.2, 314), (264 + dx + w2 * 0.6, 352 + w2 * 0.35),
        (228 + dx + w3 * 0.85, 344 + w3 * 0.4), (278 + dx + w2 * 0.35, 294), (322 + dx, 260 + breath)
    ]
    hc_grad = QLinearGradient(232 + dx, 204, 397 + dx, 348)
    hc_grad.setColorAt(0.0, QColor(92, 40, 22))
    hc_grad.setColorAt(0.55, QColor(152, 70, 34))
    hc_grad.setColorAt(0.88, QColor(214, 118, 54))
    hc_grad.setColorAt(1.0, QColor(255, 198, 110))
    draw_smooth_poly(p, hair_crown, hc_grad, outline_color=INK_WARM, w_min=1.0, w_max=2.2)

    lock2 = [(350 + dx, 260 + breath), (332 + dx + w1 * 0.2, 312), (292 + dx + w2 * 0.45, 356 + w2 * 0.25),
             (254 + dx + w3 * 0.75, 376 + w3 * 0.35), (276 + dx + w2 * 0.35, 336), (318 + dx, 292)]
    draw_smooth_poly(p, lock2, hc_grad, outline_color=INK_SOFT, w_min=0.8, w_max=1.8)
    p.end()
    return img

def build_hero_lantern_and_glow(t_sec, cam_x):
    img = new_layer(W, H)
    p = make_painter(img)
    dx = -cam_x * 0.88
    # Hero lantern floats gracefully upward & sways gently!
    hx = 594 + dx + math.sin(t_sec * 1.15) * 14.0
    hy = 298 - t_sec * 18.0 + math.cos(t_sec * 0.9) * 5.0
    pulse = 0.92 + 0.08 * math.sin(t_sec * 6.5)

    draw_lantern(p, hx, hy, scale=2.15, glow_alpha=int(210 * pulse))
    draw_lantern(p, 825 - cam_x * 0.72 + math.sin(t_sec * 1.3 + 1.0) * 12, 232 - t_sec * 22.0, scale=1.45, glow_alpha=175)
    draw_lantern(p, 472 - cam_x * 0.65 + math.sin(t_sec * 1.0 + 2.2) * 10, 205 - t_sec * 20.0, scale=1.12, glow_alpha=150)

    wash = QRadialGradient(hx - 10, hy + 6, 265)
    wash.setColorAt(0.0, QColor(255, 236, 160, int(92 * pulse)))
    wash.setColorAt(0.45, QColor(255, 184, 92, int(44 * pulse)))
    wash.setColorAt(1.0, QColor(255, 150, 64, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(wash)
    p.drawEllipse(QPointF(hx - 10, hy + 6), 265, 265)
    p.end()
    return img

def build_fg_bokeh(t_sec, cam_x):
    img = new_layer(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    dx = -cam_x * 1.35

    p.setBrush(QColor(18, 16, 32, 215))
    p.drawPath(poly_path([(-40 + dx, 740), (26 + dx, 636), (80 + dx, 662), (145 + dx, 740)]))
    p.drawPath(poly_path([(1115 + dx, 740), (1192 + dx, 626), (1258 + dx, 656), (1340 + dx, 740)]))

    for idx, (bx, by, br, ba) in enumerate([
        (112, 655, 34, 92), (1085, 640, 44, 108),
        (1215, 515, 38, 98), (1180, 155, 28, 82),
        (72, 210, 24, 68), (960, 685, 32, 92),
    ]):
        lx = bx + dx + math.sin(t_sec * 1.2 + idx) * 10.0
        ly = by - t_sec * (24.0 + idx * 4.0)
        bg = QRadialGradient(lx, ly, br)
        bg.setColorAt(0.0, QColor(255, 232, 148, ba))
        bg.setColorAt(0.65, QColor(255, 176, 78, int(ba * 0.65)))
        bg.setColorAt(1.0, QColor(255, 150, 56, 0))
        p.setBrush(bg)
        p.drawEllipse(QPointF(lx, ly), br, br)
    p.end()
    return img

def render_frame(frame_idx, out_path):
    t_sec = frame_idx / 24.0
    # Smooth Disney multiplane horizontal camera drift across 6 seconds
    cam_x = -18.0 + 36.0 * (frame_idx / float(TOTAL_FRAMES))

    sky = qimage_to_rgba_float(build_sky(t_sec, cam_x))
    clouds = blur_rgba(qimage_to_rgba_float(build_clouds(t_sec, cam_x)), sigma=14.0)
    env = qimage_to_rgba_float(build_mountains_river_cliff(t_sec, cam_x))
    lan_mid = qimage_to_rgba_float(build_lanterns_mid(t_sec, cam_x))
    hero = qimage_to_rgba_float(build_heroine(frame_idx, cam_x))
    hero_glow = qimage_to_rgba_float(build_hero_lantern_and_glow(t_sec, cam_x))
    bokeh = blur_rgba(qimage_to_rgba_float(build_fg_bokeh(t_sec, cam_x)), sigma=10.0)

    rgb = composite_layers([
        (sky, "normal", 1.0),
        (clouds, "normal", 0.90),
        (env, "normal", 1.0),
        (lan_mid, "normal", 1.0),
        (hero, "normal", 1.0),
        (hero_glow, "screen", 0.96),
        (bokeh, "normal", 0.90),
    ], grain_strength=0.020, grain_seed=2000 + frame_idx)
    save_rgb_png(rgb, out_path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=8)
    ap.add_argument("--out-dir", type=str, default="frames_b")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    app = QGuiApplication([])
    for f in range(args.shard, TOTAL_FRAMES, args.num_shards):
        out_p = os.path.join(args.out_dir, f"frame_{f:04d}.png")
        render_frame(f, out_p)
        if f % 8 == args.shard:
            print(f"[Track B Shard {args.shard}] Rendered frame {f:04d}/{TOTAL_FRAMES}", flush=True)

if __name__ == "__main__":
    main()
