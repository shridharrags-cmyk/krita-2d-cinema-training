import os, sys, math, random
import numpy as np
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QColor, QPainter, QPainterPath, QPen, QBrush,
    QLinearGradient, QRadialGradient
)
from krita_cinema_engine import (
    new_layer_image, make_painter,
    chain_from_polyline, path_from_segments,
    draw_tapered_ink, draw_sumie_bristle_ribbon,
    KritaCinemaDoc
)

W, H = 1280, 720
INK_WARM = (44, 24, 30, 235)
INK_SKIN = (118, 62, 58, 225)
INK_HAIR = (42, 18, 16, 238)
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
        draw_tapered_ink(p, r_segs, w_min=1.6, w_max=4.6, color=rim_color, shadow_dir=SHADOW_DIR)
    p.restore()
    if ink_color is not None:
        draw_tapered_ink(p, segs, w_min=w_min, w_max=w_max, color=ink_color, shadow_dir=SHADOW_DIR)
    return path

def build_twilight_gouache_sky():
    img = new_layer_image(W, H)
    p = make_painter(img)
    sky = QLinearGradient(0, 0, 0, H * 0.78)
    sky.setColorAt(0.00, QColor(14, 20, 56))
    sky.setColorAt(0.28, QColor(36, 36, 94))
    sky.setColorAt(0.56, QColor(98, 56, 118))
    sky.setColorAt(0.78, QColor(196, 102, 106))
    sky.setColorAt(0.93, QColor(246, 166, 106))
    sky.setColorAt(1.00, QColor(255, 218, 148))
    p.fillRect(0, 0, W, H, sky)

    # Warm horizon sunset bloom
    sun_g = QRadialGradient(930, 500, 480)
    sun_g.setColorAt(0.0, QColor(255, 218, 138, 130))
    sun_g.setColorAt(0.45, QColor(242, 136, 98, 65))
    sun_g.setColorAt(1.0, QColor(80, 40, 90, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(sun_g)
    p.drawRect(0, 0, W, H)

    # Twinkling evening stars in upper zenith
    rng = random.Random(404)
    for _ in range(95):
        sx = rng.uniform(20, W - 20)
        sy = rng.uniform(12, 260)
        r = rng.uniform(0.7, 2.0)
        a = int(rng.uniform(70, 220) * (1.0 - sy / 290.0))
        p.setBrush(QColor(255, 246, 224, max(20, a)))
        p.drawEllipse(QPointF(sx, sy), r, r)

    # Soft painterly gouache twilight clouds (underlit with rose-gold!)
    cloud_banks = [
        (240, 145, 210, 46, QColor(74, 52, 116, 110), QColor(238, 152, 128, 95)),
        (680, 115, 260, 54, QColor(68, 48, 110, 105), QColor(248, 168, 126, 105)),
        (1060, 165, 230, 48, QColor(86, 56, 118, 110), QColor(255, 188, 132, 115)),
        (480, 235, 195, 36, QColor(102, 64, 124, 95), QColor(255, 196, 138, 110)),
        (920, 265, 240, 42, QColor(116, 70, 126, 95), QColor(255, 206, 144, 120)),
    ]
    for cx, cy, rx, ry, c_top, c_bot in cloud_banks:
        for dx, dy, s in [(-0.45, 0.12, 0.62), (0.0, 0.0, 1.0), (0.48, 0.14, 0.68), (0.2, -0.18, 0.58)]:
            bx, by = cx + dx * rx, cy + dy * ry
            cg = QLinearGradient(bx, by - ry * s, bx, by + ry * s)
            cg.setColorAt(0.0, c_top)
            cg.setColorAt(0.72, c_bot)
            cg.setColorAt(1.0, QColor(c_bot.red(), c_bot.green(), c_bot.blue(), 0))
            p.setBrush(cg)
            p.drawEllipse(QPointF(bx, by), rx * s * 0.62, ry * s)
    p.end()
    return img

def build_gouache_valley_and_castle():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    # 1. Far misty lavender-rose mountain range
    far_mtn = [(-10, 560), (140, 430), (310, 455), (490, 355), (675, 425),
               (845, 340), (1035, 415), (1185, 348), (1295, 405), (1295, 725), (-10, 725)]
    fg = QLinearGradient(0, 340, 0, 580)
    fg.setColorAt(0.0, QColor(108, 74, 132))
    fg.setColorAt(0.55, QColor(142, 92, 138))
    fg.setColorAt(1.0, QColor(204, 132, 136))
    p.setBrush(fg)
    p.drawPath(poly_path(far_mtn))
    # Sunlit warm apricot facets on right-facing mountain slopes
    for facet in [
        [(490, 355), (560, 435), (675, 425)],
        [(845, 340), (920, 430), (1035, 415)],
        [(1185, 348), (1235, 425), (1295, 405)],
    ]:
        p.setBrush(QColor(238, 164, 132, 82))
        p.drawPath(poly_path(facet))

    # 2. DISTANT FAIRY-TALE DISNEY CASTLE SILHOUETTE on right-center cliff!
    cx, cy = 972, 378
    castle_col = QColor(62, 42, 92, 232)
    p.setBrush(castle_col)
    # Base cliff & keep
    p.drawPath(poly_path([(cx - 64, cy + 52), (cx - 48, cy + 8), (cx + 46, cy + 8), (cx + 68, cy + 52)]))
    # Central & flanking spires
    spires = [
        (cx - 38, cy + 12, 14, 34, 24),
        (cx - 18, cy + 8,  18, 46, 32),
        (cx,      cy + 6,  22, 62, 44),
        (cx + 22, cy + 10, 16, 44, 30),
        (cx + 40, cy + 14, 13, 30, 22),
    ]
    for sx, sy, sw, sh, roof_h in spires:
        p.drawRect(QRectF(sx - sw/2, sy - sh, sw, sh))
        p.drawPath(poly_path([(sx - sw*0.68, sy - sh), (sx, sy - sh - roof_h), (sx + sw*0.68, sy - sh)]))
    # Tiny golden twinkling castle windows
    p.setBrush(QColor(255, 226, 136, 235))
    for wx, wy in [(cx - 38, cy - 8), (cx - 18, cy - 16), (cx, cy - 26), (cx, cy - 12),
                   (cx + 22, cy - 14), (cx - 10, cy + 4), (cx + 12, cy + 4)]:
        p.drawEllipse(QPointF(wx, wy), 2.1, 3.0)

    # 3. Mid-valley misty glow band
    mist1 = QLinearGradient(0, 410, 0, 565)
    mist1.setColorAt(0.0, QColor(255, 198, 142, 0))
    mist1.setColorAt(0.5, QColor(255, 192, 144, 92))
    mist1.setColorAt(1.0, QColor(148, 92, 134, 0))
    p.setBrush(mist1)
    p.drawRect(0, 410, W, 160)

    # 4. Midground sculpted violet-indigo hills framing the winding river
    left_hill = [(-10, 470), (135, 438), (340, 492), (560, 548), (680, 620), (-10, 725)]
    lg = QLinearGradient(0, 438, 0, 680)
    lg.setColorAt(0.0, QColor(68, 48, 102))
    lg.setColorAt(1.0, QColor(34, 24, 58))
    p.setBrush(lg)
    p.drawPath(poly_path(left_hill))

    right_hill = [(640, 540), (850, 456), (1055, 428), (1295, 468), (1295, 725), (560, 725)]
    rg = QLinearGradient(640, 428, 1295, 725)
    rg.setColorAt(0.0, QColor(74, 52, 104))
    rg.setColorAt(0.5, QColor(44, 30, 72))
    rg.setColorAt(1.0, QColor(22, 16, 40))
    p.setBrush(rg)
    p.drawPath(poly_path(right_hill))

    # 5. SHIMMERING WINDING VALLEY RIVER reflecting twilight gold & lanterns!
    river = [
        (780, 502), (710, 522), (618, 558), (748, 608), (945, 658), (1120, 725),
        (825, 725), (640, 655), (508, 578), (632, 524), (748, 498)
    ]
    riv_g = QLinearGradient(600, 498, 950, 725)
    riv_g.setColorAt(0.0, QColor(255, 206, 136, 220))
    riv_g.setColorAt(0.45, QColor(238, 146, 122, 205))
    riv_g.setColorAt(1.0, QColor(98, 66, 124, 215))
    p.setBrush(riv_g)
    p.drawPath(path_from_segments(chain_from_polyline(river, tension=0.35, closed=True), closed=True))

    # Shimmering horizontal golden water-reflection ripples
    rng = random.Random(55)
    for _ in range(42):
        ry = rng.uniform(515, 705)
        rx = 650 + (ry - 515) * 1.15 + rng.uniform(-75, 75)
        rw = rng.uniform(18, 58)
        p.setBrush(QColor(255, 224, 152, int(rng.uniform(95, 195))))
        p.drawEllipse(QPointF(rx, ry), rw, rng.uniform(1.6, 3.2))

    # 6. FOREGROUND MOSSY OVERLOOK CLIFF (heroine stands here!)
    cliff = [(-20, 600), (140, 578), (345, 588), (528, 634), (625, 730), (-20, 730)]
    cl_g = QLinearGradient(0, 575, 450, 730)
    cl_g.setColorAt(0.0, QColor(52, 42, 74))
    cl_g.setColorAt(0.35, QColor(32, 26, 50))
    cl_g.setColorAt(1.0, QColor(14, 12, 26))
    draw_disney_shape(p, cliff, cl_g,
                      rim_pts=[(140, 578), (345, 588), (528, 634)],
                      rim_color=(255, 196, 128, 155), ink_color=(22, 16, 34, 210), w_min=1.2, w_max=2.4)
    p.end()
    return img

def draw_paper_lantern(p, cx, cy, scale, alpha=255, detailed=False):
    # Soft warm outer aura
    rad = 44.0 * scale
    ag = QRadialGradient(cx, cy, rad)
    ag.setColorAt(0.0, QColor(255, 214, 118, int(alpha * 0.65)))
    ag.setColorAt(0.5, QColor(255, 154, 68, int(alpha * 0.25)))
    ag.setColorAt(1.0, QColor(255, 120, 40, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(ag)
    p.drawEllipse(QPointF(cx, cy), rad, rad)

    w = 19.0 * scale
    h = 26.0 * scale
    # Tapered trapezoid paper lantern body
    body = [
        (cx - w * 0.86, cy - h * 0.50),
        (cx + w * 0.86, cy - h * 0.50),
        (cx + w * 0.62, cy + h * 0.50),
        (cx - w * 0.62, cy + h * 0.50),
    ]
    lg = QRadialGradient(cx, cy + h * 0.16, h * 0.85)
    lg.setColorAt(0.00, QColor(255, 252, 224, alpha))
    lg.setColorAt(0.42, QColor(255, 206, 102, alpha))
    lg.setColorAt(0.82, QColor(238, 128, 52, alpha))
    lg.setColorAt(1.00, QColor(186, 76, 36, alpha))
    p.setBrush(lg)
    p.drawPath(poly_path(body))

    if detailed:
        # Sun emblem + bamboo ribs + glowing bottom flame opening on Hero Lantern!
        p.setPen(QPen(QColor(138, 56, 26, 175), 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(poly_path(body))
        p.drawLine(QPointF(cx - w * 0.78, cy - h * 0.16), QPointF(cx + w * 0.78, cy - h * 0.16))
        p.drawLine(QPointF(cx - w * 0.70, cy + h * 0.18), QPointF(cx + w * 0.70, cy + h * 0.18))
        # Subtle golden sun crest
        p.setPen(QPen(QColor(255, 240, 172, 170), 1.4))
        p.drawEllipse(QPointF(cx, cy - h * 0.04), w * 0.28, w * 0.28)
        # Bottom dark rim & bright flame core
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(112, 46, 24, 210))
        p.drawEllipse(QPointF(cx, cy + h * 0.50), w * 0.62, h * 0.12)
        p.setBrush(QColor(255, 254, 232, 250))
        p.drawEllipse(QPointF(cx, cy + h * 0.44), w * 0.24, h * 0.14)

def build_lantern_river(foreground=False):
    img = new_layer_image(W, H)
    p = make_painter(img)
    rng = random.Random(909 if not foreground else 999)
    if not foreground:
        # 85+ rising paper lanterns sweeping diagonally up across the twilight valley!
        for i in range(92):
            t = i / 92.0
            lx = rng.uniform(460, 1260) if t > 0.25 else rng.uniform(60, 1240)
            ly = rng.uniform(25, 535)
            # Keep immediate hero face/hand zone clean for the hero lantern
            if 260 < lx < 620 and 120 < ly < 420:
                continue
            sc = rng.uniform(0.22, 0.88) * (0.55 + 0.65 * (1.0 - ly / 580.0))
            a = int(rng.uniform(165, 245))
            draw_paper_lantern(p, lx, ly, sc, alpha=a, detailed=(sc > 0.72))
    else:
        # Hero Paper Lantern floating gracefully right in front of her outstretched hand!
        draw_paper_lantern(p, 658.0, 252.0, 2.35, alpha=255, detailed=True)
        # 4 soft atmospheric foreground lanterns near frame edges for cinematic depth
        for lx, ly, sc, a in [
            (1165, 555, 1.55, 225),
            (108, 125, 1.15, 195),
            (1195, 138, 1.05, 205),
            (885, 625, 1.35, 215),
        ]:
            draw_paper_lantern(p, lx, ly, sc, alpha=a, detailed=True)
    p.end()
    return img

def build_disney_heroine_b4():
    # GLEN KEANE-INSPIRED 3/4 DISNEY RENAISSANCE HEROINE (~62% frame height!)
    img = new_layer_image(W, H)
    p = make_painter(img)

    # 1. CASCADING BACK HAIR (rich chestnut-auburn waves billowing behind shoulders!)
    back_hair = [
        (338, 220), (268, 268), (218, 355), (174, 445), (212, 488),
        (268, 456), (252, 522), (318, 492), (368, 412), (392, 265)
    ]
    bh_g = QLinearGradient(180, 220, 390, 510)
    bh_g.setColorAt(0.0, QColor(58, 22, 24))
    bh_g.setColorAt(0.55, QColor(98, 36, 30))
    bh_g.setColorAt(1.0, QColor(42, 16, 22))
    draw_disney_shape(p, back_hair, bh_g,
                      shadow_polys=[[(174, 445), (242, 358), (315, 480), (212, 488)]],
                      shadow_color=QColor(34, 14, 24, 150),
                      rim_pts=[(268, 268), (218, 355), (178, 442)],
                      rim_color=(244, 168, 96, 155), ink_color=INK_HAIR, w_min=1.2, w_max=2.6, tension=0.35)

    # 2. SWEEPING CRIMSON-BURGUNDY VELVET CLOAK (flowing down to cliff!)
    cloak = [
        (348, 304), (274, 344), (212, 456), (146, 615), (176, 735),
        (462, 735), (452, 540), (444, 396), (422, 312)
    ]
    ck_g = QLinearGradient(160, 310, 460, 730)
    ck_g.setColorAt(0.00, QColor(88, 20, 42))
    ck_g.setColorAt(0.50, QColor(148, 30, 52))
    ck_g.setColorAt(0.86, QColor(198, 52, 62))
    ck_g.setColorAt(1.00, QColor(246, 158, 96))
    draw_disney_shape(p, cloak, ck_g,
                      shadow_polys=[
                          [(274, 344), (212, 456), (146, 615), (235, 730), (312, 520), (344, 365)],
                          [(364, 425), (326, 608), (314, 735), (382, 735), (402, 560)],
                      ],
                      shadow_color=QColor(52, 12, 32, 155),
                      rim_pts=[(422, 316), (444, 398), (452, 540), (460, 720)],
                      rim_color=(255, 212, 134, 225), ink_color=INK_WARM, w_min=1.3, w_max=2.8, tension=0.28)
    # Gold embroidered trim along cloak edge
    draw_tapered_ink(p, chain_from_polyline([(416, 322), (438, 405), (444, 545), (452, 718)], tension=0.3),
                     w_min=2.0, w_max=4.2, color=(246, 198, 98, 225), shadow_dir=SHADOW_DIR)

    # 3. IVORY PEASANT BODICE & VELVET CORSET (visible at front 3/4 chest)
    bodice = [(376, 308), (434, 316), (446, 406), (438, 476), (374, 468), (366, 384)]
    bd_g = QLinearGradient(366, 308, 448, 475)
    bd_g.setColorAt(0.0, QColor(198, 174, 172))
    bd_g.setColorAt(0.6, QColor(246, 232, 214))
    bd_g.setColorAt(1.0, QColor(255, 222, 168))
    draw_disney_shape(p, bodice, bd_g,
                      shadow_polys=[[(366, 320), (398, 325), (394, 470), (374, 468)]],
                      shadow_color=QColor(126, 94, 114, 115),
                      ink_color=INK_WARM, w_min=1.1, w_max=2.2, tension=0.24)
    # Gold clasp brooch at cloak collar
    p.setPen(QPen(QColor(*INK_WARM), 1.4))
    p.setBrush(QColor(252, 206, 98))
    p.drawEllipse(QPointF(404, 324), 10.5, 8.5)
    p.setBrush(QColor(214, 48, 62))
    p.drawEllipse(QPointF(404, 324), 5.2, 4.2)

    # 4. GRACEFUL NECK & COLLARBONE
    neck = [(368, 258), (402, 260), (414, 318), (368, 312)]
    nk_g = QLinearGradient(368, 260, 414, 316)
    nk_g.setColorAt(0.0, QColor(208, 164, 152))
    nk_g.setColorAt(0.65, QColor(250, 214, 194))
    nk_g.setColorAt(1.0, QColor(255, 226, 180))
    draw_disney_shape(p, neck, nk_g,
                      shadow_polys=[[(368, 258), (402, 260), (396, 286), (368, 282)]],
                      shadow_color=QColor(156, 102, 106, 145),
                      ink_color=INK_SKIN, w_min=0.9, w_max=1.8, tension=0.22)

    # 5. GLEN KEANE-INSPIRED 3/4 DISNEY FACE (concave nose bridge, gentle lips, soft chin!)
    face = [
        (356, 184), (404, 178), (434, 194), (442, 214),
        (456, 232),  # delicate upturned Disney nose tip!
        (445, 240),  # philtrum
        (449, 247),  # soft upper lip
        (444, 252),  # parted lip valley
        (446, 258),  # lower lip
        (438, 272),  # soft rounded Disney chin!
        (414, 276), (382, 262), (358, 236), (352, 208)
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
                      rim_color=(255, 234, 168, 235),
                      ink_color=INK_SKIN, w_min=0.9, w_max=1.9, tension=0.26)

    # Soft rosy cheek blush
    blush = QRadialGradient(420, 244, 16)
    blush.setColorAt(0.0, QColor(238, 128, 124, 92))
    blush.setColorAt(1.0, QColor(238, 128, 124, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(blush)
    p.drawEllipse(QPointF(420, 244), 16, 11)

    # Warm rose-coral lip tint & gentle wonder smile
    p.setBrush(QColor(216, 112, 112, 175))
    p.drawPath(poly_path([(436, 248), (448, 246), (446, 256), (438, 256)]))
    draw_tapered_ink(p, chain_from_polyline([(434, 250), (444, 251)]), w_min=0.7, w_max=1.4, color=(136, 56, 62, 225))

    # LARGE LUMINOUS DISNEY AMBER-GOLD EYE (expressive wonder gazing up-right at hero lantern!)
    p.setPen(Qt.PenStyle.NoPen)
    # Sclera almond
    p.setBrush(QColor(254, 252, 248))
    p.drawPath(path_from_segments(chain_from_polyline([(408, 220), (424, 211), (438, 216), (436, 228), (416, 229)], tension=0.35, closed=True), closed=True))
    # Soft upper sclera shadow
    p.setBrush(QColor(178, 166, 192, 115))
    p.drawPath(poly_path([(408, 220), (424, 211), (438, 216), (437, 220), (411, 222)]))
    # Multi-ring warm amber-emerald-gold Disney iris
    ir_g = QRadialGradient(428.5, 220.5, 10.5)
    ir_g.setColorAt(0.00, QColor(42, 22, 12))
    ir_g.setColorAt(0.38, QColor(168, 92, 28))
    ir_g.setColorAt(0.76, QColor(246, 178, 62))
    ir_g.setColorAt(1.00, QColor(96, 48, 18))
    p.setBrush(ir_g)
    p.drawEllipse(QPointF(428.5, 220.5), 7.8, 8.8)
    # Pupil
    p.setBrush(QColor(26, 14, 16))
    p.drawEllipse(QPointF(429.2, 220.0), 3.6, 4.2)
    # Bright double Disney catchlights (warm white + golden lantern bounce!)
    p.setBrush(QColor(255, 254, 248))
    p.drawEllipse(QPointF(432.2, 216.2), 3.1, 2.8)
    p.setBrush(QColor(255, 224, 134, 235))
    p.drawEllipse(QPointF(425.0, 225.2), 1.9, 1.5)
    # Soft curved eyelid crease + lush swept dark-umber Disney eyelashes + expressive arched brow
    draw_tapered_ink(p, chain_from_polyline([(408, 210), (424, 205), (438, 209)]), w_min=0.6, w_max=1.3, color=INK_SKIN)
    draw_tapered_ink(p, chain_from_polyline([(404, 220), (422, 210), (441, 215)]), w_min=1.6, w_max=4.2, color=(38, 18, 20, 245))
    # Delicate upturned outer lash wing
    draw_tapered_ink(p, chain_from_polyline([(408, 218), (401, 213)]), w_min=0.8, w_max=2.0, color=(38, 18, 20, 240))
    draw_tapered_ink(p, chain_from_polyline([(415, 229), (435, 228)]), w_min=0.6, w_max=1.3, color=INK_SKIN)
    draw_tapered_ink(p, chain_from_polyline([(404, 203), (424, 196), (441, 201)]), w_min=1.1, w_max=2.6, color=(78, 34, 26, 238))

    # 6. CASCADING WAVY CHESTNUT-AUBURN FOREGROUND HAIR & GOLDEN RIM WISPS
    crown_hair = [
        (366, 262), (344, 244), (336, 202), (354, 162), (392, 148),
        (434, 158), (448, 186), (432, 192), (404, 182), (382, 198), (376, 232)
    ]
    ch_g = QLinearGradient(336, 148, 448, 262)
    ch_g.setColorAt(0.00, QColor(68, 24, 24))
    ch_g.setColorAt(0.52, QColor(126, 48, 34))
    ch_g.setColorAt(0.86, QColor(186, 86, 46))
    ch_g.setColorAt(1.00, QColor(255, 198, 108))
    draw_disney_shape(p, crown_hair, ch_g,
                      shadow_polys=[[(336, 202), (366, 178), (378, 244), (344, 244)]],
                      shadow_color=QColor(46, 16, 24, 135),
                      rim_pts=[(392, 150), (434, 160), (446, 186)],
                      rim_color=(255, 218, 132, 235), ink_color=INK_HAIR, w_min=1.1, w_max=2.4, tension=0.35)

    # Flowing side-lock ribbon sweeping gracefully down her left shoulder!
    side_lock = [
        (382, 192), (356, 236), (358, 294), (334, 356), (346, 412),
        (376, 372), (378, 308), (392, 250)
    ]
    draw_disney_shape(p, side_lock, ch_g,
                      rim_pts=[(382, 196), (390, 250), (378, 308), (374, 370)],
                      rim_color=(255, 210, 122, 210), ink_color=INK_HAIR, w_min=1.0, w_max=2.1, tension=0.35)
    # Silky hair sheen ribbons + windswept golden cheek wisps
    for hline in [
        [(360, 174), (396, 164), (432, 174)],
        [(356, 244), (362, 292), (346, 346)],
        [(434, 178), (448, 204), (444, 224)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(hline, tension=0.38),
                         w_min=0.9, w_max=2.8, color=(255, 216, 138, 195), shadow_dir=SHADOW_DIR)

    # 7. OUTSTRETCHED PUFFED IVORY SLEEVE + GRACEFUL DISNEY HAND REACHING TOWARD HERO LANTERN!
    sleeve = [(402, 344), (474, 346), (522, 326), (508, 368), (452, 396), (396, 384)]
    draw_disney_shape(p, sleeve, bd_g,
                      shadow_polys=[[(396, 368), (452, 396), (508, 368), (458, 370)]],
                      shadow_color=QColor(138, 98, 118, 125),
                      rim_pts=[(402, 344), (474, 346), (522, 326)],
                      rim_color=(255, 232, 168, 235), ink_color=INK_WARM, w_min=1.1, w_max=2.2, tension=0.32)
    forearm = [(512, 330), (576, 294), (586, 310), (520, 354)]
    draw_disney_shape(p, forearm, nk_g,
                      rim_pts=[(512, 330), (576, 294)], rim_color=(255, 234, 168, 240),
                      ink_color=INK_SKIN, w_min=0.9, w_max=1.8, tension=0.22)
    # Sculpted Disney hand & delicate upturned fingers bathed in lantern light!
    palm = [(574, 294), (602, 278), (612, 292), (586, 312)]
    draw_disney_shape(p, palm, QColor(255, 226, 194), ink_color=INK_SKIN, w_min=0.8, w_max=1.6, tension=0.28)
    for f_pts in [
        [(596, 280), (620, 260), (624, 266), (602, 286)],  # index finger
        [(602, 284), (628, 269), (630, 275), (606, 291)],  # middle finger
        [(606, 289), (626, 280), (628, 286), (608, 296)],  # ring finger
        [(586, 288), (598, 270), (604, 274), (592, 292)],  # graceful thumb
    ]:
        draw_disney_shape(p, f_pts, QColor(255, 234, 198), ink_color=INK_SKIN, w_min=0.7, w_max=1.3, tension=0.25)

    p.end()
    return img

def build_foreground_botanicals():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    rng = random.Random(303)
    # Silhouetted cliff grass & glowing golden-rim wildflowers along bottom left/right edges
    for gx in list(range(10, 310, 14)) + list(range(980, 1275, 16)):
        h = rng.uniform(35, 92)
        lean = rng.uniform(-22, 28)
        base_y = H + 5
        pts = [(gx - 4, base_y), (gx + lean * 0.5, base_y - h * 0.55), (gx + lean, base_y - h), (gx + lean * 0.5 + 4, base_y - h * 0.55), (gx + 4, base_y)]
        p.setBrush(QColor(18, 14, 34, 235))
        p.drawPath(poly_path(pts))
        if rng.random() > 0.62:
            p.setBrush(QColor(255, 214, 134, 205))
            p.drawEllipse(QPointF(gx + lean, base_y - h), 3.6, 3.6)
    p.end()
    return img

def build_disney_bloom_and_vignette():
    glow = new_layer_image(W, H)
    pg = make_painter(glow)
    pg.setPen(Qt.PenStyle.NoPen)
    for gx, gy, gr, col in [
        (658, 252, 260, QColor(255, 196, 98, 165)),
        (820, 340, 340, QColor(255, 172, 92, 82)),
        (430, 235, 160, QColor(255, 206, 124, 72)),
    ]:
        rg = QRadialGradient(gx, gy, gr)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        pg.setBrush(rg)
        pg.drawEllipse(QPointF(gx, gy), gr, gr)
    pg.end()

    vig = new_layer_image(W, H)
    pv = make_painter(vig)
    vg = QRadialGradient(W * 0.52, H * 0.44, W * 0.68)
    vg.setColorAt(0.00, QColor(0, 0, 0, 0))
    vg.setColorAt(0.68, QColor(14, 10, 30, 24))
    vg.setColorAt(1.00, QColor(8, 6, 22, 168))
    pv.fillRect(0, 0, W, H, vg)
    pv.end()
    return glow, vig

def run(args=None):
    print("=== Track B Cycle B4: 8.2+ Disney Renaissance Master ===")
    doc = KritaCinemaDoc(W, H, "TrackB_Cycle4_DisneyRenaissance_Master")
    doc.add_qimage_layer("01_Twilight_Gouache_Sky", build_twilight_gouache_sky(), "normal", 255)
    doc.add_qimage_layer("02_Valley_Castle_River", build_gouache_valley_and_castle(), "normal", 255)
    doc.add_qimage_layer("03_Lantern_River_BG", build_lantern_river(foreground=False), "normal", 255)
    doc.add_qimage_layer("04_Disney_Heroine_B4", build_disney_heroine_b4(), "normal", 255)
    doc.add_qimage_layer("05_Hero_Lantern_FG", build_lantern_river(foreground=True), "normal", 255)
    doc.add_qimage_layer("06_Botanical_FG", build_foreground_botanicals(), "normal", 255)
    glow, vig = build_disney_bloom_and_vignette()
    n_glow = doc.add_qimage_layer("07_Golden_Lantern_Bloom", glow, "screen", 172)
    doc.apply_gaussian_blur(n_glow, radius=26.0)
    doc.add_qimage_layer("08_Cinema_Vignette", vig, "normal", 255)
    doc.add_film_grain_layer("09_Film_Grain_35mm", strength=6.0, seed=414, opacity=45)

    out_dir = "/root/krita_studio/out"
    os.makedirs(out_dir, exist_ok=True)
    kra = os.path.join(out_dir, "track_b_cycle4.kra")
    png = os.path.join(out_dir, "track_b_cycle4.png")
    doc.save_and_export(kra, png)
    print(f"SAVED {kra} ({os.path.getsize(kra)} B) & {png} ({os.path.getsize(png)} B)")
    sys.stdout.flush()
    os._exit(0)
