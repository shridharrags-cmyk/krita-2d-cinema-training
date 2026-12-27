import os, sys, math, random
from PyQt6.QtGui import (
    QImage, QPainter, QColor, QPen, QBrush, QPainterPath,
    QLinearGradient, QRadialGradient
)
from PyQt6.QtCore import Qt, QPointF, QRectF
sys.path.insert(0, "/root/krita_studio")
from krita_cinema_engine import (
    KritaCinemaDoc, new_layer_image, make_painter,
    chain_from_polyline, path_from_segments, draw_tapered_ink
)

W, H = 1280, 720
INK_WARM = (44, 20, 18, 240)
INK_SOFT = (74, 36, 26, 205)
INK_SKIN = (122, 62, 46, 190)
SHADOW_DIR = (-0.75, 0.55)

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

def draw_smooth_poly(painter, pts, fill_brush, outline_color=None, w_min=0.9, w_max=2.2, tension=0.36):
    segs = chain_from_polyline(pts, tension=tension, closed=True)
    path = path_from_segments(segs, closed=True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill_brush)
    painter.drawPath(path)
    if outline_color is not None:
        draw_tapered_ink(painter, segs, w_min=w_min, w_max=w_max,
                         color=outline_color, shadow_dir=SHADOW_DIR)

def build_sky():
    img = new_layer_image(W, H)
    p = make_painter(img)
    grad = QLinearGradient(0, 0, 0, H * 0.78)
    grad.setColorAt(0.00, QColor(20, 24, 58))
    grad.setColorAt(0.22, QColor(52, 40, 92))
    grad.setColorAt(0.46, QColor(128, 66, 102))
    grad.setColorAt(0.70, QColor(218, 122, 92))
    grad.setColorAt(0.88, QColor(252, 188, 118))
    grad.setColorAt(1.00, QColor(255, 224, 156))
    p.fillRect(0, 0, W, H, grad)

    # Golden twilight glow behind the valley opening
    sun = QRadialGradient(910, 430, 440)
    sun.setColorAt(0.0, QColor(255, 246, 202, 220))
    sun.setColorAt(0.32, QColor(255, 204, 122, 145))
    sun.setColorAt(0.68, QColor(242, 134, 88, 55))
    sun.setColorAt(1.0, QColor(242, 134, 88, 0))
    p.fillRect(0, 0, W, H, sun)

    # Delicate twilight stars
    rng = random.Random(42)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(70):
        sx = rng.uniform(15, W - 15)
        sy = rng.uniform(10, 225)
        sr = rng.uniform(0.6, 1.7)
        alpha = int(rng.uniform(55, 195) * max(0.0, 1.0 - sy / 235.0))
        p.setBrush(QColor(255, 248, 228, alpha))
        p.drawEllipse(QPointF(sx, sy), sr, sr)
    p.end()
    return img

def build_clouds():
    # Velvety, sweeping horizontal gouache twilight clouds (NO caterpillar scallops!)
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    rng = random.Random(303)

    # Broad horizontal cloud decks painted with soft radial-gradient puffs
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
            px = cx + t * span + rng.uniform(-22, 22)
            py = cy - math.cos(t * math.pi) * ch * 0.45 + rng.uniform(-8, 8)
            rx = rng.uniform(55, 125) * (1.0 - 0.35 * abs(t))
            ry = rng.uniform(14, 30) * (1.0 - 0.25 * abs(t))

            # Soft violet crown
            rg1 = QRadialGradient(px, py - ry * 0.2, rx)
            rg1.setColorAt(0.0, top_c)
            rg1.setColorAt(1.0, QColor(top_c.red(), top_c.green(), top_c.blue(), 0))
            p.setBrush(rg1)
            p.drawEllipse(QPointF(px, py - ry * 0.2), rx, ry * 1.3)

            # Warm sunlit apricot underside
            rg2 = QRadialGradient(px + 12, py + ry * 0.45, rx * 0.92)
            rg2.setColorAt(0.0, rim_c)
            rg2.setColorAt(1.0, QColor(rim_c.red(), rim_c.green(), rim_c.blue(), 0))
            p.setBrush(rg2)
            p.drawEllipse(QPointF(px + 12, py + ry * 0.45), rx * 0.92, ry * 0.85)
    p.end()
    return img

def build_mountains_and_river():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    # Layer 1: Far misty alpine mountains (extends safely to y=740!)
    far_ridge = [
        (-40, 465), (90, 342), (185, 386), (315, 286), (435, 358),
        (560, 272), (690, 352), (815, 316), (935, 376), (1075, 284),
        (1195, 344), (1320, 304), (1320, 740), (-40, 740)
    ]
    far_grad = QLinearGradient(0, 270, 0, 560)
    far_grad.setColorAt(0.0, QColor(108, 78, 126, 230))
    far_grad.setColorAt(0.5, QColor(152, 102, 132, 225))
    far_grad.setColorAt(1.0, QColor(214, 152, 134, 215))
    draw_smooth_poly(p, far_ridge, far_grad)

    # Soft warm sunlit alpine slopes on right faces of peaks
    for px, py, w1, h1 in [(315, 286, 75, 55), (560, 272, 85, 62), (1075, 284, 82, 58)]:
        sg = QLinearGradient(px, py, px + w1, py + h1)
        sg.setColorAt(0.0, QColor(255, 220, 162, 105))
        sg.setColorAt(1.0, QColor(255, 200, 142, 0))
        p.setBrush(sg)
        p.drawPath(poly_path([(px, py), (px + w1, py + h1), (px + w1 * 0.22, py + h1 * 0.78)]))

    # Layer 2: Mid-distance valley slopes — EXTENDED ALL THE WAY TO y=740 (zero sky leak!)
    mid_left = [
        (-40, 412), (125, 384), (295, 422), (465, 456), (625, 492),
        (755, 518), (755, 740), (-40, 740)
    ]
    ml_grad = QLinearGradient(0, 384, 0, 720)
    ml_grad.setColorAt(0.0, QColor(64, 54, 102, 250))
    ml_grad.setColorAt(0.55, QColor(42, 38, 74, 255))
    ml_grad.setColorAt(1.0, QColor(26, 26, 52, 255))
    draw_smooth_poly(p, mid_left, ml_grad)

    mid_right = [
        (680, 514), (835, 472), (985, 424), (1145, 378), (1320, 344),
        (1320, 740), (680, 740)
    ]
    mr_grad = QLinearGradient(850, 344, 1180, 720)
    mr_grad.setColorAt(0.0, QColor(82, 60, 106, 250))
    mr_grad.setColorAt(0.45, QColor(54, 46, 86, 255))
    mr_grad.setColorAt(1.0, QColor(24, 24, 48, 255))
    draw_smooth_poly(p, mid_right, mr_grad)

    # Organic undulating pine forest canopy silhouette along right valley ridge (NO picket fence!)
    rng = random.Random(909)
    forest_pts = [(695, 535)]
    tx = 700
    while tx <= 1300:
        t = (tx - 700) / 600.0
        ridge_y = 512 - t * 145
        peak_h = rng.uniform(10, 34) * (0.55 + 0.65 * t) * (0.65 + 0.55 * math.sin(tx * 0.025) ** 2)
        forest_pts.append((tx, ridge_y - peak_h))
        forest_pts.append((tx + rng.uniform(6, 12), ridge_y - peak_h * rng.uniform(0.25, 0.55)))
        tx += rng.uniform(12, 22)
    forest_pts.extend([(1320, 740), (695, 740)])
    f_grad = QLinearGradient(700, 350, 1280, 720)
    f_grad.setColorAt(0.0, QColor(34, 34, 66, 245))
    f_grad.setColorAt(1.0, QColor(18, 20, 42, 255))
    p.setBrush(f_grad)
    p.drawPath(poly_path(forest_pts))

    # Golden mist hovering in the river valley
    haze = QLinearGradient(0, 445, 0, 585)
    haze.setColorAt(0.0, QColor(255, 204, 146, 0))
    haze.setColorAt(0.45, QColor(255, 204, 146, 82))
    haze.setColorAt(1.0, QColor(255, 184, 126, 0))
    p.fillRect(0, 445, W, 140, haze)

    # Winding twilight river reflecting sunset + golden lanterns (extends cleanly to y=740)
    river_pts = [
        (852, 474), (824, 488), (764, 508), (792, 534), (724, 568),
        (618, 624), (535, 740), (775, 740), (848, 626), (892, 562),
        (848, 524), (882, 492), (878, 474)
    ]
    riv_grad = QLinearGradient(750, 474, 690, 730)
    riv_grad.setColorAt(0.00, QColor(255, 232, 166, 235))
    riv_grad.setColorAt(0.30, QColor(246, 174, 112, 230))
    riv_grad.setColorAt(0.68, QColor(168, 102, 116, 225))
    riv_grad.setColorAt(1.00, QColor(78, 56, 94, 235))
    draw_smooth_poly(p, river_pts, riv_grad)

    # Soft painterly lantern reflections & water ripples on the river
    for _ in range(38):
        ry = rng.uniform(484, 710)
        t = (ry - 484) / 226.0
        cx = 842 - t * 155 + math.sin(t * 7.2) * 28
        rw = rng.uniform(18, 64) * (0.35 + 0.85 * t)
        rg = QRadialGradient(cx, ry, rw * 0.55)
        rg.setColorAt(0.0, QColor(255, 238, 176, int(rng.uniform(75, 155))))
        rg.setColorAt(1.0, QColor(255, 210, 130, 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(cx, ry), rw * 0.55, rng.uniform(2.0, 4.5))

    # Near cliff overlook on the left (dark indigo earth + warm golden rim grass)
    cliff_pts = [
        (-40, 568), (95, 560), (225, 574), (365, 594), (495, 626),
        (595, 674), (665, 740), (-40, 740)
    ]
    cl_grad = QLinearGradient(0, 555, 380, 735)
    cl_grad.setColorAt(0.0, QColor(48, 50, 70))
    cl_grad.setColorAt(0.45, QColor(28, 30, 50))
    cl_grad.setColorAt(1.0, QColor(14, 16, 32))
    draw_smooth_poly(p, cliff_pts, cl_grad, outline_color=(20, 16, 28, 180), w_min=1.0, w_max=2.2)

    grass_rim = chain_from_polyline([(10, 566), (115, 562), (245, 576), (385, 598), (505, 630)], tension=0.38)
    draw_tapered_ink(p, grass_rim, w_min=2.0, w_max=5.5, color=(246, 182, 112, 135), shadow_dir=SHADOW_DIR)

    for i in range(72):
        gx = rng.uniform(5, 555)
        t = gx / 555.0
        gy = 564 + t * 78 + rng.uniform(0, 42)
        gh = rng.uniform(14, 36)
        lean = rng.uniform(7, 20)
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

def build_lanterns_mid():
    img = new_layer_image(W, H)
    p = make_painter(img)
    rng = random.Random(2026)

    lanterns = []
    for i in range(80):
        t = i / 79.0
        lx = 470 + t * 775 + rng.uniform(-165, 165)
        ly = 565 - t * 515 + rng.uniform(-52, 52)
        sc = rng.uniform(0.28, 0.96) * (0.65 + 0.55 * (1.0 - abs(t - 0.5)))
        lanterns.append((sc, lx, ly))

    lanterns.sort(key=lambda x: x[0])
    for sc, lx, ly in lanterns:
        draw_lantern(p, lx, ly, sc, glow_alpha=int(120 + sc * 55))

    p.end()
    return img

def build_heroine():
    # Refined Disney Renaissance heroine proportions (graceful 1:6.5 stature, flowing S-curve cloak & layered hair)
    img = new_layer_image(W, H)
    p = make_painter(img)

    # 1. FAR BILLOWING CRIMSON CLOAK (graceful S-curve trailing in twilight wind)
    cloak_back = [
        (322, 306), (255, 344), (176, 412), (102, 488), (74, 562),
        (134, 586), (218, 574), (312, 594), (376, 548), (358, 368)
    ]
    cb_grad = QLinearGradient(85, 315, 360, 585)
    cb_grad.setColorAt(0.0, QColor(136, 26, 40))
    cb_grad.setColorAt(0.55, QColor(98, 18, 32))
    cb_grad.setColorAt(1.0, QColor(62, 12, 24))
    draw_smooth_poly(p, cloak_back, cb_grad, outline_color=INK_WARM, w_min=1.2, w_max=2.6)

    for fpts in [
        [(295, 348), (224, 434), (144, 568)],
        [(316, 368), (268, 466), (222, 570)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(fpts, tension=0.38), w_min=0.8, w_max=1.9,
                         color=(52, 10, 20, 175), shadow_dir=SHADOW_DIR)

    # 2. BACK FLOWING CHESTNUT-AUBURN HAIR LOCKS (layered undulating ribbons)
    hair_back = [
        (348, 224), (294, 248), (236, 306), (174, 376), (196, 398),
        (246, 372), (298, 336), (352, 294)
    ]
    hb_grad = QLinearGradient(180, 228, 355, 395)
    hb_grad.setColorAt(0.0, QColor(118, 54, 30))
    hb_grad.setColorAt(0.6, QColor(80, 34, 20))
    hb_grad.setColorAt(1.0, QColor(52, 20, 14))
    draw_smooth_poly(p, hair_back, hb_grad, outline_color=INK_WARM, w_min=1.0, w_max=2.2)

    # 3. OPAQUE FLOWING TEAL-EMERALD GOWN SKIRT (flared Disney A-line silhouette)
    skirt_pts = [
        (322, 412), (376, 410), (416, 492), (452, 608), (392, 628),
        (316, 622), (242, 604), (284, 502)
    ]
    sk_grad = QLinearGradient(250, 412, 452, 620)
    sk_grad.setColorAt(0.00, QColor(24, 78, 88))
    sk_grad.setColorAt(0.52, QColor(38, 114, 120))
    sk_grad.setColorAt(0.86, QColor(86, 158, 148))
    sk_grad.setColorAt(1.00, QColor(186, 204, 148))
    draw_smooth_poly(p, skirt_pts, sk_grad, outline_color=INK_WARM, w_min=1.2, w_max=2.6)

    for fpts in [
        [(336, 424), (318, 514), (294, 610)],
        [(356, 422), (362, 514), (370, 618)],
        [(374, 424), (402, 512), (428, 602)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(fpts, tension=0.38), w_min=0.8, w_max=1.8,
                         color=(20, 52, 60, 175), shadow_dir=SHADOW_DIR)

    # 4. SLENDER FITTED VELVET BODICE & GOLDEN CORSET SASH
    bodice_pts = [
        (332, 308), (374, 312), (386, 354), (376, 414), (322, 414), (318, 356)
    ]
    bd_grad = QLinearGradient(318, 308, 386, 414)
    bd_grad.setColorAt(0.0, QColor(28, 72, 84))
    bd_grad.setColorAt(0.65, QColor(46, 108, 116))
    bd_grad.setColorAt(1.0, QColor(134, 162, 138))
    draw_smooth_poly(p, bodice_pts, bd_grad, outline_color=INK_WARM, w_min=1.1, w_max=2.3)

    sash_pts = [(321, 398), (378, 396), (380, 414), (320, 416)]
    sash_grad = QLinearGradient(320, 396, 380, 415)
    sash_grad.setColorAt(0.0, QColor(186, 132, 52))
    sash_grad.setColorAt(0.65, QColor(246, 200, 96))
    sash_grad.setColorAt(1.0, QColor(255, 236, 152))
    draw_smooth_poly(p, sash_pts, sash_grad, outline_color=INK_SOFT, w_min=0.8, w_max=1.7)

    # 5. GRACEFUL SLENDER NECK
    neck_pts = [(346, 274), (368, 276), (370, 314), (340, 314)]
    nk_grad = QLinearGradient(340, 276, 370, 312)
    nk_grad.setColorAt(0.0, QColor(216, 162, 134))
    nk_grad.setColorAt(0.65, QColor(248, 200, 168))
    nk_grad.setColorAt(1.0, QColor(255, 226, 188))
    draw_smooth_poly(p, neck_pts, nk_grad, outline_color=INK_SKIN, w_min=0.8, w_max=1.6)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(168, 104, 86, 120))
    p.drawEllipse(QPointF(357, 286), 11, 5.5)

    # 6. DRAPED FRONT CRIMSON CLOAK CAPELET (sculpted shoulder fold, NOT a sausage!)
    cloak_front = [
        (320, 306), (354, 312), (344, 344), (312, 414), (254, 492),
        (188, 536), (176, 512), (226, 424), (274, 342)
    ]
    cf_grad = QLinearGradient(180, 306, 354, 526)
    cf_grad.setColorAt(0.0, QColor(148, 30, 44))
    cf_grad.setColorAt(0.52, QColor(198, 48, 60))
    cf_grad.setColorAt(0.90, QColor(238, 110, 74))
    cf_grad.setColorAt(1.0, QColor(255, 178, 108))
    draw_smooth_poly(p, cloak_front, cf_grad, outline_color=INK_WARM, w_min=1.1, w_max=2.5)

    # Flowing S-fold highlight inside front cloak
    cf_fold = chain_from_polyline([(334, 324), (294, 404), (222, 498)], tension=0.38)
    draw_tapered_ink(p, cf_fold, w_min=0.9, w_max=2.4, color=(248, 152, 98, 130), shadow_dir=SHADOW_DIR)

    p.setPen(QPen(QColor(*INK_SOFT), 1.2))
    p.setBrush(QColor(250, 208, 100))
    p.drawEllipse(QPointF(352, 314), 5.8, 5.8)

    # 7. OUTSTRETCHED RIGHT ARM + CREAM PUFF SLEEVE + SCULPTED OPEN HAND
    sleeve_pts = [
        (362, 314), (392, 312), (432, 326), (426, 354), (384, 352), (358, 338)
    ]
    sl_grad = QLinearGradient(360, 312, 432, 354)
    sl_grad.setColorAt(0.0, QColor(224, 202, 184))
    sl_grad.setColorAt(0.6, QColor(250, 236, 214))
    sl_grad.setColorAt(1.0, QColor(255, 248, 224))
    draw_smooth_poly(p, sleeve_pts, sl_grad, outline_color=INK_SOFT, w_min=0.9, w_max=1.9)

    forearm_pts = [
        (422, 330), (476, 316), (512, 305), (516, 318), (480, 334), (422, 350)
    ]
    fa_grad = QLinearGradient(422, 316, 516, 344)
    fa_grad.setColorAt(0.0, QColor(226, 174, 144))
    fa_grad.setColorAt(0.65, QColor(250, 204, 172))
    fa_grad.setColorAt(1.0, QColor(255, 234, 194))
    draw_smooth_poly(p, forearm_pts, fa_grad, outline_color=INK_SKIN, w_min=0.8, w_max=1.6)

    palm_pts = [(508, 305), (528, 297), (542, 305), (534, 318), (514, 318)]
    draw_smooth_poly(p, palm_pts, QColor(255, 218, 184), outline_color=INK_SKIN, w_min=0.75, w_max=1.4)
    thumb_pts = [(514, 304), (524, 290), (534, 288), (533, 296), (522, 305)]
    draw_smooth_poly(p, thumb_pts, QColor(255, 228, 192), outline_color=INK_SKIN, w_min=0.65, w_max=1.2)
    for fpts in [
        [(528, 299), (549, 289), (557, 291), (554, 296), (534, 304)],
        [(534, 303), (557, 296), (563, 299), (559, 304), (537, 308)],
        [(535, 308), (555, 305), (559, 309), (554, 312), (535, 313)],
        [(532, 313), (548, 314), (551, 317), (546, 320), (530, 318)],
    ]:
        draw_smooth_poly(p, fpts, QColor(255, 224, 188), outline_color=INK_SKIN, w_min=0.6, w_max=1.15)

    # 8. REFINED DISNEY 3/4 PROFILE HEAD (more delicate jaw & 1:6.5 scale)
    head_pts = [
        (344, 222), (370, 215), (392, 228), (397, 247), (395, 263),
        (384, 279), (366, 286), (348, 278), (338, 255)
    ]
    face_grad = QLinearGradient(340, 222, 397, 278)
    face_grad.setColorAt(0.0, QColor(224, 170, 142))
    face_grad.setColorAt(0.55, QColor(252, 208, 178))
    face_grad.setColorAt(0.88, QColor(255, 226, 192))
    face_grad.setColorAt(1.0, QColor(255, 246, 208))
    draw_smooth_poly(p, head_pts, face_grad, outline_color=INK_SKIN, w_min=0.85, w_max=1.75)

    blush = QRadialGradient(379, 260, 12)
    blush.setColorAt(0.0, QColor(242, 128, 114, 110))
    blush.setColorAt(1.0, QColor(242, 128, 114, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(blush)
    p.drawEllipse(QPointF(379, 260), 12, 8.5)

    # Expressive Disney eye
    p.setBrush(QColor(255, 252, 248))
    p.drawEllipse(QPointF(383, 248), 7.6, 6.0)
    iris_grad = QRadialGradient(385, 248, 5.2)
    iris_grad.setColorAt(0.0, QColor(74, 42, 22))
    iris_grad.setColorAt(0.55, QColor(148, 86, 36))
    iris_grad.setColorAt(1.0, QColor(228, 162, 74))
    p.setBrush(iris_grad)
    p.drawEllipse(QPointF(385.2, 248), 4.5, 5.0)
    p.setBrush(QColor(26, 16, 14))
    p.drawEllipse(QPointF(385.8, 248), 2.1, 2.6)
    p.setBrush(QColor(255, 250, 220))
    p.drawEllipse(QPointF(387.0, 245.6), 1.8, 1.8)
    p.drawEllipse(QPointF(383.2, 250.2), 0.85, 0.85)

    draw_tapered_ink(p, chain_from_polyline([(375, 247), (382, 242), (391, 244)], tension=0.4),
                     w_min=0.9, w_max=2.4, color=INK_WARM, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(375, 237), (384, 233), (392, 236)], tension=0.4),
                     w_min=0.7, w_max=1.7, color=(92, 42, 24, 220), shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(393, 247), (400, 256), (395, 260)], tension=0.38),
                     w_min=0.65, w_max=1.3, color=INK_SKIN, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(386, 270), (391, 271), (396, 268)], tension=0.4),
                     w_min=0.75, w_max=1.4, color=(174, 78, 72, 225), shadow_dir=SHADOW_DIR)

    # 9. LAYERED FLOWING FRONT HAIR LOCKS + WINDSWEPT WISPS
    hair_crown = [
        (338, 246), (332, 220), (350, 204), (378, 204), (397, 219),
        (391, 229), (370, 225), (356, 240), (348, 272), (324, 314),
        (264, 352), (228, 344), (278, 294), (322, 260)
    ]
    hc_grad = QLinearGradient(232, 204, 397, 348)
    hc_grad.setColorAt(0.0, QColor(92, 40, 22))
    hc_grad.setColorAt(0.55, QColor(152, 70, 34))
    hc_grad.setColorAt(0.88, QColor(214, 118, 54))
    hc_grad.setColorAt(1.0, QColor(255, 198, 110))
    draw_smooth_poly(p, hair_crown, hc_grad, outline_color=INK_WARM, w_min=1.0, w_max=2.2)

    # Secondary swept ribbon lock over shoulder
    lock2 = [(350, 260), (332, 312), (292, 356), (254, 376), (276, 336), (318, 292)]
    draw_smooth_poly(p, lock2, hc_grad, outline_color=INK_SOFT, w_min=0.8, w_max=1.8)

    # Golden hair highlights & fine windswept wisps
    for hpts in [
        [(368, 210), (346, 228), (320, 268), (270, 326)],
        [(382, 216), (358, 230), (334, 266), (294, 316)],
        [(246, 346), (212, 368), (180, 378)],
        [(264, 368), (232, 392), (204, 404)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(hpts, tension=0.42), w_min=0.7, w_max=2.3,
                         color=(248, 174, 96, 155), shadow_dir=SHADOW_DIR)

    p.end()
    return img

def build_hero_lantern_and_glow():
    img = new_layer_image(W, H)
    p = make_painter(img)
    draw_lantern(p, 594, 272, scale=2.15, glow_alpha=210)
    draw_lantern(p, 825, 192, scale=1.45, glow_alpha=175)
    draw_lantern(p, 472, 162, scale=1.12, glow_alpha=150)

    wash = QRadialGradient(585, 278, 265)
    wash.setColorAt(0.0, QColor(255, 236, 160, 92))
    wash.setColorAt(0.45, QColor(255, 184, 92, 44))
    wash.setColorAt(1.0, QColor(255, 150, 64, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(wash)
    p.drawEllipse(QPointF(585, 278), 265, 265)
    p.end()
    return img

def build_fg_bokeh():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    p.setBrush(QColor(18, 16, 32, 215))
    p.drawPath(poly_path([(-20, 740), (26, 636), (80, 662), (145, 740)]))
    p.drawPath(poly_path([(1115, 740), (1192, 626), (1258, 656), (1300, 740)]))

    for bx, by, br, ba in [
        (112, 625, 34, 92), (1085, 610, 44, 108),
        (1215, 485, 38, 98), (1180, 120, 28, 82),
        (72, 175, 24, 68), (960, 665, 32, 92),
    ]:
        bg = QRadialGradient(bx, by, br)
        bg.setColorAt(0.0, QColor(255, 232, 148, ba))
        bg.setColorAt(0.65, QColor(255, 176, 78, int(ba * 0.65)))
        bg.setColorAt(1.0, QColor(255, 150, 56, 0))
        p.setBrush(bg)
        p.drawEllipse(QPointF(bx, by), br, br)
    p.end()
    return img

def run(args=None):
    print("[Track B Cycle B3] Building polished Disney 2D Twilight Lantern Valley in Krita 6.0.1...", flush=True)
    doc = KritaCinemaDoc(W, H, title="TrackB_Disney2D_Cycle3")
    doc.add_qimage_layer("01_Sky_Twilight", build_sky(), blend="normal", opacity=255)
    clouds_node = doc.add_qimage_layer("02_Clouds_Gouache", build_clouds(), blend="normal", opacity=230)
    doc.apply_gaussian_blur(clouds_node, radius=22.0)
    doc.add_qimage_layer("03_Mountains_River_Cliff", build_mountains_and_river(), blend="normal", opacity=255)
    doc.add_qimage_layer("04_Lanterns_Mid", build_lanterns_mid(), blend="normal", opacity=255)
    doc.add_qimage_layer("05_Heroine_Disney2D", build_heroine(), blend="normal", opacity=255)
    doc.add_qimage_layer("06_Hero_Lantern_Glow", build_hero_lantern_and_glow(), blend="screen", opacity=245)
    bokeh_node = doc.add_qimage_layer("07_FG_Multiplane_Bokeh", build_fg_bokeh(), blend="normal", opacity=230)
    doc.apply_gaussian_blur(bokeh_node, radius=14.0)
    doc.add_film_grain_layer("08_Satsuei_FilmGrain", strength=8.0, seed=203, opacity=58)

    out_dir = "/root/krita_studio/out"
    os.makedirs(out_dir, exist_ok=True)
    kra_path = os.path.join(out_dir, "track_b_cycle3.kra")
    png_path = os.path.join(out_dir, "track_b_cycle3.png")
    doc.save_and_export(kra_path, png_path)
    print("RENDERED_B3_OK", os.path.getsize(kra_path), os.path.getsize(png_path), flush=True)
    sys.stdout.flush()
    os._exit(0)
