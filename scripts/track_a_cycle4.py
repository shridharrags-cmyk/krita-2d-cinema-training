import os, sys, math, random
import numpy as np
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QImage, QPainter, QPainterPath, QColor, QBrush, QPen,
    QLinearGradient, QRadialGradient, QPolygonF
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
INK_SKIN = (92, 46, 44, 225)
INK_TEAL = (6, 36, 42, 220)
INK_CYAN = (145, 242, 255, 240)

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
                   rim_pts=None, rim_color=(155, 246, 255, 235),
                   ink_color=INK_SUMI, w_min=1.2, w_max=2.8, tension=0.30):
    segs = chain_from_polyline(pts, tension=tension, closed=True)
    path = path_from_segments(segs, closed=True)
    p.save()
    p.setClipPath(path)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(base_brush)
    p.drawPath(path)
    # Hard-edged ufotable 2nd/3rd value cel shadows clipped cleanly inside silhouette
    if shadow_polys and shadow_color is not None:
        p.setBrush(shadow_color)
        for sp in shadow_polys:
            sp_segs = chain_from_polyline(sp, tension=0.32, closed=True)
            p.drawPath(path_from_segments(sp_segs, closed=True))
    # Razor-sharp cyan moonlight/water rim light clipped inside edge
    if rim_pts:
        rseg = chain_from_polyline(rim_pts, tension=0.35, closed=False)
        draw_tapered_ink(p, rseg, w_min=2.0, w_max=6.5, color=rim_color, shadow_dir=SHADOW_DIR)
    p.restore()
    if ink_color is not None:
        draw_tapered_ink(p, segs, w_min=w_min, w_max=w_max, color=ink_color, shadow_dir=SHADOW_DIR)
    return path

def build_sky_and_moon():
    img = new_layer_image(W, H)
    p = make_painter(img)
    # Deep nocturnal indigo-prussian sky with misty teal horizon
    grad = QLinearGradient(0, 0, 0, H)
    grad.setColorAt(0.00, QColor(3, 7, 18))
    grad.setColorAt(0.32, QColor(8, 22, 46))
    grad.setColorAt(0.68, QColor(18, 52, 82))
    grad.setColorAt(1.00, QColor(6, 16, 28))
    p.fillRect(0, 0, W, H, grad)

    # Painterly nocturnal cloud wisps drifting behind the moon
    rng = random.Random(101)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(36):
        cx = rng.uniform(-60, W + 60)
        cy = rng.uniform(35, 340)
        rx = rng.uniform(90, 260)
        ry = rng.uniform(14, 38)
        cg = QRadialGradient(cx, cy, rx)
        cg.setColorAt(0.0, QColor(28, 72, 108, int(rng.uniform(22, 55))))
        cg.setColorAt(1.0, QColor(18, 46, 78, 0))
        p.setBrush(cg)
        p.drawEllipse(QPointF(cx, cy), rx, ry)

    # Subtle stars
    for _ in range(120):
        sx = rng.uniform(0, W)
        sy = rng.uniform(0, 310)
        sr = rng.uniform(0.5, 1.6)
        p.setBrush(QColor(210, 242, 255, int(rng.uniform(35, 185))))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    # Dramatic giant full moon upper-right (framing the swordsman's slash!)
    mx, my = 960.0, 165.0
    for r, col in [
        (480, QColor(38, 138, 205, 32)),
        (310, QColor(82, 198, 245, 58)),
        (185, QColor(168, 238, 255, 105)),
        (115, QColor(235, 252, 255, 175)),
    ]:
        rg = QRadialGradient(mx, my, r)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(mx, my), r, r)

    mg = QRadialGradient(mx - 18, my - 16, 98)
    mg.setColorAt(0.0, QColor(255, 255, 255))
    mg.setColorAt(0.72, QColor(226, 248, 255))
    mg.setColorAt(1.0, QColor(176, 224, 248))
    p.setBrush(mg)
    p.drawEllipse(QPointF(mx, my), 86, 86)

    # Maria / lunar texture patches
    p.setBrush(QColor(142, 194, 224, 62))
    for cx, cy, rx, ry in [(-24, -18, 22, 16), (22, -26, 16, 13), (14, 18, 26, 20),
                           (-30, 24, 18, 14), (-4, 2, 14, 11), (36, 4, 12, 16)]:
        p.drawEllipse(QPointF(mx + cx, my + cy), rx, ry)
    p.end()
    return img

def build_bamboo_bijutsu():
    # Rich painterly ufotable Bijutsu bamboo forest with atmospheric depth, bark grain & mossy stones
    bg = new_layer_image(W, H)
    pb = make_painter(bg)
    beams = new_layer_image(W, H)
    pm = make_painter(beams)
    rng = random.Random(404)

    # Volumetric diagonal moonbeams
    pm.setPen(Qt.PenStyle.NoPen)
    for bx, bw, ba in [(940, 210, 42), (690, 250, 34), (410, 195, 26), (160, 150, 18)]:
        pts = [(bx, -30), (bx + bw, -30), (bx - 310 + bw, H + 40), (bx - 310, H + 40)]
        g = QLinearGradient(bx, 0, bx - 260, H)
        g.setColorAt(0.0, QColor(185, 244, 255, ba))
        g.setColorAt(0.6, QColor(115, 212, 246, int(ba * 0.45)))
        g.setColorAt(1.0, QColor(65, 160, 210, 0))
        pm.setBrush(g)
        pm.drawPath(poly_path(pts))
    pm.end()

    # Distant misty bamboo silhouettes (depth 0.15)
    pb.setPen(Qt.PenStyle.NoPen)
    for sx in range(30, W, 52):
        w_s = rng.uniform(7, 13)
        lean = rng.uniform(-22, 18)
        pb.setBrush(QColor(14, 38, 62, 115))
        pb.drawPath(poly_path([(sx, H), (sx + w_s, H), (sx + lean + w_s * 0.85, -20), (sx + lean, -20)]))

    # Mid & hero bamboo stalks with segmented culms, vertical bark fibers & curved lanceolate leaf canopies
    stalks = [
        (55, 36, -14, 0.85), (145, 24, -8, 0.55), (240, 20, 6, 0.45),
        (520, 17, -6, 0.35), (710, 18, 10, 0.38), (835, 26, -12, 0.58),
        (1065, 34, 14, 0.78), (1180, 44, -10, 0.92), (1255, 28, 8, 0.65)
    ]
    for sx, sw, lean, depth in stalks:
        seg_h = 112
        for k in range(7):
            y0 = H + 20 - k * seg_h
            y1 = y0 - seg_h + 3
            x0 = sx + lean * (k / 6.0)
            x1 = sx + lean * ((k + 1) / 6.0)
            c_dark = QColor(6 + int(10 * (1 - depth)), 20 + int(22 * (1 - depth)), 34 + int(26 * (1 - depth)), 245)
            c_mid = QColor(14 + int(16 * (1 - depth)), 46 + int(26 * (1 - depth)), 62 + int(24 * (1 - depth)), 245)
            c_rim = QColor(115, 224, 248, int(130 * depth + 40))
            sg = QLinearGradient(x0 - sw * 0.5, y0, x0 + sw * 0.5, y0)
            sg.setColorAt(0.00, c_dark)
            sg.setColorAt(0.55, c_mid)
            sg.setColorAt(0.86, c_mid.lighter(125))
            sg.setColorAt(1.00, c_rim)
            pb.setBrush(sg)
            pb.drawPath(poly_path([(x0 - sw * 0.5, y0), (x0 + sw * 0.5, y0),
                                   (x1 + sw * 0.47, y1), (x1 - sw * 0.47, y1)]))
            # Subtle vertical bamboo fiber striations
            pb.setPen(QPen(QColor(8, 24, 38, 70), 1.0))
            pb.drawLine(QPointF(x0 - sw * 0.15, y0), QPointF(x1 - sw * 0.15, y1))
            pb.drawLine(QPointF(x0 + sw * 0.12, y0), QPointF(x1 + sw * 0.12, y1))
            pb.setPen(Qt.PenStyle.NoPen)

            # Raised node diaphragm ring + pale moonlit highlight
            pb.setBrush(QColor(8, 22, 34, 220))
            pb.drawRoundedRect(QRectF(x1 - sw * 0.55, y1 - 3.5, sw * 1.10, 6.5), 2.5, 2.5)
            pb.setBrush(QColor(158, 238, 252, int(95 * depth + 30)))
            pb.drawRoundedRect(QRectF(x1 - sw * 0.48, y1 - 3.0, sw * 0.96, 2.2), 1.0, 1.0)

            # Lush curved bamboo leaf sprays
            if k >= 3 and (k + int(sx)) % 2 == 0:
                for side in (-1, 1):
                    for li in range(4):
                        ang = side * (0.28 + li * 0.28)
                        llen = rng.uniform(42, 82) * (0.65 + 0.5 * depth)
                        lx0, ly0 = x1 + side * sw * 0.42, y1
                        lx2 = lx0 + math.cos(ang) * llen * side
                        ly2 = ly0 + math.sin(abs(ang)) * llen * 0.52 + 16
                        mx_l = (lx0 + lx2) * 0.5
                        my_l = (ly0 + ly2) * 0.5 - 10
                        leaf = QPainterPath()
                        leaf.moveTo(lx0, ly0)
                        leaf.quadTo(mx_l, my_l - 4.5, lx2, ly2)
                        leaf.quadTo(mx_l, my_l + 6.0, lx0, ly0)
                        lcol = QColor(14, 46, 62, 225) if li % 2 else QColor(24, 72, 92, 210)
                        pb.setBrush(lcol)
                        pb.drawPath(leaf)

    # Rolling moonlit ground mist & mossy forest stones
    mist = QLinearGradient(0, 500, 0, H)
    mist.setColorAt(0.0, QColor(36, 98, 134, 0))
    mist.setColorAt(0.42, QColor(28, 78, 112, 135))
    mist.setColorAt(0.78, QColor(12, 32, 52, 235))
    mist.setColorAt(1.0, QColor(4, 10, 20, 255))
    pb.fillRect(0, 500, W, 220, mist)

    for rx, ry, rw, rh in [(120, 675, 110, 38), (940, 668, 135, 44), (1120, 685, 120, 40)]:
        rock = [(rx - rw, ry + rh), (rx - rw * 0.7, ry - rh * 0.3), (rx, ry - rh),
                (rx + rw * 0.65, ry - rh * 0.4), (rx + rw, ry + rh)]
        rg = QLinearGradient(rx, ry - rh, rx, ry + rh)
        rg.setColorAt(0.0, QColor(42, 88, 112, 230))
        rg.setColorAt(0.4, QColor(18, 38, 56, 245))
        rg.setColorAt(1.0, QColor(6, 14, 24, 255))
        draw_cel_shape(pb, rock, rg, ink_color=(8, 16, 28, 220), w_min=1.0, w_max=2.2)

    pb.end()
    return bg, beams

def draw_hokusai_crest(p, cx, cy, scale, angle_rad):
    # Authentic curling Hokusai ukiyo-e spiral wave claw with dark sumi-e outer ink UNDER white foam!
    p.save()
    p.translate(cx, cy)
    p.rotate(math.degrees(angle_rad))
    # Main spiral hook + 3 cascading foam fingers
    fingers = [
        [(0, 0), (26 * scale, -18 * scale), (52 * scale, -12 * scale), (64 * scale, 8 * scale), (52 * scale, 22 * scale)],
        [(6 * scale, 4 * scale), (34 * scale, -6 * scale), (56 * scale, 10 * scale), (46 * scale, 28 * scale)],
        [(12 * scale, 10 * scale), (32 * scale, 6 * scale), (44 * scale, 22 * scale)],
        [(-4 * scale, -6 * scale), (16 * scale, -24 * scale), (38 * scale, -28 * scale), (54 * scale, -18 * scale)],
    ]
    for fpts in fingers:
        segs = chain_from_polyline(fpts, tension=0.45)
        draw_tapered_ink(p, segs, w_min=4.5 * scale, w_max=13.5 * scale, color=(8, 24, 56, 242), shadow_dir=SHADOW_DIR)
        draw_tapered_ink(p, segs, w_min=2.4 * scale, w_max=9.2 * scale, color=(244, 253, 255, 255), shadow_dir=SHADOW_DIR)
    p.restore()

def build_water_breathing(behind=True):
    img = new_layer_image(W, H)
    p = make_painter(img)
    if behind:
        # Sweeping background Water Breathing dragon-wave curling up behind the swordsman toward the moon
        pts = [(-30, 620), (140, 480), (335, 345), (585, 220), (855, 195), (1095, 285), (1260, 415)]
        segs = chain_from_polyline(pts, tension=0.42)
        draw_sumie_bristle_ribbon(p, segs, w_start=155, w_end=58, color=(8, 34, 82, 232), bristles=12, seed=11)
        draw_sumie_bristle_ribbon(p, segs, w_start=108, w_end=38, color=(22, 118, 196, 238), bristles=10, seed=23)
        draw_sumie_bristle_ribbon(p, segs, w_start=58, w_end=18, color=(86, 212, 248, 242), bristles=8, seed=37)
        draw_sumie_bristle_ribbon(p, segs, w_start=20, w_end=6, color=(236, 252, 255, 245), bristles=5, seed=51)
        # Curling Hokusai foam crests along upper arch
        for cx, cy, sc, ang in [(545, 208, 1.15, -0.35), (780, 178, 1.35, 0.10), (1015, 235, 1.20, 0.55)]:
            draw_hokusai_crest(p, cx, cy, sc, ang)
    else:
        # Foreground crashing Water Breathing slash ribbon erupting from the Nichirin blade tip!
        pts = [(60, 710), (320, 645), (610, 525), (865, 368), (1075, 215), (1235, 130)]
        segs = chain_from_polyline(pts, tension=0.42)
        # 1. Thick sumi-e dark calligraphy silhouette underneath
        draw_sumie_bristle_ribbon(p, segs, w_start=168, w_end=64, color=(6, 16, 36, 245), bristles=11, seed=7)
        # 2. Deep Prussian blue -> vibrant cerulean -> electric cyan core
        draw_sumie_bristle_ribbon(p, segs, w_start=142, w_end=48, color=(14, 82, 168, 245), bristles=12, seed=19)
        draw_sumie_bristle_ribbon(p, segs, w_start=92, w_end=30, color=(48, 188, 242, 248), bristles=9, seed=31)
        draw_sumie_bristle_ribbon(p, segs, w_start=36, w_end=12, color=(232, 252, 255, 252), bristles=6, seed=43)

        # 3. Internal Japanese ukiyo-e water-vein swirl lines inside the wave body
        xs, ys, nxs, nys, _, _ = eval_cubic_chain(segs, samples_per_seg=12)
        n_pts = len(xs)
        for idx in range(4, n_pts - 4, 7):
            fx, fy = float(xs[idx]), float(ys[idx])
            tx, ty = float(nys[idx]), float(-nxs[idx])
            ang = math.atan2(ty, tx)
            draw_hokusai_crest(p, fx + float(nxs[idx]) * 28, fy + float(nys[idx]) * 28, scale=0.85 + 0.35 * (idx / n_pts), angle_rad=ang - 0.35)

        # 4. Crisp glowing spray droplets & water-mist beads bursting off the slash
        rng = random.Random(777)
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(95):
            u = rng.uniform(0.05, 0.98)
            i_pt = min(n_pts - 1, int(u * n_pts))
            bx, by = float(xs[i_pt]), float(ys[i_pt])
            dx = bx + rng.uniform(-130, 130)
            dy = by + rng.uniform(-110, 95)
            dr = rng.uniform(1.8, 7.2)
            # Dark sumi-e outline on larger droplets
            if dr > 4.2:
                p.setBrush(QColor(10, 28, 56, 220))
                p.drawEllipse(QPointF(dx, dy), dr * 1.45, dr * 1.05)
            p.setBrush(QColor(232, 252, 255, int(rng.uniform(165, 252))))
            p.drawEllipse(QPointF(dx, dy), dr * 1.2, dr * 0.82)
    p.end()
    return img

def build_hero_swordsman_8plus():
    # HEROIC MEDIUM-WIDE 3/4 DYNAMIC ANIME COMPOSITION (~60% frame height, sculpted ufotable anatomy!)
    img = new_layer_image(W, H)
    p = make_painter(img)

    # 1. BILLOWING FLARED ICHIMATSU HAORI COAT TAIL (dramatic draped anime folds + clipped checkerboard + 3-tone cel shadow!)
    haori_back = [
        (425, 252), (318, 272), (195, 318), (92, 398), (128, 468),
        (215, 512), (175, 565), (295, 568), (412, 518), (495, 445), (492, 275)
    ]
    h_segs = chain_from_polyline(haori_back, tension=0.24, closed=True)
    h_path = path_from_segments(h_segs, closed=True)
    p.save()
    p.setClipPath(h_path)
    # Emerald base with rich 3-tone gradient
    hg = QLinearGradient(100, 280, 490, 560)
    hg.setColorAt(0.0, QColor(18, 146, 108))
    hg.setColorAt(0.55, QColor(12, 102, 78))
    hg.setColorAt(1.0, QColor(6, 42, 44))
    p.fillRect(QRectF(70, 230, 460, 360), hg)
    # Perspective-warped ichimatsu checkerboard tiles following the billowing cloth wave!
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(10, 14, 24, 232))
    ts = 36
    for r in range(0, 11):
        for c in range(0, 13):
            if (r + c) % 2 == 0:
                x0 = 80 + c * ts
                y0 = 230 + r * ts + math.sin(c * 0.65) * 14
                tile_poly = poly_path([
                    (x0, y0), (x0 + ts, y0 + math.cos(c * 0.65) * 6),
                    (x0 + ts - 6, y0 + ts + math.cos(c * 0.65) * 6), (x0 - 6, y0 + ts)
                ])
                p.drawPath(tile_poly)
    # Deep hard-edged indigo-teal cel drapery fold shadows across the haori!
    p.setBrush(QColor(6, 18, 36, 145))
    for fold in [
        [(360, 275), (270, 365), (155, 475), (225, 515), (345, 395)],
        [(430, 320), (355, 455), (265, 568), (365, 555), (465, 425)],
    ]:
        p.drawPath(path_from_segments(chain_from_polyline(fold, tension=0.32, closed=True), closed=True))
    # Electric cyan moonlight rim on top billowing edge
    draw_tapered_ink(p, chain_from_polyline([(102, 392), (198, 322), (318, 276), (425, 256)], tension=0.3),
                     w_min=2.0, w_max=6.0, color=(158, 246, 255, 225), shadow_dir=SHADOW_DIR)
    p.restore()
    draw_tapered_ink(p, h_segs, w_min=1.8, w_max=3.8, color=INK_SUMI, shadow_dir=SHADOW_DIR)

    # 2. SCULPTED LUNGE LEGS (Hakama folds + crisp white Kyahan wraps + Zori sandals)
    back_leg = [(435, 468), (358, 568), (285, 685), (338, 705), (415, 595), (488, 495)]
    draw_cel_shape(p, back_leg, QColor(16, 22, 36),
                   shadow_polys=[[(435, 468), (358, 568), (310, 685), (350, 610), (455, 485)]],
                   shadow_color=QColor(8, 12, 22, 165), w_min=1.5, w_max=3.2)
    # Back white kyahan wrap
    back_kyahan = [(356, 566), (294, 678), (334, 696), (398, 590)]
    draw_cel_shape(p, back_kyahan, QColor(222, 236, 248),
                   shadow_polys=[[(356, 566), (294, 678), (315, 686), (374, 578)]],
                   shadow_color=QColor(112, 148, 176, 155), w_min=1.3, w_max=2.5, tension=0.2)

    # Front bent-knee heroic lunge thigh + hakama creases
    front_thigh = [(468, 462), (595, 515), (618, 565), (562, 595), (452, 522)]
    ft_g = QLinearGradient(455, 465, 618, 590)
    ft_g.setColorAt(0.0, QColor(18, 24, 38))
    ft_g.setColorAt(0.75, QColor(32, 46, 68))
    ft_g.setColorAt(1.0, QColor(96, 196, 234))
    draw_cel_shape(p, front_thigh, ft_g,
                   shadow_polys=[[(455, 518), (562, 592), (612, 565), (545, 545)]],
                   shadow_color=QColor(8, 14, 26, 170),
                   rim_pts=[(482, 468), (592, 518), (614, 558)], w_min=1.6, w_max=3.4)
    # Front shin white kyahan wrap with realistic crisscross lacing
    front_shin = [(566, 568), (616, 564), (626, 698), (576, 702)]
    draw_cel_shape(p, front_shin, QColor(234, 246, 254),
                   shadow_polys=[[(566, 568), (592, 568), (598, 700), (576, 702)]],
                   shadow_color=QColor(122, 162, 192, 150), w_min=1.4, w_max=2.6, tension=0.18)
    for wy in (595, 622, 650, 676):
        draw_tapered_ink(p, chain_from_polyline([(570, wy), (620, wy - 6)]),
                         w_min=1.0, w_max=2.0, color=(34, 48, 68, 205))

    # 3. TORSO — DEMON SLAYER CORPS GAKURAN UNIFORM + WHITE BELT + BRASS BUTTONS
    torso = [(432, 244), (532, 262), (548, 368), (528, 476), (434, 482), (416, 365)]
    tr_g = QLinearGradient(418, 250, 548, 476)
    tr_g.setColorAt(0.0, QColor(16, 22, 36))
    tr_g.setColorAt(0.72, QColor(30, 42, 62))
    tr_g.setColorAt(1.0, QColor(112, 222, 248))
    draw_cel_shape(p, torso, tr_g,
                   shadow_polys=[[(418, 255), (468, 262), (474, 478), (434, 482)]],
                   shadow_color=QColor(7, 12, 22, 175),
                   rim_pts=[(528, 265), (544, 365), (526, 468)], w_min=1.6, w_max=3.4, tension=0.22)

    # Standing gakuran collar + brass buttons
    collar = [(462, 226), (524, 236), (526, 268), (456, 258)]
    draw_cel_shape(p, collar, QColor(24, 34, 52),
                   rim_pts=[(522, 238), (524, 265)], w_min=1.3, w_max=2.5, tension=0.15)
    p.setPen(QPen(QColor(*INK_SUMI), 1.2))
    p.setBrush(QColor(238, 202, 118))
    for by in (290, 336, 382):
        p.drawEllipse(QPointF(508, by), 5.2, 5.2)

    # Crisp white Demon Slayer belt + silver buckle
    belt = [(426, 444), (536, 436), (538, 466), (428, 474)]
    draw_cel_shape(p, belt, QColor(236, 246, 254),
                   shadow_polys=[[(426, 444), (476, 442), (478, 472), (428, 474)]],
                   shadow_color=QColor(136, 172, 202, 155), w_min=1.3, w_max=2.5, tension=0.15)
    draw_cel_shape(p, [(492, 434), (518, 432), (520, 468), (494, 470)],
                   QColor(186, 212, 230), w_min=1.2, w_max=2.0, tension=0.1)

    # 4. SCULPTED NECK & HEROIC ANIME HEAD (3/4 fierce battle gaze — jaw, nose, lips, ear, scar, hanafuda!)
    neck = [(468, 198), (514, 204), (518, 246), (464, 240)]
    draw_cel_shape(p, neck, QColor(234, 196, 176),
                   shadow_polys=[[(468, 198), (512, 204), (506, 228), (466, 224)]],
                   shadow_color=QColor(152, 108, 104, 175), ink_color=INK_SKIN, w_min=1.1, w_max=2.2, tension=0.2)

    # Sculpted anime jawline & cheekbone silhouette (NOT an oval!)
    face = [
        (462, 134), (518, 126), (554, 148), (558, 172), (566, 184),  # brow -> nose bridge -> nose tip
        (557, 192), (559, 202), (552, 212), (534, 226),              # lips -> chin -> crisp jaw
        (492, 220), (468, 196), (456, 162)                           # jaw angle -> ear
    ]
    fc_g = QLinearGradient(460, 130, 566, 224)
    fc_g.setColorAt(0.00, QColor(196, 154, 144))
    fc_g.setColorAt(0.58, QColor(246, 212, 192))
    fc_g.setColorAt(0.90, QColor(254, 228, 208))
    fc_g.setColorAt(1.00, QColor(218, 250, 255))  # moonlit cyan edge rim on nose & chin!
    draw_cel_shape(p, face, fc_g,
                   shadow_polys=[[(456, 148), (496, 148), (504, 218), (468, 196)]],
                   shadow_color=QColor(158, 114, 114, 115),
                   rim_pts=[(554, 150), (564, 184), (555, 208), (534, 224)],
                   ink_color=INK_SKIN, w_min=1.1, w_max=2.3, tension=0.22)

    # Sculpted ear
    ear = [(458, 166), (470, 164), (472, 192), (458, 192)]
    draw_cel_shape(p, ear, QColor(232, 188, 170), ink_color=INK_SKIN, w_min=0.9, w_max=1.8, tension=0.35)

    # Iconic flame-shaped burgundy forehead scar (Demon Slayer mark!)
    scar = [(496, 132), (528, 134), (536, 148), (522, 156), (514, 148), (502, 154), (492, 142)]
    draw_cel_shape(p, scar, QColor(148, 32, 46, 225),
                   shadow_polys=[[(496, 132), (518, 134), (512, 150), (492, 142)]],
                   shadow_color=QColor(92, 16, 28, 160), ink_color=(72, 14, 24, 190), w_min=0.7, w_max=1.4, tension=0.2)

    # FIERCE UFOTABLE ANIME EYE (sclera, deep crimson-burgundy iris, dark pupil, bright cyan-white reflections, sharp upper/lower lashes!)
    p.setPen(Qt.PenStyle.NoPen)
    eye_white = poly_path([(516, 169), (546, 164), (548, 177), (522, 179)])
    p.setBrush(QColor(250, 253, 255))
    p.drawPath(eye_white)
    # Upper sclera shadow
    p.setBrush(QColor(168, 188, 212, 140))
    p.drawPath(poly_path([(516, 169), (546, 164), (547, 170), (518, 173)]))
    # Multi-layered crimson-garnet anime iris
    ir_g = QRadialGradient(535, 172, 9.5)
    ir_g.setColorAt(0.0, QColor(42, 8, 14))
    ir_g.setColorAt(0.45, QColor(158, 24, 42))
    ir_g.setColorAt(0.85, QColor(224, 62, 76))
    ir_g.setColorAt(1.0, QColor(92, 12, 22))
    p.setBrush(ir_g)
    p.drawEllipse(QPointF(535.5, 172.0), 7.6, 7.2)
    p.setBrush(QColor(18, 6, 10))
    p.drawEllipse(QPointF(536.2, 172.0), 3.4, 3.6)
    # Crisp cyan-white ufotable dual catchlights
    p.setBrush(QColor(246, 254, 255))
    p.drawEllipse(QPointF(539.5, 168.8), 2.6, 2.4)
    p.setBrush(QColor(155, 244, 255, 220))
    p.drawEllipse(QPointF(532.0, 175.8), 1.6, 1.3)
    # Sharp thick upper eyelash + fierce furrowed brow + determined clenched mouth
    draw_tapered_ink(p, chain_from_polyline([(512, 170), (532, 162), (550, 164)]),
                     w_min=1.6, w_max=4.2, color=INK_SUMI, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(522, 179), (544, 178)]),
                     w_min=0.8, w_max=1.6, color=INK_SUMI, shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(510, 158), (534, 155), (552, 159)]),
                     w_min=1.4, w_max=3.4, color=(26, 12, 18, 245), shadow_dir=SHADOW_DIR)
    draw_tapered_ink(p, chain_from_polyline([(540, 203), (552, 202), (558, 204)]),
                     w_min=1.0, w_max=2.1, color=(108, 46, 48, 235), shadow_dir=SHADOW_DIR)

    # Iconic Hanafuda earring swinging dynamically in the night wind!
    ear_pts = [(460, 194), (474, 192), (464, 232), (448, 234)]
    draw_cel_shape(p, ear_pts, QColor(246, 250, 255), ink_color=INK_SUMI, w_min=1.0, w_max=1.8, tension=0.08)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(218, 42, 48))
    p.drawEllipse(QPointF(462, 207), 5.2, 5.2)
    p.setBrush(QColor(34, 40, 56))
    p.drawPath(poly_path([(451, 228), (460, 218), (466, 226)]))

    # 5. SCULPTED LAYERED BURGUNDY-BLACK ANIME HAIR SPIKES (14+ sharp windswept locks with specular halo!)
    hair_main = [
        (458, 174), (402, 168), (434, 146), (382, 134), (424, 114),
        (394, 88), (446, 94), (442, 60), (484, 82), (508, 56),
        (526, 86), (562, 74), (552, 108), (578, 116), (554, 144),
        (536, 132), (514, 134), (492, 144), (474, 166)
    ]
    hr_g = QLinearGradient(385, 60, 578, 172)
    hr_g.setColorAt(0.00, QColor(12, 8, 16))
    hr_g.setColorAt(0.55, QColor(58, 14, 24))
    hr_g.setColorAt(0.88, QColor(134, 34, 48))
    hr_g.setColorAt(1.00, QColor(196, 84, 96))
    draw_cel_shape(p, hair_main, hr_g,
                   shadow_polys=[[(382, 134), (446, 94), (474, 166), (402, 168)]],
                   shadow_color=QColor(10, 8, 18, 165),
                   rim_pts=[(508, 60), (560, 78), (576, 116), (554, 142)],
                   w_min=1.4, w_max=3.2, tension=0.16)
    # Sharp anime hair highlight zigzags
    for hline in [
        [(448, 104), (486, 94), (528, 102)],
        [(430, 128), (472, 114), (512, 118)],
    ]:
        draw_tapered_ink(p, chain_from_polyline(hline, tension=0.3),
                         w_min=1.2, w_max=3.4, color=(198, 92, 112, 165), shadow_dir=SHADOW_DIR)

    # 6. WIDE HAORI SLEEVE + MUSCULAR FOREARM + SCULPTED HANDS + DIAMOND-WRAPPED NICHIRIN KATANA!
    # Back arm reaching across torso to grip hilt
    sleeve_near = [(452, 258), (532, 282), (596, 336), (562, 386), (484, 372), (434, 326)]
    s_segs = chain_from_polyline(sleeve_near, tension=0.22, closed=True)
    s_path = path_from_segments(s_segs, closed=True)
    p.save()
    p.setClipPath(s_path)
    p.fillRect(QRectF(420, 245, 200, 160), QColor(16, 126, 94))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(12, 16, 24, 232))
    for r in range(0, 6):
        for c in range(0, 7):
            if (r + c) % 2 == 0:
                p.drawRect(QRectF(424 + c * 30, 248 + r * 30, 30, 30))
    p.setBrush(QColor(6, 18, 34, 140))
    p.drawPath(poly_path([(434, 326), (562, 386), (596, 355), (485, 335)]))
    p.restore()
    draw_tapered_ink(p, s_segs, w_min=1.6, w_max=3.4, color=INK_SUMI, shadow_dir=SHADOW_DIR)

    # Katana hilt (tsuka) + ornate sun-wheel tsuba guard + gleaming black Nichirin blade sweeping diagonally up-right!
    gx, gy = 602.0, 342.0
    ang = -0.52  # dramatic heroic upward-right battle slash angle
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx

    # Tsuka hilt with crimson-under-black diamond wrap!
    tail_x, tail_y = gx - dx * 92, gy - dy * 92
    hilt_poly = [
        (tail_x + nx * 7.5, tail_y + ny * 7.5), (gx + nx * 8.0, gy + ny * 8.0),
        (gx - nx * 8.0, gy - ny * 8.0), (tail_x - nx * 7.5, tail_y - ny * 7.5)
    ]
    draw_cel_shape(p, hilt_poly, QColor(16, 18, 26), ink_color=INK_SUMI, w_min=1.2, w_max=2.2, tension=0.05)
    # Crimson diamond tsuka-ito accents
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(178, 36, 48))
    for k in range(1, 6):
        tx = tail_x + dx * (k * 15)
        ty = tail_y + dy * (k * 15)
        p.drawPolygon(poly_path([
            (tx + dx * 4.5, ty + dy * 4.5), (tx + nx * 4.2, ty + ny * 4.2),
            (tx - dx * 4.5, ty - dy * 4.5), (tx - nx * 4.2, ty - ny * 4.2)
        ]).toFillPolygon())

    # Ornate black-and-gold tsuba handguard
    tsuba_pts = [
        (gx + nx * 20, gy + ny * 20), (gx + dx * 6 + nx * 16, gy + dy * 6 + ny * 16),
        (gx + dx * 6 - nx * 16, gy + dy * 6 - ny * 16), (gx - nx * 20, gy - ny * 20)
    ]
    draw_cel_shape(p, tsuba_pts, QColor(28, 32, 42), ink_color=(224, 186, 98, 240), w_min=1.2, w_max=2.2, tension=0.1)

    # Gleaming Nichirin jet-black blade with razor-sharp glowing cyan hamon edge!
    tip_x, tip_y = gx + dx * 455, gy + dy * 455
    mid_x, mid_y = gx + dx * 235 + nx * 12, gy + dy * 235 + ny * 12
    blade_pts = [
        (gx + dx * 6 + nx * 7.5, gy + dy * 6 + ny * 7.5),
        (mid_x + nx * 6.5, mid_y + ny * 6.5),
        (tip_x, tip_y),
        (mid_x - nx * 5.0, mid_y - ny * 5.0),
        (gx + dx * 6 - nx * 6.5, gy + dy * 6 - ny * 6.5),
    ]
    bl_g = QLinearGradient(gx, gy, tip_x, tip_y)
    bl_g.setColorAt(0.00, QColor(14, 20, 32))
    bl_g.setColorAt(0.45, QColor(28, 52, 82))
    bl_g.setColorAt(0.85, QColor(92, 198, 238))
    bl_g.setColorAt(1.00, QColor(244, 254, 255))
    draw_cel_shape(p, blade_pts, bl_g,
                   rim_pts=[(gx + dx * 8 - nx * 5.5, gy + dy * 8 - ny * 5.5), (mid_x - nx * 4.5, mid_y - ny * 4.5), (tip_x, tip_y)],
                   rim_color=(236, 253, 255, 255), ink_color=(188, 244, 255, 240), w_min=1.0, w_max=2.4, tension=0.18)

    # Sculpted double-handed grip wrapped cleanly around tsuka hilt (individual knuckles & fingers!)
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
        # Finger crease lines
        for fi in (-5, 1, 7):
            fx = hx + dx * fi
            fy = hy + dy * fi
            draw_tapered_ink(p, chain_from_polyline([(fx + nx * 11, fy + ny * 11), (fx - nx * 9, fy - ny * 9)]),
                             w_min=0.7, w_max=1.3, color=INK_SKIN)

    p.end()
    return img

def build_satsuei_glow():
    # ufotable Satsuei optical T-light bloom + blade spark flare
    img = new_layer_image(W, H)
    p = make_painter(img)
    p.setPen(Qt.PenStyle.NoPen)
    # Electric cyan glow radiating from blade & crashing wave
    for gx, gy, gr, col in [
        (820, 390, 320, QColor(52, 212, 255, 115)),
        (1000, 195, 220, QColor(145, 245, 255, 125)),
        (600, 340, 180, QColor(78, 224, 255, 85)),
    ]:
        rg = QRadialGradient(gx, gy, gr)
        rg.setColorAt(0.0, col)
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(gx, gy), gr, gr)
    p.end()
    return img

def run(args=None):
    print("[Track A Cycle A4] Building 8+/10 Demon Slayer Water Breathing Master in Krita 6.0.1...", flush=True)
    doc = KritaCinemaDoc(W, H, title="TrackA_DemonSlayer_Cycle4_8Plus")
    doc.add_qimage_layer("01_Sky_FullMoon", build_sky_and_moon(), blend="normal", opacity=255)
    bg, beams = build_bamboo_bijutsu()
    doc.add_qimage_layer("02_Bijutsu_Bamboo_Forest", bg, blend="normal", opacity=255)
    beam_node = doc.add_qimage_layer("03_Volumetric_Moonbeams", beams, blend="screen", opacity=225)
    doc.apply_gaussian_blur(beam_node, radius=14.0)
    doc.add_qimage_layer("04_VFX_Water_Behind", build_water_breathing(behind=True), blend="normal", opacity=250)
    doc.add_qimage_layer("05_Hero_Swordsman_3ToneCel", build_hero_swordsman_8plus(), blend="normal", opacity=255)
    doc.add_qimage_layer("06_VFX_Water_Front", build_water_breathing(behind=False), blend="normal", opacity=255)
    glow_node = doc.add_qimage_layer("07_Satsuei_Cyan_Bloom", build_satsuei_glow(), blend="screen", opacity=230)
    doc.apply_gaussian_blur(glow_node, radius=24.0)
    doc.add_film_grain_layer("08_Satsuei_35mm_Grain", strength=7.5, seed=404, opacity=58)

    out_dir = "/root/krita_studio/out"
    os.makedirs(out_dir, exist_ok=True)
    kra_path = os.path.join(out_dir, "track_a_cycle4.kra")
    png_path = os.path.join(out_dir, "track_a_cycle4.png")
    doc.save_and_export(kra_path, png_path)
    print("RENDERED_A4_OK", os.path.getsize(kra_path), os.path.getsize(png_path), flush=True)
    sys.stdout.flush()
    os._exit(0)
