import math, random
import numpy as np
from scipy.ndimage import gaussian_filter
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QImage, QPainter, QPainterPath, QColor, QPen, QBrush, QPolygonF

def new_layer_image(w, h):
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    return img

def make_painter(img):
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    return p

def qimage_to_rgba(img):
    img_rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
    ptr = img_rgba.bits()
    ptr.setsize(img_rgba.height() * img_rgba.width() * 4)
    return np.frombuffer(ptr, dtype=np.uint8).reshape((img_rgba.height(), img_rgba.width(), 4)).copy()

def rgba_to_qimage(arr):
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    h, w, _ = arr.shape
    return QImage(arr.data, w, h, w * 4, QImage.Format.Format_RGBA8888).copy()

def blur_qimage(img, sigma=12.0):
    arr = qimage_to_rgba(img).astype(np.float32)
    for c in range(4):
        arr[:, :, c] = gaussian_filter(arr[:, :, c], sigma=sigma)
    return rgba_to_qimage(np.clip(arr, 0, 255).astype(np.uint8))

def screen_composite(base_rgb_f, glow_rgba, opacity=0.70):
    g = glow_rgba.astype(np.float32) / 255.0
    a = g[:, :, 3:4] * opacity
    g_rgb = g[:, :, :3] * a
    return 1.0 - (1.0 - base_rgb_f) * (1.0 - g_rgb)

def add_film_grain(rgb_f, strength=0.022, seed=42):
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, strength, size=(rgb_f.shape[0], rgb_f.shape[1], 1)).astype(np.float32)
    return np.clip(rgb_f + noise, 0.0, 1.0)

def chain_from_polyline(points, tension=0.33, closed=False):
    pts = [np.array(pt, dtype=np.float64) for pt in points]
    n = len(pts)
    if n < 2:
        return []
    segs = []
    count = n if closed else n - 1
    for i in range(count):
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[0]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[-1]
        c1 = p1 + (p2 - p0) * (tension / 2.0)
        c2 = p2 - (p3 - p1) * (tension / 2.0)
        segs.append((tuple(p1), tuple(c1), tuple(c2), tuple(p2)))
    return segs

def path_from_segments(segments, closed=False):
    path = QPainterPath()
    if not segments:
        return path
    path.moveTo(segments[0][0][0], segments[0][0][1])
    for _, c1, c2, p2 in segments:
        path.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        path.closeSubpath()
    return path

def eval_cubic_chain(segments, samples_per_seg=22):
    xs, ys, nxs, nys, kappas, us = [], [], [], [], [], []
    n_seg = len(segments)
    for si, (p0, p1, p2, p3) in enumerate(segments):
        p0 = np.array(p0, dtype=np.float64)
        p1 = np.array(p1, dtype=np.float64)
        p2 = np.array(p2, dtype=np.float64)
        p3 = np.array(p3, dtype=np.float64)
        ts = np.linspace(0.0, 1.0, samples_per_seg, endpoint=(si == n_seg - 1))
        for t in ts:
            mt = 1.0 - t
            pt = mt**3 * p0 + 3 * mt**2 * t * p1 + 3 * mt * t**2 * p2 + t**3 * p3
            d1 = 3 * mt**2 * (p1 - p0) + 6 * mt * t * (p2 - p1) + 3 * t**2 * (p3 - p2)
            d2 = 6 * mt * (p2 - 2 * p1 + p0) + 6 * t * (p3 - 2 * p2 + p1)
            sp = np.hypot(d1[0], d1[1]) + 1e-6
            tx, ty = d1[0] / sp, d1[1] / sp
            nx, ny = -ty, tx
            kap = abs(d1[0] * d2[1] - d1[1] * d2[0]) / (sp**3 + 1e-6)
            xs.append(pt[0]); ys.append(pt[1])
            nxs.append(nx); nys.append(ny)
            kappas.append(kap)
            us.append((si + t) / max(1, n_seg))
    return (np.array(xs), np.array(ys), np.array(nxs), np.array(nys), np.array(kappas), np.array(us))

def draw_tapered_ink(painter, segments, w_min=1.0, w_max=3.0, color=(10, 14, 24, 250), shadow_dir=(0.72, 0.69)):
    if not segments:
        return
    xs, ys, nxs, nys, kappas, us = eval_cubic_chain(segments, samples_per_seg=14)
    if len(xs) < 2:
        return
    sdx, sdy = shadow_dir
    left_pts, right_pts = [], []
    for i in range(len(xs)):
        u = us[i]
        taper = math.sin(max(0.0, min(1.0, u)) * math.pi) ** 0.35
        sh_boost = 0.5 + 0.5 * max(0.0, nxs[i] * sdx + nys[i] * sdy)
        curv_boost = min(1.0, kappas[i] * 38.0) * 0.25
        w = (w_min + (w_max - w_min) * (0.45 * taper + 0.40 * sh_boost + curv_boost)) * 0.5
        left_pts.append(QPointF(xs[i] + nxs[i] * w, ys[i] + nys[i] * w))
        right_pts.append(QPointF(xs[i] - nxs[i] * w, ys[i] - nys[i] * w))
    poly = QPolygonF(left_pts + right_pts[::-1])
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(*color))
    painter.drawPolygon(poly)

def draw_sumie_bristle_ribbon(painter, segments, w_start=18.0, w_end=3.0, color=(10, 40, 100, 230),
                              bristles=9, dry_start=0.45, seed=1, samples_per_seg=18):
    if not segments:
        return
    xs, ys, nxs, nys, _, us = eval_cubic_chain(segments, samples_per_seg=samples_per_seg)
    if len(xs) < 2:
        return
    rng = random.Random(seed)
    r, g, b, a = color
    for bi in range(bristles):
        frac = (bi / max(1, bristles - 1)) * 2.0 - 1.0
        jitter = rng.uniform(-0.12, 0.12)
        b_alpha = int(a * rng.uniform(0.68, 1.0))
        path = QPainterPath()
        started = False
        for i in range(len(xs)):
            u = us[i]
            w_cur = w_start * (1.0 - u) + w_end * u
            off = (frac + jitter * math.sin(u * 14.0 + bi)) * w_cur * 0.48
            px, py = xs[i] + nxs[i] * off, ys[i] + nys[i] * off
            if not started:
                path.moveTo(px, py)
                started = True
            else:
                path.lineTo(px, py)
        bw = max(1.0, (w_start + w_end) * 0.5 / max(2.2, bristles * 0.55))
        pen = QPen(QColor(r, g, b, b_alpha), bw, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
