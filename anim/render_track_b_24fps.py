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
    chain_from_polyline, path_from_segments,
    draw_tapered_ink
)

W, H = 1280, 720
TOTAL_FRAMES = 144
INK_WARM = (44, 24, 30, 232)
INK_SKIN = (118, 62, 58, 220)
INK_HAIR = (42, 18, 16, 235)
SHADOW_DIR = (-0.65, 0.76)

def poly_path(pts, closed=True):
    p = QPainterPath()
    p.moveTo(pts[0][0], pts[0][1])
    for x, y in pts[1:]:
        p.lineTo(x, y)
    if closed:
        p.closeSubpath()
    return p

def draw_disney_shape(p, pts, base_brush, shadow_polys=None, shadow_color=None,
                      rim_pts=None, rim_color=(255, 226, 152, 235),
                      ink_color=INK_WARM, w_min=1.0, w_max=2.4, tension=0.30):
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
            s_segs = chain_from_polyline(sp, tension=0.32, closed=True)
            p.drawPath(path_from_segments(s_segs, closed=True))
    if rim_pts and len(rim_pts) >= 2:
        r_segs = chain_from_polyline(rim_pts, tension=0.32, closed=False)
        draw_tapered_ink(p, r_segs, w_min=1.6, w_max=4.4, color=rim_color, shadow_dir=SHADOW_DIR)
    p.restore()
    if ink_color is not None:
        draw_tapered_ink(p, segs, w_min=w_min, w_max=w_max, color=ink_color, shadow_dir=SHADOW_DIR)
    return path

def build_blurred_clouds_once():
    img = new_layer_image(W + 120, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    rng = random.Random(515)
    banks = [
        (260, 150, 220, 42, QColor(78, 52, 122, 135), QColor(242, 154, 126, 125)),
        (710, 118, 280, 48, QColor(70, 48, 116, 130), QColor(250, 170, 126, 135)),
        (1100, 168, 250, 44, QColor(88, 56, 122, 135), QColor(255, 190, 132, 140)),
        (530, 248, 210, 34, QColor(112, 66, 126, 115), QColor(255, 198, 138, 135)),
        (950, 272, 260, 38, QColor(124, 72, 128, 115), QColor(255, 208, 146, 145)),
    ]
    for cx, cy, rx, ry, c_top, c_bot in banks:
        for _ in range(14):
            ox = rng.uniform(-rx * 0.75, rx * 0.75)
            oy = rng.uniform(-ry * 0.45, ry * 0.45) - (1.0 - abs(ox) / (rx + 1)) * ry * 0.35
            prx = rng.uniform(rx * 0.22, rx * 0.44)
            pry = rng.uniform(ry * 0.42, ry * 0.85)
            cg = QLinearGradient(cx + ox, cy + oy - pry, cx + ox, cy + oy + pry)
            cg.setColorAt(0.0, c_top)
            cg.setColorAt(0.75, c_bot)
            cg.setColorAt(1.0, QColor(c_bot.red(), c_bot.green(), c_bot.blue(), 0))
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx + ox, cy + oy), prx, pry)
    p.end()
    return blur_qimage(img, sigma=13.0)

def draw_twilight_sky_and_clouds(p, t, cloud_img):
    sky = QLinearGradient(0, 0, 0, H * 0.78)
    sky.setColorAt(0.00, QColor(12, 18, 52))
    sky.setColorAt(0.28, QColor(34, 34, 92))
    sky.setColorAt(0.56, QColor(96, 54, 118))
    sky.setColorAt(0.78, QColor(198, 102, 106))
    sky.setColorAt(0.93, QColor(248, 168, 106))
    sky.setColorAt(1.00, QColor(255, 220, 150))
    p.fillRect(0, 0, W, H, sky)

    sun_g = QRadialGradient(930, 500, 500)
    sun_g.setColorAt(0.0, QColor(255, 222, 142, 138))
    sun_g.setColorAt(0.45, QColor(242, 138, 100, 68))
    sun_g.setColorAt(1.0, QColor(80, 40, 90, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(sun_g)
    p.drawRect(0, 0, W, H)

    rng = random.Random(404)
    for i in range(105):
        sx = rng.uniform(20, W - 20)
        sy = rng.uniform(12, 265)
        r = rng.uniform(0.7, 2.0)
        tw = 0.65 + 0.35 * math.sin(t * 9.0 + i * 1.7)
        a = int(rng.uniform(75, 225) * (1.0 - sy / 295.0) * tw)
        p.setBrush(QColor(255, 246, 224, max(18, a)))
        p.drawEllipse(QPointF(sx, sy), r, r)

    # Drifting pre-blurred gouache clouds (plane 1)
    p.drawImage(QPointF(-40.0 + t * 28.0, 0.0), cloud_img)

def draw_valley_castle_river(p, t):
    p.setPen(Qt.PenStyle.NoPen)
    par_far = -t * 14.0
    far_mtn = [
        (-20, 540), (75, 455), (145, 428), (210, 446), (295, 462), (385, 412),
        (468, 362), (528, 386), (595, 418), (685, 426), (765, 385), (842, 344),
        (908, 376), (985, 398), (1075, 412), (1145, 368), (1198, 352), (1252, 384),
        (1320, 402), (1320, 725), (-20, 725)
    ]
    far_s = [(x + par_far, y) for x, y in far_mtn]
    fg = QLinearGradient(0, 340, 0, 580)
    fg.setColorAt(0.0, QColor(102, 70, 128))
    fg.setColorAt(0.55, QColor(140, 90, 138))
    fg.setColorAt(1.0, QColor(206, 134, 138))
    p.setBrush(fg)
    p.drawPath(path_from_segments(chain_from_polyline(far_s, tension=0.22, closed=True), closed=True))

    for facet in [
        [(468, 362), (528, 386), (595, 418), (545, 448), (495, 415)],
        [(842, 344), (908, 376), (968, 415), (905, 440), (868, 395)],
        [(1198, 352), (1252, 384), (1295, 402), (1260, 442), (1218, 402)],
    ]:
        p.setBrush(QColor(242, 168, 134, 72))
        p.drawPath(poly_path([(x + par_far, y) for x, y in facet]))

    # Distant twinkling fairy-tale castle silhouette
    cx, cy = 976 + par_far * 1.15, 392
    p.setBrush(QColor(58, 40, 88, 238))
    crag = [(cx - 95, cy + 78), (cx - 72, cy + 36), (cx - 48, cy + 12),
            (cx + 46, cy + 12), (cx + 76, cy + 38), (cx + 108, cy + 78)]
    p.drawPath(path_from_segments(chain_from_polyline(crag, tension=0.25, closed=True), closed=True))
    for sx, sy, sw, sh, roof_h in [
        (cx - 40, cy + 14, 13, 34, 24), (cx - 20, cy + 10, 17, 48, 34),
        (cx, cy + 8, 21, 66, 46), (cx + 22, cy + 12, 15, 46, 32), (cx + 40, cy + 16, 12, 30, 22),
    ]:
        p.drawRect(QRectF(sx - sw/2, sy - sh, sw, sh))
        p.drawPath(poly_path([(sx - sw*0.68, sy - sh), (sx, sy - sh - roof_h), (sx + sw*0.68, sy - sh)]))
    for wi, (wx, wy) in enumerate([(cx - 40, cy - 6), (cx - 20, cy - 16), (cx, cy - 28), (cx, cy - 12),
                                    (cx + 22, cy - 14), (cx - 10, cy + 4), (cx + 12, cy + 4)]):
        tw = 0.78 + 0.22 * math.sin(t * 11.0 + wi * 2.1)
        p.setBrush(QColor(255, 228, 138, int(242 * tw)))
        p.drawEllipse(QPointF(wx, wy), 2.0, 2.9)

    mist1 = QLinearGradient(0, 415, 0, 565)
    mist1.setColorAt(0.0, QColor(255, 200, 146, 0))
    mist1.setColorAt(0.5, QColor(255, 194, 146, 102))
    mist1.setColorAt(1.0, QColor(148, 92, 134, 0))
    p.setBrush(mist1)
    p.drawRect(0, 415, W, 155)

    # Plane 3: Midground hills & pine silhouettes
    par_mid = -t * 28.0
    left_hill = [(x + par_mid, y) for x, y in [(-20, 472), (135, 442), (340, 492), (560, 548), (680, 620), (-20, 725)]]
    lg = QLinearGradient(0, 440, 0, 680)
    lg.setColorAt(0.0, QColor(64, 46, 98))
    lg.setColorAt(1.0, QColor(30, 22, 54))
    p.setBrush(lg)
    p.drawPath(path_from_segments(chain_from_polyline(left_hill, tension=0.28, closed=True), closed=True))

    right_hill = [(x + par_mid, y) for x, y in [(640, 540), (850, 456), (1055, 434), (1325, 468), (1325, 725), (560, 725)]]
    rg = QLinearGradient(640, 434, 1295, 725)
    rg.setColorAt(0.0, QColor(70, 50, 100))
    rg.setColorAt(0.5, QColor(40, 28, 68))
    rg.setColorAt(1.0, QColor(20, 14, 38))
    p.setBrush(rg)
    p.drawPath(path_from_segments(chain_from_polyline(right_hill, tension=0.28, closed=True), closed=True))

    rng = random.Random(71)
    p.setBrush(QColor(46, 32, 74, 215))
    for px0 in range(745, 1315, 18):
        pt = (px0 - 745) / 535.0
        base_y = 486 - math.sin(min(1.0, pt) * math.pi) * 48 + rng.uniform(-3, 5)
        th = rng.uniform(16, 30)
        px = px0 + par_mid
        p.drawPath(poly_path([(px - 5, base_y + 8), (px, base_y - th), (px + 5, base_y + 8)]))

    river = [(x + par_mid, y) for x, y in [
        (780, 502), (710, 522), (618, 558), (748, 608), (945, 658), (1120, 725),
        (825, 725), (640, 655), (508, 578), (632, 524), (748, 498)
    ]]
    riv_g = QLinearGradient(600, 498, 950, 725)
    riv_g.setColorAt(0.0, QColor(255, 208, 138, 224))
    riv_g.setColorAt(0.45, QColor(238, 148, 122, 208))
    riv_g.setColorAt(1.0, QColor(98, 66, 124, 218))
    p.setBrush(riv_g)
    p.drawPath(path_from_segments(chain_from_polyline(river, tension=0.35, closed=True), closed=True))

    # Shimmering animated water ripples
    rng = random.Random(55)
    for ri in range(46):
        ry = rng.uniform(515, 705)
        rx = 650 + (ry - 515) * 1.15 + rng.uniform(-72, 72) + par_mid + math.sin(t * 10.0 + ri) * 6.0
        rw = rng.uniform(16, 54) * (0.85 + 0.15 * math.cos(t * 12.0 + ri))
        p.setBrush(QColor(255, 226, 154, int(rng.uniform(95, 195))))
        p.drawEllipse(QPointF(rx, ry), rw, rng.uniform(1.5, 3.0))

    # Plane 4: Foreground mossy overlook cliff
    cliff = [(-20, 600), (140, 578), (345, 588), (528, 634), (625, 730), (-20, 730)]
    cl_g = QLinearGradient(0, 575, 450, 730)
    cl_g.setColorAt(0.0, QColor(52, 42, 74))
    cl_g.setColorAt(0.35, QColor(32, 26, 50))
    cl_g.setColorAt(1.0, QColor(14, 12, 26))
    draw_disney_shape(p, cliff, cl_g,
                      rim_pts=[(140, 578), (345, 588), (528, 634)],
                      rim_color=(255, 196, 128, 155), ink_color=(22, 16, 34, 210), w_min=1.2, w_max=2.4)

def draw_paper_lantern(p, cx, cy, scale, alpha=255, detailed=False):
    rad = 44.0 * scale
    ag = QRadialGradient(cx, cy, rad)
    ag.setColorAt(0.0, QColor(255, 214, 118, int(alpha * 0.65)))
    ag.setColorAt(0.5, QColor(255, 154, 68, int(alpha * 0.25)))
    ag.setColorAt(1.0, QColor(255, 120, 40, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(ag)
    p.drawEllipse(QPointF(cx, cy), rad, rad)

    w, h = 19.0 * scale, 26.0 * scale
    body = [
        (cx - w * 0.86, cy - h * 0.50), (cx + w * 0.86, cy - h * 0.50),
        (cx + w * 0.62, cy + h * 0.50), (cx - w * 0.62, cy + h * 0.50),
    ]
    lg = QRadialGradient(cx, cy + h * 0.16, h * 0.85)
    lg.setColorAt(0.00, QColor(255, 252, 224, alpha))
    lg.setColorAt(0.42, QColor(255, 206, 102, alpha))
    lg.setColorAt(0.82, QColor(238, 128, 52, alpha))
    lg.setColorAt(1.00, QColor(186, 76, 36, alpha))
    p.setBrush(lg)
    p.drawPath(poly_path(body))

    if detailed:
        p.setPen(QPen(QColor(138, 56, 26, 175), 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(poly_path(body))
        p.drawLine(QPointF(cx - w * 0.78, cy - h * 0.16), QPointF(cx + w * 0.78, cy - h * 0.16))
        p.drawLine(QPointF(cx - w * 0.70, cy + h * 0.18), QPointF(cx + w * 0.70, cy + h * 0.18))
        p.setPen(QPen(QColor(255, 240, 172, 170), 1.4))
        p.drawEllipse(QPointF(cx, cy - h * 0.04), w * 0.28, w * 0.28)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(112, 46, 24, 210))
        p.drawEllipse(QPointF(cx, cy + h * 0.50), w * 0.62, h * 0.12)
        p.setBrush(QColor(255, 254, 232, 250))
        p.drawEllipse(QPointF(cx, cy + h * 0.44), w * 0.24, h * 0.14)

def draw_lantern_river(p, t, foreground=False):
    rng = random.Random(909 if not foreground else 999)
    if not foreground:
        for i in range(95):
            u = i / 95.0
            lx0 = rng.uniform(460, 1260) if u > 0.25 else rng.uniform(60, 1240)
            ly0 = rng.uniform(25, 535)
            sc = rng.uniform(0.22, 0.86) * (0.55 + 0.65 * (1.0 - ly0 / 580.0))
            a = int(rng.uniform(165, 245))
            speed = 52.0 + 78.0 * sc
            ly = (ly0 - t * speed) % 560.0
            lx = lx0 + math.sin(t * 5.0 + i * 1.3) * (10.0 + 12.0 * sc) - t * 18.0 * sc
            if (260 < lx < 640 and 120 < ly < 420) or (910 < lx < 1035 and 305 < ly < 425):
                continue
            draw_paper_lantern(p, lx, ly, sc, alpha=a, detailed=(sc > 0.72))
    else:
        # Hero lantern gently ascending & swaying from her fingertips!
        hlx = 664.0 + t * 22.0 + math.sin(t * 6.0) * 6.0
        hly = 250.0 - t * 42.0 + math.cos(t * 5.0) * 4.0
        draw_paper_lantern(p, hlx, hly, 2.35, alpha=255, detailed=True)
        for i, (lx0, ly0, sc, a) in enumerate([
            (1165, 585, 1.55, 225), (108, 155, 1.12, 195),
            (1195, 175, 1.05, 205), (885, 655, 1.35, 215),
        ]):
            ly = ly0 - t * (95.0 * sc)
            lx = lx0 + math.sin(t * 4.5 + i) * 14.0 - t * 24.0
            draw_paper_lantern(p, lx, ly, sc, alpha=a, detailed=True)

def draw_disney_heroine_b5(p, f):
    t = f / float(TOTAL_FRAMES)
    t2 = (f // 2) / 72.0  # on-2s breeze through hair & cloak!
    breeze = math.sin(t2 * 10.0) * 10.0
    breeze2 = math.cos(t2 * 8.0) * 7.0
    arm_lift = -math.sin(t * math.pi * 0.85) * 14.0  # gentle awe lift following the hero lantern!

    # 3-frame authentic Disney eye blinks at frames 56..58 and 118..120!
    blink = 0.0
    for bf in (57, 119):
        if f == bf:
            blink = 1.0
        elif abs(f - bf) == 1:
            blink = 0.55

    hair_grad = QLinearGradient(170, 200, 445, 520)
    hair_grad.setColorAt(0.00, QColor(56, 20, 22))
    hair_grad.setColorAt(0.45, QColor(112, 40, 32))
    hair_grad.setColorAt(0.82, QColor(172, 74, 42))
    hair_grad.setColorAt(1.00, QColor(246, 176, 98))

    # 1. CASCADING BACK HAIR
    for wave_pts, col_sh in [
        ([(346, 208), (288, 248 + breeze * 0.2), (254, 316 + breeze * 0.5),
          (192 + breeze2 * 0.5, 374 + breeze * 0.8), (168 + breeze2, 434 + breeze),
          (218, 412 + breeze * 0.7), (252, 466 + breeze * 0.9), (294, 420 + breeze * 0.5),
          (318, 344), (366, 260)], QColor(34, 12, 22, 155)),
        ([(358, 224), (312, 278), (288, 348 + breeze * 0.4), (242 + breeze2 * 0.5, 428 + breeze * 0.7),
          (272, 488 + breeze * 0.8), (318, 452 + breeze * 0.4), (346, 378), (378, 286)], QColor(42, 16, 24, 135)),
    ]:
        draw_disney_shape(p, wave_pts, hair_grad,
                          shadow_polys=[wave_pts[2:7]], shadow_color=col_sh,
                          rim_pts=wave_pts[0:4], rim_color=(244, 164, 92, 165),
                          ink_color=INK_HAIR, w_min=1.1, w_max=2.4, tension=0.38)

    # 2. CRIMSON VELVET CLOAK
    cloak = [
        (344, 304), (272, 348), (210 + breeze2 * 0.4, 462), (144 + breeze2 * 0.8, 620), (176, 735),
        (488, 735), (464, 548), (446, 405), (424, 314)
    ]
    ck_g = QLinearGradient(160, 310, 480, 730)
    ck_g.setColorAt(0.00, QColor(86, 18, 40))
    ck_g.setColorAt(0.50, QColor(148, 28, 50))
    ck_g.setColorAt(0.86, QColor(198, 52, 62))
    ck_g.setColorAt(1.00, QColor(246, 158, 96))
    draw_disney_shape(p, cloak, ck_g,
                      shadow_polys=[
                          [(272, 348), (210, 462), (144, 620), (238, 735), (314, 522), (344, 365)],
                          [(368, 465), (332, 618), (322, 735), (392, 735), (412, 560)],
                      ],
                      shadow_color=QColor(50, 12, 30, 155),
                      rim_pts=[(424, 316), (446, 405), (464, 548), (484, 725)],
                      rim_color=(255, 212, 134, 225), ink_color=INK_WARM, w_min=1.3, w_max=2.7, tension=0.28)
    draw_tapered_ink(p, chain_from_polyline([(418, 322), (438, 408), (456, 550), (474, 722)], tension=0.3),
                     w_min=2.0, w_max=4.2, color=(246, 198, 98, 228), shadow_dir=SHADOW_DIR)

    # 3. IVORY BLOUSE + FITTED VELVET CORSET
    blouse = [(376, 308), (432, 316), (444, 376), (370, 378)]
    bd_g = QLinearGradient(370, 308, 446, 385)
    bd_g.setColorAt(0.0, QColor(204, 180, 178))
    bd_g.setColorAt(0.6, QColor(248, 234, 216))
    bd_g.setColorAt(1.0, QColor(255, 224, 170))
    draw_disney_shape(p, blouse, bd_g, ink_color=INK_WARM, w_min=1.0, w_max=2.0, tension=0.24)

    corset = [(368, 372), (442, 370), (448, 422), (434, 488), (376, 484), (362, 424)]
    cor_g = QLinearGradient(362, 370, 448, 488)
    cor_g.setColorAt(0.0, QColor(68, 18, 44))
    cor_g.setColorAt(0.6, QColor(124, 26, 54))
    cor_g.setColorAt(1.0, QColor(218, 92, 78))
    draw_disney_shape(p, corset, cor_g,
                      shadow_polys=[[(362, 374), (394, 374), (392, 486), (376, 484)]],
                      shadow_color=QColor(38, 10, 28, 150),
                      rim_pts=[(442, 372), (448, 422), (434, 486)],
                      rim_color=(255, 214, 134, 215), ink_color=INK_WARM, w_min=1.1, w_max=2.2, tension=0.26)
    draw_tapered_ink(p, chain_from_polyline([(370, 372), (408, 376), (442, 370)]), w_min=1.4, w_max=2.8, color=(248, 202, 104, 235))
    draw_tapered_ink(p, chain_from_polyline([(376, 482), (408, 492), (434, 484)]), w_min=1.4, w_max=2.8, color=(248, 202, 104, 235))
    for ly in (392, 416, 440, 464):
        draw_tapered_ink(p, chain_from_polyline([(412, ly), (432, ly + 8)]), w_min=0.9, w_max=1.6, color=(252, 214, 122, 215))

    p.setPen(QPen(QColor(*INK_WARM), 1.3))
    p.setBrush(QColor(252, 206, 98))
    p.drawEllipse(QPointF(402, 322), 10.0, 8.0)
    p.setBrush(QColor(214, 48, 62))
    p.drawEllipse(QPointF(402, 322), 5.0, 4.0)

    # 4. NECK & GLEN KEANE 3/4 FACE + 3-FRAME BLINK
    neck = [(368, 258), (402, 260), (414, 318), (368, 312)]
    nk_g = QLinearGradient(368, 260, 414, 316)
    nk_g.setColorAt(0.0, QColor(208, 164, 152))
    nk_g.setColorAt(0.65, QColor(250, 214, 194))
    nk_g.setColorAt(1.0, QColor(255, 226, 180))
    draw_disney_shape(p, neck, nk_g,
                      shadow_polys=[[(368, 258), (402, 260), (396, 286), (368, 282)]],
                      shadow_color=QColor(156, 102, 106, 145), ink_color=INK_SKIN, w_min=0.9, w_max=1.8, tension=0.22)

    face = [
        (356, 184), (404, 178), (434, 194), (442, 214),
        (456, 232), (445, 240), (449, 247), (444, 252), (446, 258),
        (438, 272), (414, 276), (382, 262), (358, 236), (352, 208)
    ]
    fc_g = QLinearGradient(352, 180, 458, 274)
    fc_g.setColorAt(0.00, QColor(202, 156, 150))
    fc_g.setColorAt(0.50, QColor(252, 218, 198))
    fc_g.setColorAt(0.86, QColor(255, 234, 208))
    fc_g.setColorAt(1.00, QColor(255, 226, 156))
    draw_disney_shape(p, face, fc_g,
                      shadow_polys=[[(352, 196), (386, 196), (388, 264), (358, 236)]],
                      shadow_color=QColor(162, 108, 118, 105),
                      rim_pts=[(434, 196), (454, 232), (446, 256), (438, 271)],
                      rim_color=(255, 234, 168, 235), ink_color=INK_SKIN, w_min=0.9, w_max=1.9, tension=0.26)

    blush = QRadialGradient(420, 244, 16)
    blush.setColorAt(0.0, QColor(238, 128, 124, 92))
    blush.setColorAt(1.0, QColor(238, 128, 124, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(blush)
    p.drawEllipse(QPointF(420, 244), 16, 11)
    p.setBrush(QColor(216, 112, 112, 175))
    p.drawPath(poly_path([(436, 248), (448, 246), (446, 256), (438, 256)]))
    draw_tapered_ink(p, chain_from_polyline([(434, 250), (444, 251)]), w_min=0.7, w_max=1.4, color=(136, 56, 62, 225))

    if blink >= 0.9:
        # Closed serene Disney blink curve!
        draw_tapered_ink(p, chain_from_polyline([(405, 223), (423, 227), (440, 223)]), w_min=1.6, w_max=3.8, color=(38, 18, 20, 245))
        draw_tapered_ink(p, chain_from_polyline([(407, 223), (401, 220)]), w_min=0.8, w_max=1.8, color=(38, 18, 20, 235))
    else:
        p.setPen(Qt.PenStyle.NoPen)
        top_drop = blink * 9.0
        p.setBrush(QColor(254, 252, 248))
        p.drawPath(path_from_segments(chain_from_polyline([
            (408, 220 + top_drop * 0.4), (424, 211 + top_drop), (438, 216 + top_drop * 0.6), (436, 228), (416, 229)
        ], tension=0.35, closed=True), closed=True))
        ir_g = QRadialGradient(428.5, 220.5, 10.5)
        ir_g.setColorAt(0.00, QColor(42, 22, 12))
        ir_g.setColorAt(0.38, QColor(168, 92, 28))
        ir_g.setColorAt(0.76, QColor(246, 178, 62))
        ir_g.setColorAt(1.00, QColor(96, 48, 18))
        p.setBrush(ir_g)
        p.drawEllipse(QPointF(428.5, 220.5 + top_drop * 0.2), 7.8, 8.8 * (1.0 - blink * 0.45))
        p.setBrush(QColor(26, 14, 16))
        p.drawEllipse(QPointF(429.2, 220.0 + top_drop * 0.2), 3.6, 4.2 * (1.0 - blink * 0.45))
        if blink < 0.3:
            p.setBrush(QColor(255, 254, 248))
            p.drawEllipse(QPointF(432.2, 216.2), 3.1, 2.8)
            p.setBrush(QColor(255, 224, 134, 235))
            p.drawEllipse(QPointF(425.0, 225.2), 1.9, 1.5)
        draw_tapered_ink(p, chain_from_polyline([(408, 210 + top_drop * 0.5), (424, 205 + top_drop * 0.7), (438, 209 + top_drop * 0.5)]), w_min=0.6, w_max=1.3, color=INK_SKIN)
        draw_tapered_ink(p, chain_from_polyline([(404, 220 + top_drop * 0.4), (422, 210 + top_drop), (441, 215 + top_drop * 0.6)]), w_min=1.6, w_max=4.2, color=(38, 18, 20, 245))
        draw_tapered_ink(p, chain_from_polyline([(408, 218 + top_drop * 0.4), (401, 213 + top_drop * 0.4)]), w_min=0.8, w_max=2.0, color=(38, 18, 20, 240))
        draw_tapered_ink(p, chain_from_polyline([(415, 229), (435, 228)]), w_min=0.6, w_max=1.3, color=INK_SKIN)
    draw_tapered_ink(p, chain_from_polyline([(404, 203), (424, 196), (441, 201)]), w_min=1.1, w_max=2.6, color=(78, 34, 26, 238))

    # 5. CROWN HAIR & FLOWING SHOULDER LOCKS
    crown_hair = [
        (364, 262), (338, 236), (334, 196), (354, 158), (394, 146),
        (436, 158), (448, 186), (430, 192), (402, 182), (382, 202), (376, 234)
    ]
    ch_g = QLinearGradient(334, 146, 448, 262)
    ch_g.setColorAt(0.00, QColor(68, 24, 24))
    ch_g.setColorAt(0.52, QColor(128, 48, 34))
    ch_g.setColorAt(0.86, QColor(188, 86, 46))
    ch_g.setColorAt(1.00, QColor(255, 198, 108))
    draw_disney_shape(p, crown_hair, ch_g,
                      shadow_polys=[[(334, 196), (366, 178), (378, 244), (338, 236)]],
                      shadow_color=QColor(46, 16, 24, 135),
                      rim_pts=[(394, 148), (436, 160), (446, 186)],
                      rim_color=(255, 218, 132, 235), ink_color=INK_HAIR, w_min=1.1, w_max=2.4, tension=0.36)

    for lock_pts in [
        [(378, 196), (352, 238), (334, 304 + breeze * 0.3), (308 + breeze2 * 0.3, 368 + breeze * 0.5),
         (288 + breeze2 * 0.5, 424 + breeze * 0.7), (326, 390 + breeze * 0.4), (354, 326), (374, 264)],
        [(384, 204), (368, 250), (366, 304), (352 + breeze2 * 0.3, 356 + breeze * 0.4),
         (366, 324), (382, 272), (390, 228)],
    ]:
        draw_disney_shape(p, lock_pts, ch_g,
                          rim_pts=lock_pts[-3:], rim_color=(255, 214, 126, 205),
                          ink_color=INK_HAIR, w_min=0.9, w_max=1.9, tension=0.38)
    for hline in [
        [(360, 174), (396, 164), (432, 174)],
        [(348, 242), (332, 302), (308, 366 + breeze * 0.4)],
        [(304, 268), (272, 336), (222, 398 + breeze * 0.6)],
        [(432, 178), (446, 202), (444, 222)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(hline, tension=0.38),
                         w_min=0.8, w_max=2.6, color=(255, 218, 138, 195), shadow_dir=SHADOW_DIR)

    # 6. SEAMLESS OUTSTRETCHED ARM & GRACEFUL HAND LIFTING TOWARD HERO LANTERN
    dy = arm_lift
    arm_hand = [
        (498, 336 + dy * 0.3), (574, 294 + dy * 0.8), (602, 276 + dy), (624, 258 + dy), (628, 263 + dy),
        (610, 280 + dy), (632, 267 + dy), (634, 273 + dy), (612, 288 + dy),
        (629, 279 + dy), (630, 285 + dy), (606, 298 + dy),
        (586, 312 + dy * 0.8), (508, 358 + dy * 0.3)
    ]
    arm_g = QLinearGradient(498, 355, 632, 260)
    arm_g.setColorAt(0.0, QColor(224, 182, 168))
    arm_g.setColorAt(0.55, QColor(252, 220, 198))
    arm_g.setColorAt(1.0, QColor(255, 236, 184))
    draw_disney_shape(p, arm_hand, arm_g,
                      shadow_polys=[[(504, 348 + dy * 0.3), (586, 312 + dy * 0.8), (612, 294 + dy), (566, 308 + dy * 0.7)]],
                      shadow_color=QColor(166, 112, 114, 115),
                      rim_pts=[(504, 334 + dy * 0.3), (574, 294 + dy * 0.8), (602, 276 + dy), (624, 258 + dy)],
                      rim_color=(255, 238, 178, 240), ink_color=INK_SKIN, w_min=0.8, w_max=1.6, tension=0.22)
    draw_disney_shape(p, [(582, 290 + dy * 0.9), (598, 268 + dy), (605, 272 + dy), (594, 290 + dy * 0.9)],
                      QColor(255, 234, 198), ink_color=INK_SKIN, w_min=0.7, w_max=1.3, tension=0.28)

    sleeve = [(402, 342), (474, 342 + dy * 0.2), (522, 322 + dy * 0.35), (512, 366 + dy * 0.35), (452, 394 + dy * 0.15), (396, 382)]
    draw_disney_shape(p, sleeve, bd_g,
                      shadow_polys=[[(396, 368), (452, 394 + dy * 0.15), (512, 366 + dy * 0.35), (458, 368 + dy * 0.15)]],
                      shadow_color=QColor(138, 98, 118, 125),
                      rim_pts=[(402, 342), (474, 342 + dy * 0.2), (522, 322 + dy * 0.35)],
                      rim_color=(255, 232, 168, 235), ink_color=INK_WARM, w_min=1.1, w_max=2.2, tension=0.32)
    draw_tapered_ink(p, chain_from_polyline([(519, 324 + dy * 0.35), (515, 344 + dy * 0.35), (510, 364 + dy * 0.35)]),
                     w_min=1.6, w_max=3.2, color=(248, 204, 108, 235))

def draw_foreground_botanicals(p, t):
    p.setPen(Qt.PenStyle.NoPen)
    rng = random.Random(303)
    for i, gx in enumerate(list(range(10, 310, 14)) + list(range(980, 1275, 16))):
        h = rng.uniform(35, 92)
        lean = rng.uniform(-22, 28) + math.sin(t * 7.0 + i * 0.6) * 8.0
        base_y = H + 5
        pts = [(gx - 4, base_y), (gx + lean * 0.5, base_y - h * 0.55), (gx + lean, base_y - h),
               (gx + lean * 0.5 + 4, base_y - h * 0.55), (gx + 4, base_y)]
        p.setBrush(QColor(18, 14, 34, 235))
        p.drawPath(poly_path(pts))
        if rng.random() > 0.62:
            p.setBrush(QColor(255, 214, 134, 205))
            p.drawEllipse(QPointF(gx + lean, base_y - h), 3.6, 3.6)

def render_frame(f, out_path, cloud_img):
    t = f / float(TOTAL_FRAMES)
    zoom = 1.00 + 0.045 * t
    base = new_layer_image(W, H)
    p = make_painter(base)
    p.save()
    p.translate(W * 0.5, H * 0.5)
    p.scale(zoom, zoom)
    p.translate(-W * 0.5, -H * 0.5)

    draw_twilight_sky_and_clouds(p, t, cloud_img)
    draw_valley_castle_river(p, t)
    draw_lantern_river(p, t, foreground=False)
    draw_disney_heroine_b5(p, f)
    draw_lantern_river(p, t, foreground=True)
    draw_foreground_botanicals(p, t)
    p.restore()

    vg = QRadialGradient(W * 0.52, H * 0.44, W * 0.68)
    vg.setColorAt(0.00, QColor(0, 0, 0, 0))
    vg.setColorAt(0.68, QColor(14, 10, 30, 24))
    vg.setColorAt(1.00, QColor(8, 6, 22, 168))
    p.fillRect(0, 0, W, H, vg)
    p.end()

    hlx = 664.0 + t * 22.0 + math.sin(t * 6.0) * 6.0
    hly = 250.0 - t * 42.0 + math.cos(t * 5.0) * 4.0
    glow = new_layer_image(W, H)
    pg = make_painter(glow)
    pg.setPen(Qt.PenStyle.NoPen)
    for gx, gy, gr, col in [
        (hlx, hly, 265, QColor(255, 198, 100, 168)),
        (820, 340, 345, QColor(255, 174, 94, 84)),
        (430, 235, 165, QColor(255, 208, 126, 75)),
    ]:
        rg = QRadialGradient(gx, gy, gr)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        pg.setBrush(rg)
        pg.drawEllipse(QPointF(gx, gy), gr, gr)
    pg.end()

    base_rgb = qimage_to_rgba(base)[:, :, :3].astype(np.float32) / 255.0
    glow_arr = qimage_to_rgba(blur_qimage(glow, sigma=14.0))
    comp = screen_composite(base_rgb, glow_arr, opacity=0.68)
    comp = add_film_grain(comp, strength=0.015, seed=500 + f)

    out_rgba = np.ones((H, W, 4), dtype=np.uint8) * 255
    out_rgba[:, :, :3] = np.clip(comp * 255.0, 0, 255).astype(np.uint8)
    rgba_to_qimage(out_rgba).save(out_path, "PNG")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=8)
    ap.add_argument("--out-dir", type=str, default="frames_b")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    app = QGuiApplication(sys.argv)
    cloud_img = build_blurred_clouds_once()
    frames = [f for f in range(TOTAL_FRAMES) if f % args.num_shards == args.shard]
    for f in frames:
        render_frame(f, os.path.join(args.out_dir, f"frame_{f:04d}.png"), cloud_img)
    print(f"Track B shard {args.shard}/{args.num_shards} complete ({len(frames)} frames)")

if __name__ == "__main__":
    main()
