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
INK_WARM = (42, 22, 18, 245)      # Disney Renaissance warm sepia ink
INK_SOFT = (68, 34, 24, 215)      # Interior drapery/hair lineart
INK_SKIN = (115, 58, 42, 200)     # Delicate rose-brown facial contour
SHADOW_DIR = (-0.72, 0.58)        # Shadow on left/bottom since golden light is from upper-right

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

def draw_smooth_poly(painter, pts, fill_brush, outline_color=None, w_min=1.0, w_max=2.4):
    segs = chain_from_polyline(pts, tension=0.38, closed=True)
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
    grad = QLinearGradient(0, 0, 0, H * 0.72)
    grad.setColorAt(0.00, QColor(24, 30, 68))
    grad.setColorAt(0.24, QColor(58, 46, 98))
    grad.setColorAt(0.48, QColor(138, 72, 104))
    grad.setColorAt(0.72, QColor(224, 128, 92))
    grad.setColorAt(0.90, QColor(254, 194, 118))
    grad.setColorAt(1.00, QColor(255, 232, 168))
    p.fillRect(0, 0, W, H, grad)

    sun = QRadialGradient(930, 425, 390)
    sun.setColorAt(0.0, QColor(255, 248, 205, 230))
    sun.setColorAt(0.28, QColor(255, 212, 126, 165))
    sun.setColorAt(0.65, QColor(245, 138, 86, 65))
    sun.setColorAt(1.0, QColor(245, 138, 86, 0))
    p.fillRect(0, 0, W, H, sun)

    rng = random.Random(42)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(60):
        sx = rng.uniform(20, W - 20)
        sy = rng.uniform(12, 210)
        sr = rng.uniform(0.8, 2.0)
        alpha = int(rng.uniform(70, 210) * max(0.0, 1.0 - sy / 230.0))
        p.setBrush(QColor(255, 248, 224, alpha))
        p.drawEllipse(QPointF(sx, sy), sr, sr)
    p.end()
    return img

def build_clouds():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    rng = random.Random(108)

    cloud_banks = [
        (160, 135, 260, 58, QColor(102, 66, 118, 175), QColor(246, 162, 116, 170)),
        (520, 105, 310, 64, QColor(92, 60, 114, 170), QColor(248, 172, 122, 165)),
        (960, 148, 340, 72, QColor(124, 74, 114, 180), QColor(255, 198, 132, 195)),
        (310, 225, 290, 52, QColor(152, 86, 116, 170), QColor(255, 192, 128, 185)),
        (780, 232, 330, 54, QColor(168, 94, 112, 175), QColor(255, 210, 138, 210)),
        (1150, 240, 250, 48, QColor(158, 88, 110, 165), QColor(255, 206, 135, 195)),
    ]
    for cx, cy, cw, ch, top_col, rim_col in cloud_banks:
        for i in range(11):
            t = (i / 10.0) - 0.5
            px = cx + t * cw + rng.uniform(-16, 16)
            py = cy + (abs(t) * ch * 0.45) + rng.uniform(-12, 10)
            rx = cw * rng.uniform(0.14, 0.24)
            ry = ch * rng.uniform(0.45, 0.85)
            p.setBrush(top_col)
            p.drawEllipse(QPointF(px, py), rx, ry)
            p.setBrush(rim_col)
            p.drawEllipse(QPointF(px + 8, py + ry * 0.38), rx * 0.88, ry * 0.55)
    p.end()
    return img

def build_mountains_and_river():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    # Layer 1: Far misty lavender-blue alpine peaks (Catmull-Rom organic ridges)
    far_ridge = [
        (-40, 470), (80, 345), (175, 385), (295, 290), (410, 355),
        (540, 275), (670, 348), (795, 315), (920, 372), (1055, 288),
        (1180, 342), (1320, 305), (1320, 560), (-40, 560)
    ]
    far_grad = QLinearGradient(0, 270, 0, 520)
    far_grad.setColorAt(0.0, QColor(112, 82, 128, 225))
    far_grad.setColorAt(0.55, QColor(154, 106, 134, 215))
    far_grad.setColorAt(1.0, QColor(225, 164, 138, 195))
    draw_smooth_poly(p, far_ridge, far_grad)

    p.setBrush(QColor(255, 214, 152, 95))
    for rx, ry, rw, rh in [(295, 290, 58, 42), (540, 275, 66, 46), (1055, 288, 62, 40)]:
        rim = poly_path([(rx, ry), (rx + rw * 0.65, ry + rh), (rx + rw * 0.15, ry + rh * 0.72)])
        p.drawPath(rim)

    # Layer 2: Mid-distance indigo-violet valley slopes flanking the golden river
    mid_left = [
        (-40, 415), (120, 385), (275, 420), (445, 455), (600, 488),
        (735, 510), (735, 650), (-40, 650)
    ]
    ml_grad = QLinearGradient(0, 380, 0, 620)
    ml_grad.setColorAt(0.0, QColor(68, 56, 104, 245))
    ml_grad.setColorAt(1.0, QColor(42, 40, 76, 255))
    draw_smooth_poly(p, mid_left, ml_grad)

    mid_right = [
        (690, 505), (840, 465), (995, 418), (1145, 375), (1320, 345),
        (1320, 650), (690, 650)
    ]
    mr_grad = QLinearGradient(850, 345, 1150, 620)
    mr_grad.setColorAt(0.0, QColor(88, 64, 108, 245))
    mr_grad.setColorAt(0.5, QColor(64, 52, 92, 250))
    mr_grad.setColorAt(1.0, QColor(38, 36, 68, 255))
    draw_smooth_poly(p, mid_right, mr_grad)

    haze = QLinearGradient(0, 445, 0, 560)
    haze.setColorAt(0.0, QColor(255, 206, 148, 0))
    haze.setColorAt(0.5, QColor(255, 206, 148, 95))
    haze.setColorAt(1.0, QColor(255, 190, 128, 0))
    p.fillRect(0, 445, W, 115, haze)

    # Golden winding river reflecting twilight sunset
    river_pts = [
        (855, 468), (825, 482), (765, 502), (792, 526), (725, 558),
        (625, 608), (545, 675), (765, 675), (835, 604), (882, 552),
        (842, 518), (880, 488), (878, 468)
    ]
    riv_grad = QLinearGradient(740, 468, 700, 675)
    riv_grad.setColorAt(0.0, QColor(255, 236, 170, 235))
    riv_grad.setColorAt(0.35, QColor(248, 178, 112, 230))
    riv_grad.setColorAt(0.75, QColor(186, 110, 118, 225))
    riv_grad.setColorAt(1.0, QColor(96, 68, 108, 230))
    draw_smooth_poly(p, river_pts, riv_grad)

    rng = random.Random(77)
    for _ in range(34):
        ry = rng.uniform(478, 650)
        t = (ry - 478) / 172.0
        cx = 845 - t * 145 + math.sin(t * 7.5) * 32
        rw = rng.uniform(14, 48) * (0.45 + 0.75 * t)
        p.setBrush(QColor(255, 242, 188, int(rng.uniform(90, 200))))
        p.drawRoundedRect(QRectF(cx - rw * 0.5, ry, rw, rng.uniform(1.6, 3.2)), 1.5, 1.5)

    p.setBrush(QColor(34, 34, 62, 230))
    for tx in range(740, 1280, 13):
        t = (tx - 740) / 540.0
        base_y = 505 - t * 135 + math.sin(tx * 0.04) * 5
        th = rng.uniform(14, 28) * (0.65 + 0.5 * t)
        tw = th * 0.34
        tree = poly_path([(tx, base_y - th), (tx - tw, base_y + 4), (tx + tw, base_y + 4)])
        p.drawPath(tree)

    # Near cliff overlook on the left
    cliff_pts = [
        (-40, 565), (95, 558), (225, 574), (365, 594), (495, 624),
        (595, 672), (655, 740), (-40, 740)
    ]
    cl_grad = QLinearGradient(0, 555, 380, 720)
    cl_grad.setColorAt(0.0, QColor(52, 54, 72))
    cl_grad.setColorAt(0.45, QColor(32, 34, 54))
    cl_grad.setColorAt(1.0, QColor(18, 20, 36))
    draw_smooth_poly(p, cliff_pts, cl_grad, outline_color=(22, 18, 30, 200), w_min=1.2, w_max=2.4)

    grass_rim = chain_from_polyline([(10, 564), (115, 560), (245, 576), (385, 598), (505, 628)], tension=0.38)
    draw_tapered_ink(p, grass_rim, w_min=2.0, w_max=5.5, color=(242, 178, 108, 130), shadow_dir=SHADOW_DIR)

    for i in range(65):
        gx = rng.uniform(5, 540)
        t = gx / 540.0
        gy = 562 + t * 76 + rng.uniform(0, 38)
        gh = rng.uniform(14, 34)
        lean = rng.uniform(6, 18)
        blade = chain_from_polyline([(gx, gy), (gx + lean * 0.5, gy - gh * 0.55), (gx + lean, gy - gh)], tension=0.4)
        col = (44, 62, 58, 220) if i % 3 else (112, 92, 62, 210)
        draw_tapered_ink(p, blade, w_min=0.8, w_max=2.4, color=col, shadow_dir=SHADOW_DIR)
        if i % 7 == 0:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 224, 146, 215))
            p.drawEllipse(QPointF(gx + lean, gy - gh), 2.8, 2.8)

    p.end()
    return img

def draw_lantern(p, cx, cy, scale, glow_alpha=155):
    rad = 42 * scale
    halo = QRadialGradient(cx, cy, rad)
    halo.setColorAt(0.0, QColor(255, 232, 142, glow_alpha))
    halo.setColorAt(0.42, QColor(255, 166, 68, int(glow_alpha * 0.48)))
    halo.setColorAt(1.0, QColor(255, 130, 42, 0))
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
        p.setPen(QPen(QColor(168, 86, 36, 140), max(0.7, 0.9 * scale)))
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
    for i in range(75):
        t = i / 74.0
        lx = 480 + t * 760 + rng.uniform(-165, 165)
        ly = 560 - t * 505 + rng.uniform(-55, 55)
        sc = rng.uniform(0.28, 0.95) * (0.65 + 0.55 * (1.0 - abs(t - 0.5)))
        lanterns.append((sc, lx, ly))

    lanterns.sort(key=lambda x: x[0])
    for sc, lx, ly in lanterns:
        draw_lantern(p, lx, ly, sc, glow_alpha=int(120 + sc * 55))

    p.end()
    return img

def build_heroine():
    # STRICT BACK-TO-FRONT PAINTER ORDER — ZERO INK BLEED-THROUGH!
    img = new_layer_image(W, H)
    p = make_painter(img)

    # 1. FAR BILLOWING CRIMSON CLOAK (behind body, swept left by twilight breeze)
    cloak_back = [
        (308, 304), (242, 338), (174, 412), (118, 495), (96, 566),
        (168, 578), (244, 572), (326, 588), (376, 540), (355, 365)
    ]
    cb_grad = QLinearGradient(110, 320, 355, 580)
    cb_grad.setColorAt(0.0, QColor(126, 26, 38))
    cb_grad.setColorAt(0.55, QColor(94, 18, 30))
    cb_grad.setColorAt(1.0, QColor(64, 12, 24))
    draw_smooth_poly(p, cloak_back, cb_grad, outline_color=INK_WARM, w_min=1.3, w_max=2.8)

    fold_b1 = chain_from_polyline([(280, 350), (222, 440), (165, 558)], tension=0.38)
    draw_tapered_ink(p, fold_b1, w_min=0.9, w_max=2.1, color=(54, 12, 20, 175), shadow_dir=SHADOW_DIR)

    # 2. BACK FLOWING CHESTNUT-AUBURN HAIR (behind neck & shoulders)
    hair_back = [
        (338, 224), (288, 250), (235, 314), (192, 384), (226, 392),
        (272, 354), (318, 322), (356, 294)
    ]
    hb_grad = QLinearGradient(200, 230, 355, 390)
    hb_grad.setColorAt(0.0, QColor(112, 52, 30))
    hb_grad.setColorAt(0.6, QColor(78, 34, 20))
    hb_grad.setColorAt(1.0, QColor(54, 22, 14))
    draw_smooth_poly(p, hair_back, hb_grad, outline_color=INK_WARM, w_min=1.1, w_max=2.4)

    # 3. OPAQUE TEAL-EMERALD GOWN SKIRT (completely occludes back cloak behind it)
    skirt_pts = [
        (312, 412), (382, 410), (416, 495), (442, 608), (385, 622),
        (315, 616), (258, 604), (282, 502)
    ]
    sk_grad = QLinearGradient(265, 410, 442, 615)
    sk_grad.setColorAt(0.0, QColor(28, 84, 92))
    sk_grad.setColorAt(0.55, QColor(42, 118, 122))
    sk_grad.setColorAt(0.88, QColor(86, 158, 148))
    sk_grad.setColorAt(1.0, QColor(168, 194, 146))
    draw_smooth_poly(p, skirt_pts, sk_grad, outline_color=INK_WARM, w_min=1.3, w_max=2.7)

    for fpts in [
        [(334, 424), (324, 514), (306, 606)],
        [(360, 422), (368, 512), (376, 612)],
        [(382, 426), (404, 510), (422, 598)],
    ]:
        fseg = chain_from_polyline(fpts, tension=0.38)
        draw_tapered_ink(p, fseg, w_min=0.8, w_max=1.8, color=(22, 56, 64, 175), shadow_dir=SHADOW_DIR)

    # 4. OPAQUE FITTED VELVET BODICE & GOLDEN CORSET SASH
    bodice_pts = [
        (320, 306), (374, 310), (390, 355), (380, 416), (314, 416), (308, 356)
    ]
    bd_grad = QLinearGradient(308, 306, 392, 416)
    bd_grad.setColorAt(0.0, QColor(30, 74, 86))
    bd_grad.setColorAt(0.65, QColor(48, 108, 116))
    bd_grad.setColorAt(1.0, QColor(124, 154, 134))
    draw_smooth_poly(p, bodice_pts, bd_grad, outline_color=INK_WARM, w_min=1.2, w_max=2.4)

    sash_pts = [(312, 398), (382, 396), (384, 416), (311, 418)]
    sash_grad = QLinearGradient(312, 396, 384, 416)
    sash_grad.setColorAt(0.0, QColor(186, 132, 52))
    sash_grad.setColorAt(0.65, QColor(242, 196, 94))
    sash_grad.setColorAt(1.0, QColor(255, 232, 146))
    draw_smooth_poly(p, sash_pts, sash_grad, outline_color=INK_SOFT, w_min=0.9, w_max=1.8)

    # 5. NECK & DELICATE COLLARBONE
    neck_pts = [(338, 272), (366, 276), (368, 314), (332, 314)]
    nk_grad = QLinearGradient(332, 276, 368, 312)
    nk_grad.setColorAt(0.0, QColor(216, 162, 132))
    nk_grad.setColorAt(0.65, QColor(246, 198, 166))
    nk_grad.setColorAt(1.0, QColor(255, 224, 186))
    draw_smooth_poly(p, neck_pts, nk_grad, outline_color=INK_SKIN, w_min=0.9, w_max=1.8)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(168, 104, 86, 125))
    p.drawEllipse(QPointF(352, 286), 14, 7)

    # 6. FRONT CRIMSON CLOAK SHOULDER DRAPE & GOLD CLASP
    cloak_front = [
        (312, 304), (348, 312), (336, 358), (296, 442), (242, 524),
        (206, 514), (238, 414), (274, 336)
    ]
    cf_grad = QLinearGradient(210, 305, 348, 520)
    cf_grad.setColorAt(0.0, QColor(152, 32, 46))
    cf_grad.setColorAt(0.55, QColor(196, 46, 58))
    cf_grad.setColorAt(1.0, QColor(238, 114, 78))
    draw_smooth_poly(p, cloak_front, cf_grad, outline_color=INK_WARM, w_min=1.3, w_max=2.7)

    p.setPen(QPen(QColor(*INK_SOFT), 1.3))
    p.setBrush(QColor(248, 206, 98))
    p.drawEllipse(QPointF(346, 314), 6.5, 6.5)

    # 7. OUTSTRETCHED RIGHT ARM + CREAM PUFF SLEEVE + SCULPTED OPEN HAND
    sleeve_pts = [
        (358, 314), (392, 312), (434, 326), (428, 356), (382, 354), (354, 340)
    ]
    sl_grad = QLinearGradient(358, 312, 434, 354)
    sl_grad.setColorAt(0.0, QColor(224, 202, 184))
    sl_grad.setColorAt(0.6, QColor(250, 236, 214))
    sl_grad.setColorAt(1.0, QColor(255, 248, 224))
    draw_smooth_poly(p, sleeve_pts, sl_grad, outline_color=INK_SOFT, w_min=1.0, w_max=2.1)

    forearm_pts = [
        (424, 330), (478, 316), (512, 306), (516, 320), (480, 336), (424, 352)
    ]
    fa_grad = QLinearGradient(424, 316, 516, 344)
    fa_grad.setColorAt(0.0, QColor(226, 174, 144))
    fa_grad.setColorAt(0.65, QColor(250, 204, 172))
    fa_grad.setColorAt(1.0, QColor(255, 234, 194))
    draw_smooth_poly(p, forearm_pts, fa_grad, outline_color=INK_SKIN, w_min=0.9, w_max=1.8)

    # Sculpted open hand (palm + thumb + 4 distinct outstretched fingers)
    palm_pts = [(508, 306), (528, 298), (542, 306), (534, 320), (514, 320)]
    draw_smooth_poly(p, palm_pts, QColor(255, 218, 184), outline_color=INK_SKIN, w_min=0.8, w_max=1.5)
    thumb_pts = [(514, 305), (524, 291), (534, 289), (533, 297), (522, 306)]
    draw_smooth_poly(p, thumb_pts, QColor(255, 228, 192), outline_color=INK_SKIN, w_min=0.7, w_max=1.3)
    fingers = [
        [(528, 300), (549, 290), (557, 292), (554, 297), (534, 305)],
        [(534, 304), (557, 297), (563, 300), (559, 305), (537, 309)],
        [(535, 309), (555, 306), (559, 310), (554, 313), (535, 314)],
        [(532, 314), (548, 315), (551, 318), (546, 321), (530, 319)],
    ]
    for fpts in fingers:
        draw_smooth_poly(p, fpts, QColor(255, 224, 188), outline_color=INK_SKIN, w_min=0.65, w_max=1.2)

    # 8. EXPRESSIVE DISNEY 3/4 PROFILE HEAD & FACE
    head_pts = [
        (336, 218), (366, 210), (392, 224), (398, 246), (396, 264),
        (384, 282), (364, 290), (342, 282), (330, 256)
    ]
    face_grad = QLinearGradient(334, 220, 398, 280)
    face_grad.setColorAt(0.0, QColor(224, 170, 142))
    face_grad.setColorAt(0.55, QColor(252, 208, 178))
    face_grad.setColorAt(0.88, QColor(255, 226, 192))
    face_grad.setColorAt(1.0, QColor(255, 244, 206))
    draw_smooth_poly(p, head_pts, face_grad, outline_color=INK_SKIN, w_min=0.9, w_max=1.9)

    blush = QRadialGradient(378, 262, 13)
    blush.setColorAt(0.0, QColor(242, 128, 114, 115))
    blush.setColorAt(1.0, QColor(242, 128, 114, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(blush)
    p.drawEllipse(QPointF(378, 262), 13, 9)

    # Expressive Disney eye
    p.setBrush(QColor(255, 252, 248))
    p.drawEllipse(QPointF(382, 248), 8.2, 6.4)
    iris_grad = QRadialGradient(384, 248, 5.5)
    iris_grad.setColorAt(0.0, QColor(74, 42, 22))
    iris_grad.setColorAt(0.55, QColor(148, 86, 36))
    iris_grad.setColorAt(1.0, QColor(228, 162, 74))
    p.setBrush(iris_grad)
    p.drawEllipse(QPointF(384.5, 248), 4.8, 5.4)
    p.setBrush(QColor(26, 16, 14))
    p.drawEllipse(QPointF(385.2, 248), 2.3, 2.8)
    p.setBrush(QColor(255, 250, 220))
    p.drawEllipse(QPointF(386.6, 245.5), 1.9, 1.9)
    p.drawEllipse(QPointF(382.5, 250.5), 0.9, 0.9)

    lash = chain_from_polyline([(373, 247), (381, 241), (391, 244)], tension=0.4)
    draw_tapered_ink(p, lash, w_min=1.0, w_max=2.6, color=INK_WARM, shadow_dir=SHADOW_DIR)
    brow = chain_from_polyline([(373, 236), (383, 232), (392, 235)], tension=0.4)
    draw_tapered_ink(p, brow, w_min=0.8, w_max=1.9, color=(92, 42, 24, 220), shadow_dir=SHADOW_DIR)

    nose = chain_from_polyline([(394, 246), (401, 256), (396, 260)], tension=0.38)
    draw_tapered_ink(p, nose, w_min=0.7, w_max=1.4, color=INK_SKIN, shadow_dir=SHADOW_DIR)
    smile = chain_from_polyline([(386, 272), (392, 273), (397, 270)], tension=0.4)
    draw_tapered_ink(p, smile, w_min=0.8, w_max=1.5, color=(174, 78, 72, 225), shadow_dir=SHADOW_DIR)

    # 9. LAYERED FRONT WINDSWEPT CHESTNUT-AUBURN HAIR LOCKS
    hair_crown = [
        (332, 246), (324, 218), (344, 198), (376, 198), (398, 216),
        (392, 228), (368, 222), (350, 238), (344, 272), (322, 314),
        (268, 344), (242, 332), (288, 286), (320, 258)
    ]
    hc_grad = QLinearGradient(250, 198, 398, 336)
    hc_grad.setColorAt(0.0, QColor(92, 40, 22))
    hc_grad.setColorAt(0.55, QColor(148, 68, 34))
    hc_grad.setColorAt(0.88, QColor(208, 114, 52))
    hc_grad.setColorAt(1.0, QColor(255, 196, 108))
    draw_smooth_poly(p, hair_crown, hc_grad, outline_color=INK_WARM, w_min=1.1, w_max=2.4)

    for hpts in [
        [(366, 206), (342, 224), (318, 266), (274, 318)],
        [(382, 212), (356, 226), (332, 262), (296, 304)],
        [(348, 248), (326, 294), (284, 338), (246, 358)],
    ]:
        hseg = chain_from_polyline(hpts, tension=0.42)
        draw_tapered_ink(p, hseg, w_min=0.9, w_max=2.6, color=(246, 168, 92, 145), shadow_dir=SHADOW_DIR)

    p.end()
    return img

def build_hero_lantern_and_glow():
    img = new_layer_image(W, H)
    p = make_painter(img)
    draw_lantern(p, 594, 272, scale=2.15, glow_alpha=210)
    draw_lantern(p, 825, 192, scale=1.45, glow_alpha=175)
    draw_lantern(p, 472, 162, scale=1.12, glow_alpha=150)

    wash = QRadialGradient(585, 278, 260)
    wash.setColorAt(0.0, QColor(255, 236, 160, 88))
    wash.setColorAt(0.45, QColor(255, 184, 92, 42))
    wash.setColorAt(1.0, QColor(255, 150, 64, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(wash)
    p.drawEllipse(QPointF(585, 278), 260, 260)
    p.end()
    return img

def build_fg_bokeh():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    p.setBrush(QColor(22, 18, 34, 210))
    p.drawPath(poly_path([(-20, 740), (28, 632), (82, 658), (145, 740)]))
    p.drawPath(poly_path([(1110, 740), (1188, 622), (1256, 652), (1300, 740)]))

    for bx, by, br, ba in [
        (112, 625, 34, 95), (1085, 610, 44, 110),
        (1215, 485, 38, 100), (1180, 120, 28, 85),
        (72, 175, 24, 70), (960, 665, 32, 95),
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
    print("[Track B Cycle B2] Building Disney 2D Twilight Lantern Valley in Krita 6.0.1...", flush=True)
    doc = KritaCinemaDoc(W, H, title="TrackB_Disney2D_Cycle2")
    doc.add_qimage_layer("01_Sky_Twilight", build_sky(), blend="normal", opacity=255)
    clouds_node = doc.add_qimage_layer("02_Clouds_Gouache", build_clouds(), blend="normal", opacity=235)
    doc.apply_gaussian_blur(clouds_node, radius=11.0)
    doc.add_qimage_layer("03_Mountains_River_Cliff", build_mountains_and_river(), blend="normal", opacity=255)
    doc.add_qimage_layer("04_Lanterns_Mid", build_lanterns_mid(), blend="normal", opacity=255)
    doc.add_qimage_layer("05_Heroine_Disney2D", build_heroine(), blend="normal", opacity=255)
    doc.add_qimage_layer("06_Hero_Lantern_Glow", build_hero_lantern_and_glow(), blend="screen", opacity=245)
    bokeh_node = doc.add_qimage_layer("07_FG_Multiplane_Bokeh", build_fg_bokeh(), blend="normal", opacity=235)
    doc.apply_gaussian_blur(bokeh_node, radius=12.0)
    doc.add_film_grain_layer("08_Satsuei_FilmGrain", strength=8.0, seed=202, opacity=60)

    out_dir = "/root/krita_studio/out"
    os.makedirs(out_dir, exist_ok=True)
    kra_path = os.path.join(out_dir, "track_b_cycle2.kra")
    png_path = os.path.join(out_dir, "track_b_cycle2.png")
    doc.save_and_export(kra_path, png_path)
    print("RENDERED_B2_OK", os.path.getsize(kra_path), os.path.getsize(png_path), flush=True)
    sys.stdout.flush()
    os._exit(0)
