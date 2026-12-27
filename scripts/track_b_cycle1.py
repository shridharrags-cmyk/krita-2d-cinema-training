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
    chain_from_polyline, path_from_segments,
    draw_tapered_ink, draw_sumie_bristle_ribbon
)

W, H = 1280, 720

def paint_disney_twilight_sky():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Classic Disney Renaissance twilight sky (deep velvet indigo -> lavender -> rose -> warm apricot gold)
    grad = QLinearGradient(0, 0, 0, H * 0.78)
    grad.setColorAt(0.0, QColor(28, 30, 68))
    grad.setColorAt(0.28, QColor(68, 56, 108))
    grad.setColorAt(0.56, QColor(168, 96, 126))
    grad.setColorAt(0.80, QColor(238, 152, 114))
    grad.setColorAt(1.0, QColor(255, 214, 152))
    p.fillRect(0, 0, W, H, grad)

    # Soft twilight stars in upper sky
    rng = np.random.default_rng(202)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(75):
        sx = rng.uniform(0, W)
        sy = rng.uniform(0, H * 0.34)
        sr = rng.uniform(0.6, 1.8)
        p.setBrush(QColor(255, 245, 220, int(rng.uniform(45, 165))))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    # Warm horizon sunset glow (upper-right valley opening)
    sg = QRadialGradient(930, 445, 520)
    sg.setColorAt(0.0, QColor(255, 232, 168, 130))
    sg.setColorAt(0.45, QColor(248, 168, 118, 65))
    sg.setColorAt(1.0, QColor(180, 90, 110, 0))
    p.setBrush(sg)
    p.drawEllipse(QPointF(930, 445), 520, 320)

    # Painterly gouache twilight cloud banks (warm sunlit gold undersides + dusty plum crowns)
    cloud_banks = [
        (260, 165, 340, 42, 78), (670, 135, 420, 48, 82),
        (1060, 185, 360, 44, 88), (520, 265, 380, 38, 92),
        (950, 290, 440, 42, 105), (160, 285, 260, 32, 70),
    ]
    for cx, cy, span, hc, a in cloud_banks:
        for k in range(24):
            t = k / 23.0
            ox = (t - 0.5) * span + rng.uniform(-24, 24)
            oy = -math.sin(t * math.pi) * hc * 0.65 + rng.uniform(-10, 10)
            rw = rng.uniform(42, 95)
            rh = rng.uniform(16, 36)
            cg = QLinearGradient(cx + ox, cy + oy - rh, cx + ox, cy + oy + rh)
            cg.setColorAt(0.0, QColor(92, 68, 118, int(a * 0.85)))
            cg.setColorAt(0.55, QColor(218, 128, 132, a))
            cg.setColorAt(1.0, QColor(255, 206, 142, int(a * 0.95)))
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx + ox, cy + oy), rw, rh)
    p.end()
    return img

def paint_multiplane_valley():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)

    # 4 aerial-perspective mountain ridges
    ridges = [
        ([(0, 430), (190, 355), (390, 398), (610, 325), (840, 385), (1070, 310), (W, 365)],
         QColor(138, 102, 142, 210), QColor(96, 76, 122, 245)),
        ([(0, 475), (240, 415), (490, 458), (740, 392), (980, 442), (1190, 388), (W, 430)],
         QColor(92, 72, 114, 235), QColor(62, 54, 92, 255)),
        ([(0, 530), (300, 478), (580, 515), (860, 468), (1120, 504), (W, 472)],
         QColor(58, 52, 84, 245), QColor(36, 36, 62, 255)),
    ]
    for pts, ctop, cbot in ridges:
        mp = QPainterPath(); mp.moveTo(0, H)
        for rx, ry in pts: mp.lineTo(rx, ry)
        mp.lineTo(W, H); mp.closeSubpath()
        mg = QLinearGradient(0, 310, 0, H)
        mg.setColorAt(0.0, ctop); mg.setColorAt(1.0, cbot)
        p.setBrush(mg); p.drawPath(mp)

    # Winding golden-reflecting valley river
    riv = QPainterPath()
    riv.moveTo(760, 495)
    riv.cubicTo(850, 512, 720, 548, 865, 578)
    riv.cubicTo(980, 602, 1080, 645, 1180, H)
    riv.lineTo(940, H)
    riv.cubicTo(880, 640, 770, 595, 695, 565)
    riv.cubicTo(650, 545, 765, 518, 725, 498)
    riv.closeSubpath()
    rg = QLinearGradient(760, 495, 1040, H)
    rg.setColorAt(0.0, QColor(255, 206, 138, 195))
    rg.setColorAt(0.5, QColor(225, 148, 118, 160))
    rg.setColorAt(1.0, QColor(115, 78, 108, 120))
    p.setBrush(rg); p.drawPath(riv)

    # Golden valley mist layer between mountains
    rng = np.random.default_rng(309)
    for _ in range(16):
        mx = rng.uniform(320, W)
        my = rng.uniform(440, 570)
        rx = rng.uniform(160, 320)
        ry = rng.uniform(22, 48)
        mg = QRadialGradient(mx, my, rx)
        mg.setColorAt(0.0, QColor(255, 205, 152, 52))
        mg.setColorAt(1.0, QColor(180, 110, 120, 0))
        p.setBrush(mg); p.drawEllipse(QPointF(mx, my), rx, ry)
    p.end()
    return img

def draw_lantern(p, pg, x, y, scale, tilt_deg=0.0):
    """Draw a warm hand-painted floating paper sky lantern with candle core & golden halo."""
    w = 24.0 * scale
    h = 34.0 * scale
    # Soft outer golden glow on bloom layer
    rg = QRadialGradient(x, y, w * 2.8)
    rg.setColorAt(0.0, QColor(255, 212, 118, 155))
    rg.setColorAt(0.45, QColor(255, 156, 72, 65))
    rg.setColorAt(1.0, QColor(255, 110, 40, 0))
    pg.setPen(Qt.PenStyle.NoPen); pg.setBrush(rg)
    pg.drawEllipse(QPointF(x, y), w * 2.8, w * 2.8)

    p.save()
    p.translate(x, y); p.rotate(tilt_deg)
    # Lantern tapered paper body
    body = QPainterPath()
    body.moveTo(-w * 0.48, -h * 0.5)
    body.quadTo(-w * 0.58, 0, -w * 0.34, h * 0.5)
    body.lineTo(w * 0.34, h * 0.5)
    body.quadTo(w * 0.58, 0, w * 0.48, -h * 0.5)
    body.closeSubpath()
    bg = QRadialGradient(0, h * 0.15, h * 0.72)
    bg.setColorAt(0.0, QColor(255, 252, 224))
    bg.setColorAt(0.45, QColor(255, 198, 92))
    bg.setColorAt(0.85, QColor(232, 112, 48))
    bg.setColorAt(1.0, QColor(176, 68, 36))
    p.setPen(QPen(QColor(110, 46, 28, 190), max(0.7, 1.3 * scale)))
    p.setBrush(bg)
    p.drawPath(body)
    # Bottom open rim & bright candle spark
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 254, 240))
    p.drawEllipse(QPointF(0, h * 0.24), w * 0.16, h * 0.14)
    p.restore()

def paint_lantern_layers():
    far = new_layer_image(W, H)
    near = new_layer_image(W, H)
    glow = new_layer_image(W, H)
    pf, pn, pg = make_painter(far), make_painter(near), make_painter(glow)

    rng = np.random.default_rng(777)
    # 75 distant rising lanterns sweeping upward in a dreamy S-stream across the valley
    for i in range(75):
        t = i / 74.0
        lx = 480 + t * 760 + math.sin(t * 5.2) * 85 + rng.uniform(-110, 110)
        ly = 560 - t * 470 + rng.uniform(-65, 65)
        sc = rng.uniform(0.18, 0.55) * (0.65 + 0.5 * (1.0 - t))
        draw_lantern(pf, pg, lx, ly, sc, tilt_deg=rng.uniform(-7, 7))

    # 8 hero foreground lanterns drifting softly past camera
    for lx, ly, sc, tilt in [
        (685, 245, 0.95, -4), (825, 175, 1.15, 5), (985, 265, 1.05, -6),
        (1145, 145, 1.35, 4), (1095, 365, 0.88, -3), (760, 385, 0.82, 6),
        (560, 155, 0.78, -5), (1215, 295, 1.25, 3),
    ]:
        draw_lantern(pn, pg, lx, ly, sc, tilt_deg=tilt)

    pf.end(); pn.end(); pg.end()
    return far, near, glow

def paint_cliffside_fg():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Hero rocky cliff ledge on left third
    cliff_pts = [
        (0, 560), (145, 548), (285, 558), (425, 574), (495, 598),
        (540, 645), (585, H), (0, H)
    ]
    cpath = path_from_segments(chain_from_polyline(cliff_pts, tension=0.22, closed=True), closed=True)
    cg = QLinearGradient(0, 540, 520, H)
    cg.setColorAt(0.0, QColor(68, 54, 72))
    cg.setColorAt(0.35, QColor(42, 34, 52))
    cg.setColorAt(1.0, QColor(20, 18, 32))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(cg); p.drawPath(cpath)

    # Golden twilight rim highlight catching the cliff crest
    draw_tapered_ink(p, chain_from_polyline([(0, 560), (145, 548), (285, 558), (425, 574), (495, 598)]),
                     w_min=2.0, w_max=6.5, color=(248, 178, 118, 195))

    # Windswept cliffside grass & warm wildflowers
    rng = np.random.default_rng(412)
    for _ in range(110):
        gx = rng.uniform(0, 530)
        gy = 556 + (gx / 530.0) * 48 + rng.uniform(-6, 75)
        gh = rng.uniform(18, 46)
        lean = rng.uniform(12, 32)  # Wind blowing left -> right
        gsegs = chain_from_polyline([(gx, gy), (gx + lean * 0.45, gy - gh * 0.6), (gx + lean, gy - gh)])
        draw_tapered_ink(p, gsegs, w_min=0.9, w_max=2.8, color=(34, 28, 44, 235), taper_in=0.05, taper_out=0.65)
        if rng.random() < 0.22:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 206, 136, 220))
            p.drawEllipse(QPointF(gx + lean, gy - gh), 3.2, 2.6)
    p.end()
    return img

def paint_disney_heroine():
    """
    Classic Disney Renaissance 2D heroine standing gracefully on the cliffside,
    3/4 profile gazing right across the lantern valley, sweeping auburn hair & billowing crimson cloak.
    Warm espresso-sepia tapered pencil/ink linework (Disney CAPS style!).
    """
    base = new_layer_image(W, H)
    shad = new_layer_image(W, H)
    rim  = new_layer_image(W, H)
    ink  = new_layer_image(W, H)
    pb, ps, pr, pi = make_painter(base), make_painter(shad), make_painter(rim), make_painter(ink)
    sdir = (-0.82, 0.56)  # Warm golden lantern/sunset key light from right
    sepia_ink = (48, 24, 28, 255)

    # --- 1. BILLOWING CRIMSON VELVET CLOAK (GRACEFUL S-CURVE DRAPERY) ---
    cloak_pts = [
        (308, 304), (255, 326), (178, 368), (105, 428), (62, 495),
        (118, 522), (168, 502), (142, 558), (222, 566), (295, 554),
        (336, 510), (348, 390), (342, 316)
    ]
    cl_segs = chain_from_polyline(cloak_pts, tension=0.36, closed=True)
    cl_path = path_from_segments(cl_segs, closed=True)
    cl_grad = QLinearGradient(350, 305, 85, 560)
    cl_grad.setColorAt(0.0, QColor(196, 46, 58))
    cl_grad.setColorAt(0.45, QColor(148, 28, 44))
    cl_grad.setColorAt(1.0, QColor(86, 18, 34))
    pb.fillPath(cl_path, cl_grad)

    # Deep velvet shadow folds
    ps.save(); ps.setClipPath(cl_path)
    for fp in [
        [(312, 336), (235, 412), (125, 496), (156, 514), (262, 438), (330, 365)],
        [(324, 385), (258, 468), (168, 548), (206, 562), (288, 488), (336, 415)],
    ]:
        ps.fillPath(path_from_segments(chain_from_polyline(fp, closed=True), closed=True), QColor(56, 14, 36, 130))
    ps.restore()
    # Golden rim catching windward cloak crest
    draw_tapered_ink(pr, chain_from_polyline([(64, 493), (108, 428), (178, 368), (255, 326), (308, 304)]),
                     w_min=1.8, w_max=5.2, color=(255, 206, 134, 230))
    draw_tapered_ink(pi, cl_segs, w_min=1.2, w_max=3.2, color=sepia_ink, shadow_dir=sdir)
    for fpts in [
        [(315, 338), (238, 414), (132, 492)],
        [(326, 386), (262, 466), (178, 542)],
    ]:
        draw_tapered_ink(pi, chain_from_polyline(fpts), w_min=0.7, w_max=2.0, color=(64, 22, 32, 215))

    # --- 2. FLOWING FOREST-TEAL & CREAM RENAISSANCE GOWN ---
    skirt_pts = [
        (308, 414), (364, 412), (392, 488), (416, 564), (396, 578),
        (325, 576), (288, 562), (296, 485)
    ]
    sk_segs = chain_from_polyline(skirt_pts, tension=0.28, closed=True)
    sk_path = path_from_segments(sk_segs, closed=True)
    sk_grad = QLinearGradient(410, 415, 290, 575)
    sk_grad.setColorAt(0.0, QColor(58, 108, 102))
    sk_grad.setColorAt(0.55, QColor(34, 68, 72))
    sk_grad.setColorAt(1.0, QColor(22, 42, 52))
    pb.fillPath(sk_path, sk_grad)
    draw_tapered_ink(pr, chain_from_polyline([(364, 412), (392, 488), (415, 564)]), w_min=1.4, w_max=4.0, color=(255, 216, 148, 225))
    draw_tapered_ink(pi, sk_segs, w_min=1.1, w_max=2.8, color=sepia_ink, shadow_dir=sdir)
    for ppts in [[(336, 420), (355, 496), (370, 572)], [(318, 424), (324, 498), (326, 572)]]:
        draw_tapered_ink(pi, chain_from_polyline(ppts), w_min=0.7, w_max=1.8, color=(28, 40, 46, 200))

    # Fitted bodice + cream puff sleeve + graceful hand raised lightly toward lanterns
    bodice = [(316, 314), (356, 314), (368, 362), (362, 416), (310, 416), (308, 358)]
    bd_segs = chain_from_polyline(bodice, tension=0.25, closed=True)
    pb.fillPath(path_from_segments(bd_segs, closed=True), QColor(42, 78, 78))
    # Golden sash at waist
    sash = QPainterPath()
    sash.moveTo(308, 406); sash.lineTo(364, 405); sash.lineTo(365, 418); sash.lineTo(308, 419); sash.closeSubpath()
    pb.fillPath(sash, QColor(224, 174, 92))
    draw_tapered_ink(pi, bd_segs, w_min=1.0, w_max=2.4, color=sepia_ink, shadow_dir=sdir)

    # Graceful arm reaching slightly forward with open hand
    arm_pts = [(334, 326), (368, 352), (402, 376), (422, 372), (426, 382), (402, 390), (360, 374), (326, 348)]
    ar_segs = chain_from_polyline(arm_pts, tension=0.25, closed=True)
    pb.fillPath(path_from_segments(ar_segs, closed=True), QColor(246, 228, 208))
    # Cream puff shoulder sleeve
    pb.setBrush(QColor(246, 236, 218))
    pb.drawEllipse(QPointF(336, 332), 16, 18)
    draw_tapered_ink(pr, chain_from_polyline([(346, 328), (376, 354), (404, 374), (422, 372)]), w_min=1.0, w_max=2.6, color=(255, 224, 158, 220))
    draw_tapered_ink(pi, ar_segs, w_min=0.9, w_max=2.0, color=sepia_ink, shadow_dir=sdir)

    # Gold cloak clasp at collarbone
    pb.setBrush(QColor(246, 198, 96)); pb.setPen(Qt.PenStyle.NoPen)
    pb.drawEllipse(QPointF(346, 314), 6.5, 5.5)

    # --- 3. EXPRESSIVE DISNEY RENAISSANCE HEAD & PROFILE (WARM APPEAL) ---
    # Slender graceful neck
    neck = QPainterPath()
    neck.moveTo(328, 286); neck.lineTo(348, 286); neck.lineTo(352, 318); neck.lineTo(324, 316); neck.closeSubpath()
    pb.fillPath(neck, QColor(250, 218, 196))
    ps.fillPath(neck, QColor(145, 78, 86, 75))

    # Delicate Disney Renaissance 3/4 profile (soft forehead, slight upturned nose, gentle lips, delicate chin)
    face_pts = [
        (334, 234), (366, 238), (372, 254), (373, 262),
        (381, 270), (374, 274), (376, 280), (373, 285),
        (366, 294), (346, 292), (328, 276), (326, 252)
    ]
    fc_segs = chain_from_polyline(face_pts, tension=0.22, closed=True)
    pb.fillPath(path_from_segments(fc_segs, closed=True), QColor(254, 226, 206))
    # Soft warm rose blush + shadow on far cheek
    bg_blush = QRadialGradient(358, 274, 12)
    bg_blush.setColorAt(0.0, QColor(242, 142, 138, 85)); bg_blush.setColorAt(1.0, QColor(242, 142, 138, 0))
    pb.setBrush(bg_blush); pb.drawEllipse(QPointF(358, 274), 12, 9)
    # Golden lantern rim on brow, nose & chin
    draw_tapered_ink(pr, chain_from_polyline([(366, 238), (373, 258), (380, 270), (374, 284), (366, 294)]),
                     w_min=1.0, w_max=2.6, color=(255, 224, 152, 235))
    draw_tapered_ink(pi, fc_segs, w_min=0.8, w_max=1.9, color=(78, 36, 38, 255), shadow_dir=sdir)

    # Expressive luminous Disney eye with golden lantern catchlight
    sclera = QPainterPath()
    sclera.moveTo(352, 261); sclera.quadTo(362, 255, 370, 261); sclera.quadTo(362, 269, 353, 266); sclera.closeSubpath()
    pb.fillPath(sclera, QColor(255, 253, 250))
    ig = QRadialGradient(363, 262, 4.8)
    ig.setColorAt(0.0, QColor(242, 178, 92)); ig.setColorAt(0.55, QColor(124, 72, 42)); ig.setColorAt(1.0, QColor(48, 26, 22))
    pb.setBrush(ig); pb.drawEllipse(QPointF(363.2, 262.0), 4.3, 4.8)
    pb.setBrush(QColor(26, 14, 16)); pb.drawEllipse(QPointF(363.6, 262.2), 1.9, 2.2)
    pb.setBrush(QColor(255, 252, 236))
    pb.drawEllipse(QPointF(365.4, 260.0), 1.7, 1.4); pb.drawEllipse(QPointF(361.4, 264.2), 0.9, 0.9)
    # Sweeping Disney curved upper eyelash + soft arched brow + gentle smile
    draw_tapered_ink(pi, chain_from_polyline([(350, 261), (361, 255.5), (372, 260.5)]), w_min=1.3, w_max=2.8, color=(36, 18, 22, 255))
    draw_tapered_ink(pi, chain_from_polyline([(350, 251), (362, 248.5), (371, 252)]), w_min=0.9, w_max=2.0, color=(72, 34, 30, 245))
    draw_tapered_ink(pi, chain_from_polyline([(366, 282), (373, 281.5), (375, 280)]), w_min=0.8, w_max=1.6, color=(156, 68, 72, 240))

    # --- 4. FLOWING CHESTNUT-AUBURN WINDSWEPT HAIR (S-CURVE RIBBONS!) ---
    hair_mass = [
        (370, 244), (366, 228), (346, 218), (318, 224), (294, 244),
        (264, 278), (222, 314), (176, 336), (195, 354), (242, 346),
        (212, 382), (268, 376), (312, 334), (330, 294), (344, 254), (360, 244)
    ]
    hm_segs = chain_from_polyline(hair_mass, tension=0.35, closed=True)
    hm_path = path_from_segments(hm_segs, closed=True)
    hgrad = QLinearGradient(370, 220, 180, 380)
    hgrad.setColorAt(0.0, QColor(158, 76, 48))
    hgrad.setColorAt(0.5, QColor(98, 42, 34))
    hgrad.setColorAt(1.0, QColor(52, 22, 26))
    pb.fillPath(hm_path, hgrad)

    # Flowing loose windblown strands + golden hair sheen
    for st in [
        [(342, 226), (298, 256), (244, 298), (186, 326)],
        [(334, 244), (288, 288), (236, 338), (176, 366)],
        [(340, 264), (305, 312), (262, 358), (218, 382)],
    ]:
        draw_tapered_ink(pr, chain_from_polyline(st), w_min=1.0, w_max=3.4, color=(255, 206, 134, 185))
    draw_tapered_ink(pr, chain_from_polyline([(368, 242), (358, 224), (334, 220), (306, 232)]),
                     w_min=1.4, w_max=4.0, color=(255, 222, 152, 235))
    draw_tapered_ink(pi, hm_segs, w_min=1.0, w_max=2.8, color=sepia_ink, shadow_dir=sdir)

    pb.end(); ps.end(); pr.end(); pi.end()
    return base, shad, rim, ink

def run(args=None):
    kdoc = KritaCinemaDoc(W, H, "Disney2D_CycleB1")
    kdoc.add_qimage_layer("01_Bijutsu_Gouache_Sky", paint_disney_twilight_sky(), blend="normal", opacity=255)
    kdoc.add_qimage_layer("02_BG_Multiplane_Valley", paint_multiplane_valley(), blend="normal", opacity=255)

    far_l, near_l, glow_l = paint_lantern_layers()
    kdoc.add_qimage_layer("03_VFX_Far_Lanterns", far_l, blend="normal", opacity=255)
    kdoc.add_qimage_layer("04_BG_Hero_Cliffside", paint_cliffside_fg(), blend="normal", opacity=255)

    base, shad, rim, ink = paint_disney_heroine()
    kdoc.add_qimage_layer("05_Cel_Heroine_Base", base, blend="normal", opacity=255)
    kdoc.add_qimage_layer("06_Cel_Warm_Shadow", shad, blend="multiply", opacity=210)
    kdoc.add_qimage_layer("07_Cel_Golden_Rim", rim, blend="screen", opacity=235)
    kdoc.add_qimage_layer("08_Genga_Sepia_Lineart", ink, blend="normal", opacity=255)

    kdoc.add_qimage_layer("09_VFX_Near_Lanterns", near_l, blend="normal", opacity=255)
    bloom_node = kdoc.add_qimage_layer("10_Satsuei_Golden_Bloom", glow_l, blend="screen", opacity=225)
    kdoc.apply_gaussian_blur(bloom_node, radius=22.0)

    kdoc.add_film_grain_layer("11_Satsuei_FilmGrain", strength=8.5, seed=212, opacity=62)

    kra_out = "/root/krita_studio/out/track_b_cycle1.kra"
    png_out = "/root/krita_studio/out/track_b_cycle1.png"
    kdoc.save_and_export(kra_out, png_out)
    print("RENDERED_B1_OK", os.path.getsize(kra_out), os.path.getsize(png_out), flush=True)
    sys.stdout.flush()
    os._exit(0)
