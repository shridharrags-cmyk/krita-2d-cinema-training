import os, math
import numpy as np
from scipy.ndimage import gaussian_filter
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QImage, QPainter, QPainterPath, QColor, QPen, QBrush, QTransform

def new_layer(w=1280, h=720):
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    return img

def make_painter(img):
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    return p

def qimage_to_rgba_float(img):
    # Convert Format_ARGB32_Premultiplied or Format_RGBA8888 to float32 [H,W,4] in [0,1] (straight alpha)
    rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
    w, h = rgba.width(), rgba.height()
    ptr = rgba.bits()
    ptr.setsize(h * w * 4)
    arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, w, 4)).astype(np.float32) / 255.0
    return arr

def blur_rgba(arr, sigma=12.0):
    if sigma <= 0.1:
        return arr
    # Blur premultiplied RGB and A cleanly so transparent edges never bleed dark halos
    a = arr[..., 3:4]
    pm_rgb = arr[..., :3] * a
    out = np.empty_like(arr)
    for c in range(3):
        out[..., c] = gaussian_filter(pm_rgb[..., c], sigma=sigma)
    out[..., 3] = gaussian_filter(arr[..., 3], sigma=sigma)
    safe_a = np.maximum(out[..., 3:4], 1e-5)
    out[..., :3] = np.clip(out[..., :3] / safe_a, 0.0, 1.0)
    out[..., 3] = np.clip(out[..., 3], 0.0, 1.0)
    return out

def composite_layers(layers, grain_strength=0.024, grain_seed=0):
    """
    layers: list of (arr_rgba_float, blend_mode, opacity_0_to_1)
    blend_mode: 'normal', 'screen', 'multiply', 'add'
    Returns uint8 RGB [H, W, 3]
    """
    h, w = layers[0][0].shape[:2]
    dst_rgb = np.zeros((h, w, 3), dtype=np.float32)
    for arr, mode, op in layers:
        a = np.clip(arr[..., 3:4] * op, 0.0, 1.0)
        src = arr[..., :3]
        if mode == "normal":
            dst_rgb = src * a + dst_rgb * (1.0 - a)
        elif mode == "screen":
            blended = 1.0 - (1.0 - dst_rgb) * (1.0 - src)
            dst_rgb = blended * a + dst_rgb * (1.0 - a)
        elif mode == "multiply":
            blended = dst_rgb * src
            dst_rgb = blended * a + dst_rgb * (1.0 - a)
        elif mode == "add":
            blended = np.clip(dst_rgb + src, 0.0, 1.0)
            dst_rgb = blended * a + dst_rgb * (1.0 - a)

    if grain_strength > 0:
        rng = np.random.default_rng(grain_seed)
        # Clumped 35mm cinema grain (half-res upsampled smoothly)
        gh, gw = h // 2, w // 2
        g = rng.normal(0.0, grain_strength, (gh, gw, 1)).astype(np.float32)
        g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)
        dst_rgb = np.clip(dst_rgb + g, 0.0, 1.0)

    return (dst_rgb * 255.0 + 0.5).astype(np.uint8)

def save_rgb_png(rgb_u8, path):
    h, w, _ = rgb_u8.shape
    c = np.ascontiguousarray(rgb_u8)
    img = QImage(c.data, w, h, w * 3, QImage.Format.Format_RGB888)
    img.save(path, "PNG")

# --- Organic Brush Engine (ported from krita_cinema_engine.py) ---
def _hash_noise(u, seed):
    return math.sin(u * 12.9898 + seed * 78.233) * 43758.5453 % 1.0

def eval_cubic_chain(segments, samples_per_seg=22):
    pts, tangs, curvs, s_vals = [], [], [], []
    s_acc = 0.0
    prev = None
    for (p0, p1, p2, p3) in segments:
        for i in range(samples_per_seg):
            t = i / float(samples_per_seg)
            mt = 1.0 - t
            x = mt**3*p0[0] + 3*mt**2*t*p1[0] + 3*mt*t**2*p2[0] + t**3*p3[0]
            y = mt**3*p0[1] + 3*mt**2*t*p1[1] + 3*mt*t**2*p2[1] + t**3*p3[1]
            dx = 3*mt**2*(p1[0]-p0[0]) + 6*mt*t*(p2[0]-p1[0]) + 3*t**2*(p3[0]-p2[0])
            dy = 3*mt**2*(p1[1]-p0[1]) + 6*mt*t*(p2[1]-p1[1]) + 3*t**2*(p3[1]-p2[1])
            ddx = 6*mt*(p2[0]-2*p1[0]+p0[0]) + 6*t*(p3[0]-2*p2[0]+p1[0])
            ddy = 6*mt*(p2[1]-2*p1[1]+p0[1]) + 6*t*(p3[1]-2*p2[1]+p1[1])
            spd = math.hypot(dx, dy) + 1e-6
            kappa = abs(dx*ddy - dy*ddx) / (spd**3)
            if prev is not None:
                s_acc += math.hypot(x - prev[0], y - prev[1])
            pts.append((x, y))
            tangs.append((dx / spd, dy / spd))
            curvs.append(kappa)
            s_vals.append(s_acc)
            prev = (x, y)
    p3 = segments[-1][3]
    if prev is not None:
        s_acc += math.hypot(p3[0] - prev[0], p3[1] - prev[1])
    pts.append(p3)
    tangs.append(tangs[-1] if tangs else (1.0, 0.0))
    curvs.append(curvs[-1] if curvs else 0.0)
    s_vals.append(s_acc)
    return pts, tangs, curvs, s_vals

def chain_from_polyline(points, tension=0.35, closed=False):
    pts = list(points)
    n = len(pts)
    if n < 2:
        return []
    segs = []
    if closed:
        for i in range(n):
            p_prev = pts[(i - 1) % n]
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            p_next = pts[(i + 2) % n]
            c1 = (p0[0] + (p1[0] - p_prev[0]) * tension / 2.0,
                  p0[1] + (p1[1] - p_prev[1]) * tension / 2.0)
            c2 = (p1[0] - (p_next[0] - p0[0]) * tension / 2.0,
                  p1[1] - (p_next[1] - p0[1]) * tension / 2.0)
            segs.append((p0, c1, c2, p1))
    else:
        for i in range(n - 1):
            p_prev = pts[max(0, i - 1)]
            p0 = pts[i]
            p1 = pts[i + 1]
            p_next = pts[min(n - 1, i + 2)]
            c1 = (p0[0] + (p1[0] - p_prev[0]) * tension / 2.0,
                  p0[1] + (p1[1] - p_prev[1]) * tension / 2.0)
            c2 = (p1[0] - (p_next[0] - p0[0]) * tension / 2.0,
                  p1[1] - (p_next[1] - p0[1]) * tension / 2.0)
            segs.append((p0, c1, c2, p1))
    return segs

def path_from_segments(segments, closed=False):
    path = QPainterPath()
    if not segments:
        return path
    path.moveTo(segments[0][0][0], segments[0][0][1])
    for (_, c1, c2, p1) in segments:
        path.cubicTo(c1[0], c1[1], c2[0], c2[1], p1[0], p1[1])
    if closed:
        path.closeSubpath()
    return path

def draw_tapered_ink(painter, segments, w_min=0.9, w_max=2.6, color=(20, 20, 28, 245),
                     shadow_dir=(-0.7, 0.7), boil_seed=0, boil_amp=0.0):
    if not segments:
        return
    pts, tangs, curvs, s_vals = eval_cubic_chain(segments, samples_per_seg=16)
    total_s = max(s_vals[-1], 1e-4)
    left_pts, right_pts = [], []
    sdx, sdy = shadow_dir
    for i, ((x, y), (tx, ty), k, s) in enumerate(zip(pts, tangs, curvs, s_vals)):
        u = s / total_s
        nx, ny = -ty, tx
        # Viviani & Flash Two-Thirds Power Law + Winkenbach shadow thickening
        curv_fac = min(1.0, (k * 38.0) ** 0.33)
        shad_fac = max(0.0, nx * sdx + ny * sdy)
        taper = math.sin(min(1.0, max(0.0, u)) * math.pi) ** 0.32
        w = (w_min + (w_max - w_min) * (0.45 * curv_fac + 0.55 * shad_fac)) * (0.35 + 0.65 * taper)
        if boil_amp > 0:
            jitter = (_hash_noise(u * 25.0, boil_seed) - 0.5) * 2.0 * boil_amp
            x += nx * jitter
            y += ny * jitter
        hw = w * 0.5
        left_pts.append((x + nx * hw, y + ny * hw))
        right_pts.append((x - nx * hw, y - ny * hw))

    poly = QPainterPath()
    poly.moveTo(left_pts[0][0], left_pts[0][1])
    for px, py in left_pts[1:]:
        poly.lineTo(px, py)
    for px, py in reversed(right_pts):
        poly.lineTo(px, py)
    poly.closeSubpath()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(*color))
    painter.drawPath(poly)

def draw_sumie_bristle_ribbon(painter, segments, width_start=8.0, width_end=2.0,
                              color=(14, 24, 42, 235), bristles=7, seed=1):
    if not segments:
        return
    pts, tangs, _, s_vals = eval_cubic_chain(segments, samples_per_seg=18)
    total_s = max(s_vals[-1], 1e-4)
    for b in range(bristles):
        frac = (b / max(1, bristles - 1)) - 0.5
        path = QPainterPath()
        started = False
        for i, ((x, y), (tx, ty), s) in enumerate(zip(pts, tangs, s_vals)):
            u = s / total_s
            nx, ny = -ty, tx
            w = width_start * (1.0 - u) + width_end * u
            # Dry-brush split near tail
            if u > 0.72 and ((b + seed) % 3 == 0) and u > 0.85:
                continue
            off = frac * w * (0.85 + 0.3 * math.sin(u * 9.0 + b * 1.7 + seed))
            bx, by = x + nx * off, y + ny * off
            if not started:
                path.moveTo(bx, by)
                started = True
            else:
                path.lineTo(bx, by)
        alpha = int(color[3] * (0.62 + 0.38 * (1.0 - abs(frac) * 1.6)))
        bw = max(0.8, (width_start * 0.22) * (1.0 - abs(frac) * 0.7))
        pen = QPen(QColor(color[0], color[1], color[2], max(25, min(255, alpha))),
                   bw, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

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

def draw_smooth_poly(painter, pts, fill_brush, outline_color=None, w_min=0.9, w_max=2.2,
                     tension=0.36, shadow_dir=(-0.7, 0.7), boil_seed=0, boil_amp=0.0):
    segs = chain_from_polyline(pts, tension=tension, closed=True)
    path = path_from_segments(segs, closed=True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill_brush)
    painter.drawPath(path)
    if outline_color is not None:
        draw_tapered_ink(painter, segs, w_min=w_min, w_max=w_max,
                         color=outline_color, shadow_dir=shadow_dir,
                         boil_seed=boil_seed, boil_amp=boil_amp)
