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
    draw_tapered_ink, draw_sumie_bristle_ribbon, smooth_noise_2d
)

W, H = 1280, 720

def paint_sky_and_moon():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Deep ufotable night sky gradient
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.0, QColor(7, 13, 30))
    grad.setColorAt(0.45, QColor(15, 32, 58))
    grad.setColorAt(0.82, QColor(24, 56, 78))
    grad.setColorAt(1.0, QColor(12, 26, 40))
    p.fillRect(0, 0, W, H, grad)

    # Moon atmospheric halo
    mx, my = 975.0, 165.0
    for r, col in [
        (380, QColor(70, 160, 210, 26)),
        (240, QColor(120, 210, 245, 48)),
        (145, QColor(185, 240, 255, 85)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    # Crisp full moon disc with subtle craters
    mgrad = QRadialGradient(mx - 18, my - 18, 92)
    mgrad.setColorAt(0.0, QColor(252, 255, 255))
    mgrad.setColorAt(0.75, QColor(225, 246, 255))
    mgrad.setColorAt(1.0, QColor(175, 222, 245))
    p.setBrush(mgrad)
    p.drawEllipse(QPointF(mx, my), 78, 78)

    # Wispy painted moonlit clouds
    rng = np.random.default_rng(11)
    for cx, cy, rx, ry, a in [
        (280, 140, 220, 34, 34), (620, 195, 260, 40, 38),
        (920, 240, 280, 36, 48), (1120, 125, 190, 28, 32),
        (460, 290, 310, 44, 28), (820, 320, 250, 38, 35)
    ]:
        for k in range(6):
            ox = rng.uniform(-rx * 0.45, rx * 0.45)
            oy = rng.uniform(-ry * 0.35, ry * 0.35)
            srx = rx * rng.uniform(0.35, 0.72)
            sry = ry * rng.uniform(0.45, 0.85)
            cg = QRadialGradient(cx + ox, cy + oy - sry * 0.3, srx)
            cg.setColorAt(0.0, QColor(150, 210, 235, a))
            cg.setColorAt(0.6, QColor(36, 72, 102, int(a * 0.7)))
            cg.setColorAt(1.0, QColor(15, 30, 52, 0))
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx + ox, cy + oy), srx, sry)
    p.end()
    return img

def draw_bamboo_stalk(p, x_bot, x_top, w, color, rim_color=None, seed=1):
    rng = np.random.default_rng(seed)
    n_seg = 7
    pts = []
    for i in range(n_seg + 1):
        t = i / n_seg
        x = x_bot + (x_top - x_bot) * t + math.sin(t * 2.5 + seed) * 6.0
        y = H + 20 - (H + 60) * t
        pts.append((x, y))
    for i in range(n_seg):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        sw = w * (1.0 - 0.16 * (i / n_seg))
        path = QPainterPath()
        path.moveTo(x0 - sw * 0.5, y0)
        path.lineTo(x1 - sw * 0.48, y1)
        path.lineTo(x1 + sw * 0.48, y1)
        path.lineTo(x0 + sw * 0.5, y0)
        path.closeSubpath()
        grad = QLinearGradient(x0 - sw * 0.5, y0, x0 + sw * 0.5, y0)
        grad.setColorAt(0.0, color.darker(145))
        grad.setColorAt(0.55, color)
        grad.setColorAt(1.0, rim_color if rim_color else color.lighter(125))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawPath(path)
        # Culm node ring
        p.setPen(QPen(color.darker(180), max(1.5, sw * 0.14)))
        p.drawLine(QPointF(x1 - sw * 0.55, y1), QPointF(x1 + sw * 0.55, y1))
        if rim_color:
            p.setPen(QPen(rim_color, max(1.0, sw * 0.08)))
            p.drawLine(QPointF(x1 - sw * 0.45, y1 - 2.0), QPointF(x1 + sw * 0.52, y1 - 2.0))
        # Bamboo leaf cluster at upper nodes
        if i >= 2 and rng.random() < 0.78:
            side = 1 if rng.random() < 0.5 else -1
            for li in range(int(rng.integers(3, 6))):
                ang = (0.35 + li * 0.28) * side + rng.uniform(-0.15, 0.15)
                llen = sw * rng.uniform(3.2, 6.2)
                lx = x1 + math.sin(ang) * llen
                ly = y1 + math.cos(ang) * llen * 0.65
                mx = (x1 + lx) * 0.5 + side * 8
                my = (y1 + ly) * 0.5 - 6
                leaf = QPainterPath()
                leaf.moveTo(x1, y1)
                leaf.quadTo(mx, my - 5, lx, ly)
                leaf.quadTo(mx, my + 5, x1, y1)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(color.darker(115))
                p.drawPath(leaf)

def paint_bamboo_bg():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Distant misty mountain ridge
    mpath = QPainterPath()
    mpath.moveTo(0, H)
    ridge = [(0, 490), (180, 430), (390, 470), (610, 405), (840, 455), (1080, 395), (1280, 445), (1280, H)]
    for x, y in ridge:
        mpath.lineTo(x, y)
    mpath.closeSubpath()
    mgrad = QLinearGradient(0, 390, 0, H)
    mgrad.setColorAt(0.0, QColor(19, 44, 64, 215))
    mgrad.setColorAt(1.0, QColor(9, 20, 34, 255))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(mgrad)
    p.drawPath(mpath)

    # Far misty bamboo layer
    far_specs = [
        (70, 95, 14), (155, 140, 12), (240, 258, 16), (345, 330, 11),
        (760, 742, 13), (840, 862, 15), (925, 910, 12), (1065, 1085, 16), (1170, 1150, 14)
    ]
    for idx, (xb, xt, bw) in enumerate(far_specs):
        draw_bamboo_stalk(p, xb, xt, bw, QColor(20, 52, 68, 175), QColor(78, 150, 180, 150), seed=idx + 10)

    # Midground hero bamboo stalks
    mid_specs = [
        (38, 18, 30), (125, 152, 24), (1120, 1095, 28), (1228, 1255, 36)
    ]
    for idx, (xb, xt, bw) in enumerate(mid_specs):
        draw_bamboo_stalk(p, xb, xt, bw, QColor(14, 38, 52, 245), QColor(115, 210, 240, 215), seed=idx + 50)

    # Diagonal moonbeam shafts
    p.setPen(Qt.PenStyle.NoPen)
    for sx, sw in [(760, 140), (920, 180), (540, 110)]:
        beam = QPainterPath()
        beam.moveTo(sx, 0)
        beam.lineTo(sx + sw, 0)
        beam.lineTo(sx - 340 + sw * 1.4, H)
        beam.lineTo(sx - 340, H)
        beam.closeSubpath()
        bg = QLinearGradient(sx, 0, sx - 280, H)
        bg.setColorAt(0.0, QColor(150, 230, 255, 36))
        bg.setColorAt(0.6, QColor(100, 195, 230, 16))
        bg.setColorAt(1.0, QColor(60, 140, 180, 0))
        p.setBrush(bg)
        p.drawPath(beam)

    # Ground plane (moonlit forest floor)
    gpath = QPainterPath()
    gpath.moveTo(0, 615)
    gpath.cubicTo(340, 588, 860, 608, W, 582)
    gpath.lineTo(W, H)
    gpath.lineTo(0, H)
    gpath.closeSubpath()
    gg = QLinearGradient(0, 580, 0, H)
    gg.setColorAt(0.0, QColor(14, 30, 44))
    gg.setColorAt(1.0, QColor(6, 12, 20))
    p.setBrush(gg)
    p.drawPath(gpath)
    p.end()
    return img

def paint_swordsman():
    """
    Returns (cel_base, cel_shadow, cel_rim, genga_ink) layers for the swordsman
    executing a low forward iaido lunge (3/4 profile facing right).
    """
    base = new_layer_image(W, H)
    shad = new_layer_image(W, H)
    rim  = new_layer_image(W, H)
    ink  = new_layer_image(W, H)

    pb, ps, pr, pi = make_painter(base), make_painter(shad), make_painter(rim), make_painter(ink)
    shadow_dir = (-0.8, 0.6) # Light comes from moon at upper-right

    # --- 1. BILLOWING CHECKERED HAORI (BACK TAIL + BODY) ---
    haori_pts = [
        (365, 345), (305, 368), (225, 395), (150, 435),
        (175, 488), (255, 495), (330, 482), (405, 468),
        (445, 425), (432, 365)
    ]
    haori_segs = chain_from_polyline(haori_pts, tension=0.35, closed=True)
    haori_path = path_from_segments(haori_segs, closed=True)

    pb.save()
    pb.setClipPath(haori_path)
    pb.fillPath(haori_path, QColor(24, 126, 98)) # Emerald ichimatsu base
    # Perspective-warped checkered squares inside clipped haori
    pb.setPen(Qt.PenStyle.NoPen)
    pb.setBrush(QColor(16, 22, 28))
    sq = 32
    for row in range(10):
        for col in range(12):
            if (row + col) % 2 == 0:
                x0 = 135 + col * sq - row * 4
                y0 = 330 + row * (sq * 0.85) + math.sin(col * 0.7) * 7
                pb.drawRect(QRectF(x0, y0, sq, sq * 0.85))
    pb.restore()

    # Haori Notan shadow
    ps.save()
    ps.setClipPath(haori_path)
    sh_grad = QLinearGradient(440, 345, 160, 495)
    sh_grad.setColorAt(0.0, QColor(12, 24, 48, 45))
    sh_grad.setColorAt(0.5, QColor(10, 20, 45, 135))
    sh_grad.setColorAt(1.0, QColor(6, 12, 30, 185))
    ps.fillPath(haori_path, sh_grad)
    ps.restore()

    # Haori cyan rim light on upper windward edge
    haori_top = chain_from_polyline([(152, 434), (225, 395), (305, 368), (365, 345), (432, 365)], tension=0.35)
    draw_tapered_ink(pr, haori_top, w_min=2.0, w_max=5.5, color=(135, 240, 255, 235))
    draw_tapered_ink(pi, haori_segs, w_min=1.8, w_max=4.4, color=(10, 14, 22, 255), shadow_dir=shadow_dir)

    # Interior drapery fold lines
    for fpts in [
        [(368, 372), (290, 412), (205, 452)],
        [(388, 398), (315, 442), (238, 476)],
        [(410, 420), (355, 456), (295, 474)],
    ]:
        draw_tapered_ink(pi, chain_from_polyline(fpts), w_min=0.9, w_max=2.4, color=(12, 18, 28, 220))

    # --- 2. LEGS (HAKAMA + KYAHAN WRAPS IN LOW LUNGE) ---
    # Back leg (extended left)
    bleg_pts = [(368, 470), (310, 520), (242, 578), (212, 622), (244, 628), (296, 582), (376, 528), (412, 482)]
    bleg_segs = chain_from_polyline(bleg_pts, tension=0.25, closed=True)
    bleg_path = path_from_segments(bleg_segs, closed=True)
    pb.fillPath(bleg_path, QColor(20, 25, 36))
    ps.fillPath(bleg_path, QColor(8, 12, 24, 120))
    draw_tapered_ink(pi, bleg_segs, w_min=1.8, w_max=4.0, color=(8, 10, 16, 255), shadow_dir=shadow_dir)

    # Front leg (bent lunging right)
    fleg_pts = [(412, 466), (482, 495), (522, 535), (508, 624), (470, 626), (476, 548), (418, 518), (382, 488)]
    fleg_segs = chain_from_polyline(fleg_pts, tension=0.25, closed=True)
    fleg_path = path_from_segments(fleg_segs, closed=True)
    pb.fillPath(fleg_path, QColor(26, 32, 46))
    # White kyahan shin wrap on front leg
    wrap_path = QPainterPath()
    wrap_path.moveTo(474, 558); wrap_path.lineTo(516, 558); wrap_path.lineTo(508, 616); wrap_path.lineTo(471, 616); wrap_path.closeSubpath()
    pb.fillPath(wrap_path, QColor(225, 232, 240))
    draw_tapered_ink(pr, chain_from_polyline([(416, 468), (482, 495), (522, 535), (508, 620)]), w_min=1.5, w_max=4.2, color=(125, 232, 255, 210))
    draw_tapered_ink(pi, fleg_segs, w_min=1.8, w_max=4.2, color=(8, 10, 16, 255), shadow_dir=shadow_dir)

    # --- 3. TORSO (CORPS UNIFORM + WHITE BELT) ---
    torso_pts = [(385, 342), (455, 336), (488, 378), (465, 472), (376, 476), (362, 405)]
    torso_segs = chain_from_polyline(torso_pts, tension=0.28, closed=True)
    torso_path = path_from_segments(torso_segs, closed=True)
    pb.fillPath(torso_path, QColor(24, 28, 40))
    # White belt
    belt = QPainterPath()
    belt.moveTo(374, 456); belt.lineTo(468, 450); belt.lineTo(466, 470); belt.lineTo(376, 474); belt.closeSubpath()
    pb.fillPath(belt, QColor(235, 242, 248))
    draw_tapered_ink(pi, torso_segs, w_min=1.8, w_max=4.0, color=(8, 10, 16, 255), shadow_dir=shadow_dir)

    # --- 4. HEAD & ANIME 3/4 FACE (LOOMIS PROPORTIONS) ---
    # Neck
    neck = QPainterPath()
    neck.moveTo(426, 316); neck.lineTo(454, 316); neck.lineTo(458, 346); neck.lineTo(424, 346); neck.closeSubpath()
    pb.fillPath(neck, QColor(238, 206, 186))
    ps.fillPath(neck, QColor(120, 72, 76, 110))

    # Face contour (3/4 profile facing right)
    face_pts = [
        (434, 252), (476, 254), (492, 274), (496, 290),
        (500, 297), (493, 303), (492, 315), (482, 326),
        (456, 330), (432, 312), (426, 280)
    ]
    face_segs = chain_from_polyline(face_pts, tension=0.25, closed=True)
    face_path = path_from_segments(face_segs, closed=True)
    pb.fillPath(face_path, QColor(248, 222, 204))
    # Face cel shadow (left/back side of cheek & under jaw)
    fshad = QPainterPath()
    fshad.moveTo(432, 254); fshad.lineTo(460, 256); fshad.lineTo(452, 298); fshad.lineTo(476, 324); fshad.lineTo(456, 330); fshad.lineTo(432, 312); fshad.lineTo(426, 280); fshad.closeSubpath()
    ps.fillPath(fshad, QColor(125, 82, 98, 92))
    # Cheek cyan moonlight bounce
    draw_tapered_ink(pr, chain_from_polyline([(478, 256), (494, 278), (499, 297), (491, 316)]), w_min=1.2, w_max=2.8, color=(170, 245, 255, 200))
    # Clean warm-sepia/dark-plum anime face lineart
    draw_tapered_ink(pi, face_segs, w_min=1.1, w_max=2.6, color=(26, 18, 26, 255), shadow_dir=shadow_dir)

    # Determined Anime Eye (facing right)
    eye_white = QPainterPath()
    eye_white.moveTo(466, 284); eye_white.quadTo(479, 278, 490, 284); eye_white.quadTo(480, 293, 466, 291); eye_white.closeSubpath()
    pb.fillPath(eye_white, QColor(252, 253, 255))
    # Crimson-burgundy iris
    iris_g = QRadialGradient(481, 286, 6.5)
    iris_g.setColorAt(0.0, QColor(225, 78, 86))
    iris_g.setColorAt(0.6, QColor(135, 28, 38))
    iris_g.setColorAt(1.0, QColor(58, 12, 22))
    pb.setBrush(iris_g)
    pb.setPen(Qt.PenStyle.NoPen)
    pb.drawEllipse(QPointF(480.5, 286.0), 5.6, 5.8)
    # Pupil + twin crisp catchlights
    pb.setBrush(QColor(22, 8, 14))
    pb.drawEllipse(QPointF(481.0, 286.2), 2.4, 2.8)
    pb.setBrush(QColor(255, 255, 255))
    pb.drawEllipse(QPointF(483.2, 283.8), 1.8, 1.5)
    pb.drawEllipse(QPointF(478.2, 288.2), 1.0, 1.0)
    # Thick upper eyelash + fierce angled brow
    draw_tapered_ink(pi, chain_from_polyline([(464, 284), (478, 279), (492, 284)]), w_min=1.6, w_max=3.4, color=(14, 10, 18, 255))
    draw_tapered_ink(pi, chain_from_polyline([(462, 274), (478, 272), (493, 277)]), w_min=1.2, w_max=2.6, color=(24, 14, 20, 255))
    # Determined mouth
    draw_tapered_ink(pi, chain_from_polyline([(484, 314), (492, 313)]), w_min=1.0, w_max=1.8, color=(42, 22, 28, 240))

    # --- 5. SWEPT-BACK JAGGED ANIME HAIR (BURGUNDY-BLACK WITH CYAN RIM) ---
    hair_pts = [
        (492, 266), (484, 246), (466, 232), (434, 226), (392, 232),
        (366, 248), (388, 252), (356, 268), (384, 274), (364, 294),
        (398, 294), (392, 314), (422, 304), (432, 286), (446, 268),
        (466, 262), (478, 270)
    ]
    hair_segs = chain_from_polyline(hair_pts, tension=0.22, closed=True)
    hair_path = path_from_segments(hair_segs, closed=True)
    hgrad = QLinearGradient(490, 230, 360, 310)
    hgrad.setColorAt(0.0, QColor(88, 24, 38))
    hgrad.setColorAt(0.55, QColor(36, 16, 26))
    hgrad.setColorAt(1.0, QColor(18, 10, 18))
    pb.fillPath(hair_path, hgrad)
    # Hair rim highlight spikes
    draw_tapered_ink(pr, chain_from_polyline([(490, 264), (480, 244), (456, 231), (420, 228), (382, 238)]), w_min=1.5, w_max=4.2, color=(150, 240, 255, 225))
    draw_tapered_ink(pi, hair_segs, w_min=1.5, w_max=3.8, color=(10, 8, 14, 255), shadow_dir=shadow_dir)

    # Trailing Hanafuda-inspired earring
    epath = QPainterPath()
    epath.moveTo(430, 302); epath.lineTo(408, 326); epath.lineTo(418, 334); epath.lineTo(438, 308); epath.closeSubpath()
    pb.fillPath(epath, QColor(246, 244, 238))
    pb.setBrush(QColor(210, 44, 52))
    pb.drawEllipse(QPointF(423, 316), 4.2, 4.2)
    draw_tapered_ink(pi, chain_from_polyline([(430, 302), (408, 326), (418, 334), (438, 308)], closed=True), w_min=0.9, w_max=1.6, color=(18, 16, 22, 255))

    # --- 6. EXTENDED ARMS + NICHIRIN KATANA ---
    arm_pts = [(445, 355), (508, 364), (558, 362), (562, 384), (506, 392), (442, 388)]
    arm_segs = chain_from_polyline(arm_pts, tension=0.25, closed=True)
    arm_path = path_from_segments(arm_segs, closed=True)
    pb.fillPath(arm_path, QColor(24, 126, 98))
    draw_tapered_ink(pr, chain_from_polyline([(446, 355), (508, 364), (558, 362)]), w_min=1.4, w_max=3.6, color=(140, 242, 255, 220))
    draw_tapered_ink(pi, arm_segs, w_min=1.6, w_max=3.6, color=(10, 12, 20, 255), shadow_dir=shadow_dir)

    # Hands gripping hilt
    pb.setBrush(QColor(242, 212, 194))
    pb.drawEllipse(QPointF(558, 372), 14, 11)
    draw_tapered_ink(pi, chain_from_polyline([(545, 366), (562, 361), (572, 372), (560, 384), (545, 378)], closed=True), w_min=1.2, w_max=2.4, color=(18, 14, 20, 255))

    # Katana tsuka (hilt), tsuba (guard), and gleaming black Nichirin blade
    # Hilt
    draw_tapered_ink(pi, chain_from_polyline([(512, 396), (568, 366)]), w_min=9.5, w_max=10.5, color=(18, 18, 26, 255), taper_in=0.02, taper_out=0.02)
    # Tsuba
    pb.setBrush(QColor(30, 34, 46))
    pb.drawEllipse(QPointF(572, 363), 6, 15)
    # Blade sweeping up-right into the water dragon arc
    blade = QPainterPath()
    blade.moveTo(575, 358)
    blade.quadTo(710, 286, 845, 205)
    blade.lineTo(836, 222)
    blade.quadTo(705, 300, 578, 368)
    blade.closeSubpath()
    bgrad = QLinearGradient(575, 360, 845, 205)
    bgrad.setColorAt(0.0, QColor(18, 22, 32))
    bgrad.setColorAt(0.65, QColor(32, 46, 68))
    bgrad.setColorAt(1.0, QColor(180, 240, 255))
    pb.fillPath(blade, bgrad)
    # Razor-bright cyan edge gleam along blade
    draw_tapered_ink(pr, chain_from_polyline([(578, 366), (708, 296), (844, 206)]), w_min=1.8, w_max=4.2, color=(215, 252, 255, 255))
    draw_tapered_ink(pi, chain_from_polyline([(575, 358), (710, 286), (845, 205)]), w_min=1.4, w_max=2.6, color=(12, 16, 26, 255))

    pb.end(); ps.end(); pr.end(); pi.end()
    return base, shad, rim, ink

def paint_water_breathing_vfx():
    """
    Ufotable / Hokusai ukiyo-e Water Breathing wave ribbon + sumi-e bristles + foam crests.
    """
    vfx = new_layer_image(W, H)
    glow = new_layer_image(W, H)
    p = make_painter(vfx)
    pg = make_painter(glow)

    # Primary sweeping wave spine from behind swordsman -> arcing over katana -> crashing right
    spine = [
        (250, 555), (410, 520), (575, 420), (740, 295),
        (900, 235), (1055, 285), (1145, 405), (1085, 535), (960, 565)
    ]
    segs = chain_from_polyline(spine, tension=0.38)
    res = None
    from krita_cinema_engine import eval_cubic_chain
    res = eval_cubic_chain(segs, samples_per_seg=28)
    xs, ys, nx, ny, kappa, u = res
    n = len(xs)

    # Layered ukiyo-e wave ribbons (deep Prussian -> cerulean -> luminous cyan -> white core)
    ribbon_specs = [
        (76.0, 18.0, QColor(10, 48, 92, 235), 0.0),
        (54.0, 12.0, QColor(24, 114, 186, 240), -4.0),
        (30.0, 7.0,  QColor(82, 210, 248, 235), -8.0),
        (11.0, 3.0,  QColor(232, 252, 255, 245), -11.0),
    ]
    for w0, w1, col, off in ribbon_specs:
        env = (w0 * (1.0 - 0.55 * u) + w1 * u) * np.sin(np.clip(u, 0.0, 1.0) ** 0.55 * math.pi * 0.94 + 0.06)
        lx = xs + nx * (env * 0.5 + off)
        ly = ys + ny * (env * 0.5 + off)
        rx = xs - nx * (env * 0.5 - off)
        ry = ys - ny * (env * 0.5 - off)
        path = QPainterPath()
        path.moveTo(lx[0], ly[0])
        for i in range(1, n):
            path.lineTo(lx[i], ly[i])
        for i in range(n - 1, -1, -1):
            path.lineTo(rx[i], ry[i])
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        p.drawPath(path)
        if col.blue() > 220:
            pg.setPen(Qt.PenStyle.NoPen)
            pg.setBrush(QColor(95, 225, 255, 160))
            pg.drawPath(path)

    # Bold ukiyo-e sumi-e calligraphy outer borders (Strassmann dry-brush!)
    outer_top = [(xs[i] + nx[i] * 36 * math.sin(u[i] * math.pi * 0.9 + 0.1),
                  ys[i] + ny[i] * 36 * math.sin(u[i] * math.pi * 0.9 + 0.1)) for i in range(0, n, 8)]
    outer_bot = [(xs[i] - nx[i] * 36 * math.sin(u[i] * math.pi * 0.9 + 0.1),
                  ys[i] - ny[i] * 36 * math.sin(u[i] * math.pi * 0.9 + 0.1)) for i in range(0, n, 8)]
    draw_sumie_bristle_ribbon(p, chain_from_polyline(outer_top), w_start=15.0, w_end=4.0, color=(8, 12, 22, 245), bristles=11, dry_start=0.52, seed=7)
    draw_sumie_bristle_ribbon(p, chain_from_polyline(outer_bot), w_start=13.0, w_end=3.5, color=(8, 12, 22, 235), bristles=9, dry_start=0.48, seed=19)

    # Curled Hokusai foam claw crests along the upper arc
    rng = np.random.default_rng(42)
    for idx in [int(n * 0.38), int(n * 0.56), int(n * 0.72), int(n * 0.85)]:
        cx, cy = xs[idx], ys[idx]
        for ci in range(4):
            ang = -1.2 + ci * 0.45
            flen = rng.uniform(26, 52)
            fx = cx + math.cos(ang) * flen
            fy = cy + math.sin(ang) * flen
            fsegs = chain_from_polyline([(cx, cy), ((cx + fx) * 0.5 - 10, (cy + fy) * 0.5 - 14), (fx, fy)])
            draw_tapered_ink(p, fsegs, w_min=2.0, w_max=9.0, color=(240, 252, 255, 245), taper_in=0.1, taper_out=0.35)
            draw_tapered_ink(p, fsegs, w_min=1.0, w_max=2.4, color=(10, 18, 32, 230), taper_in=0.1, taper_out=0.3)

    # Spray droplets & glowing water sparks
    for _ in range(85):
        ti = int(rng.integers(int(n * 0.12), n - 1))
        spread = rng.normal(0.0, 48.0)
        dx = xs[ti] + nx[ti] * spread + rng.uniform(-18, 18)
        dy = ys[ti] + ny[ti] * spread + rng.uniform(-18, 18)
        r = rng.uniform(1.8, 6.2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(230, 250, 255, int(rng.uniform(165, 250))))
        p.drawEllipse(QPointF(dx, dy), r, r * 0.82)
        if r > 3.6:
            pg.setPen(Qt.PenStyle.NoPen)
            pg.setBrush(QColor(115, 235, 255, 190))
            pg.drawEllipse(QPointF(dx, dy), r * 2.1, r * 2.1)

    p.end(); pg.end()
    return vfx, glow

def paint_ground_mist():
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    rng = np.random.default_rng(99)
    for _ in range(18):
        x = rng.uniform(-80, W + 80)
        y = rng.uniform(540, 710)
        rx = rng.uniform(160, 340)
        ry = rng.uniform(35, 78)
        mg = QRadialGradient(x, y, rx)
        mg.setColorAt(0.0, QColor(140, 215, 242, 46))
        mg.setColorAt(1.0, QColor(40, 100, 140, 0))
        p.setBrush(mg)
        p.drawEllipse(QPointF(x, y), rx, ry)
    p.end()
    return img

def run(args=None):
    kdoc = KritaCinemaDoc(W, H, "DemonSlayer_CycleA1")
    kdoc.add_qimage_layer("01_Bijutsu_Moonlit_Sky", paint_sky_and_moon(), blend="normal", opacity=255)
    kdoc.add_qimage_layer("02_BG_Bamboo_Grove", paint_bamboo_bg(), blend="normal", opacity=255)

    base, shad, rim, ink = paint_swordsman()
    kdoc.add_qimage_layer("04_Cel_Character_Base", base, blend="normal", opacity=255)
    kdoc.add_qimage_layer("05_Cel_Shadow_Notan", shad, blend="multiply", opacity=210)
    rim_node = kdoc.add_qimage_layer("06_Cel_Rim_Light", rim, blend="screen", opacity=235)
    kdoc.add_qimage_layer("07_Genga_Ink_Lineart", ink, blend="normal", opacity=255)

    vfx, glow = paint_water_breathing_vfx()
    kdoc.add_qimage_layer("08_VFX_Water_Breathing", vfx, blend="normal", opacity=255)
    bloom_node = kdoc.add_qimage_layer("09_Satsuei_TLight_Bloom", glow, blend="screen", opacity=215)
    kdoc.apply_gaussian_blur(bloom_node, radius=22.0)

    kdoc.add_qimage_layer("10_Satsuei_Ground_Mist", paint_ground_mist(), blend="screen", opacity=190)
    kdoc.add_film_grain_layer("11_Satsuei_FilmGrain", strength=10.0, seed=77, opacity=70)

    kra_out = "/root/krita_studio/out/track_a_cycle1.kra"
    png_out = "/root/krita_studio/out/track_a_cycle1.png"
    jpg_out = "/root/krita_studio/out/track_a_cycle1_preview.jpg"
    kdoc.save_and_export(kra_out, png_out, jpg_out)
    print("RENDERED_A1_OK", os.path.getsize(kra_out), os.path.getsize(png_out), os.path.getsize(jpg_out), flush=True)
    sys.stdout.flush()
    os._exit(0)
