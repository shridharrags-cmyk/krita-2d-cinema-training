import os, sys, math, zipfile
import numpy as np
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QImage, QPainter, QPainterPath, QColor, QBrush, QPen,
    QLinearGradient, QRadialGradient
)

def _hash_noise(u, seed):
    return (
        0.65 * math.sin(u * 13.7 + seed * 1.91)
        + 0.35 * math.cos(u * 29.3 + seed * 3.17)
    )

def eval_cubic_chain(segments, samples_per_seg=28):
    """
    segments: list of (p0, c1, c2, p3) tuples of (x, y)
    Returns arrays: xs, ys, nx, ny, kappa, u
    """
    pts = []
    for seg_i, (p0, c1, c2, p3) in enumerate(segments):
        n = samples_per_seg
        start_k = 0 if seg_i == 0 else 1
        for k in range(start_k, n + 1):
            t = k / n
            mt = 1.0 - t
            x = mt**3*p0[0] + 3*mt**2*t*c1[0] + 3*mt*t**2*c2[0] + t**3*p3[0]
            y = mt**3*p0[1] + 3*mt**2*t*c1[1] + 3*mt*t**2*c2[1] + t**3*p3[1]
            pts.append((x, y))
    pts = np.asarray(pts, dtype=np.float64)
    if len(pts) < 3:
        return None
    diffs = np.diff(pts, axis=0)
    ds = np.hypot(diffs[:, 0], diffs[:, 1])
    s = np.concatenate([[0.0], np.cumsum(ds)])
    total = s[-1] if s[-1] > 1e-6 else 1.0
    u = s / total

    # Tangents & normals
    dx = np.gradient(pts[:, 0])
    dy = np.gradient(pts[:, 1])
    mag = np.hypot(dx, dy)
    mag = np.where(mag < 1e-6, 1.0, mag)
    tx, ty = dx / mag, dy / mag
    nx, ny = -ty, tx

    # Curvature kappa = |x'y'' - y'x''| / (x'^2 + y'^2)^(3/2)
    ddx = np.gradient(dx)
    ddy = np.gradient(dy)
    kappa = np.abs(dx * ddy - dy * ddx) / (mag ** 3 + 1e-6)
    return pts[:, 0], pts[:, 1], nx, ny, kappa, u

def chain_from_polyline(points, tension=0.33, closed=False):
    """Convert a list of (x, y) control points into smooth C1 Catmull-Rom cubic Bezier segments."""
    pts = [tuple(p) for p in points]
    n = len(pts)
    if n < 2:
        return []
    segs = []
    count = n if closed else n - 1
    for i in range(count):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 2.0,
              p1[1] + (p2[1] - p0[1]) * tension / 2.0)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 2.0,
              p2[1] - (p3[1] - p1[1]) * tension / 2.0)
        segs.append((p1, c1, c2, p2))
    return segs

def path_from_segments(segments, closed=False):
    path = QPainterPath()
    if not segments:
        return path
    p0 = segments[0][0]
    path.moveTo(p0[0], p0[1])
    for (_, c1, c2, p3) in segments:
        path.cubicTo(c1[0], c1[1], c2[0], c2[1], p3[0], p3[1])
    if closed:
        path.closeSubpath()
    return path

def draw_tapered_ink(
    painter, segments, w_min=1.0, w_max=3.8, color=(16, 18, 28, 255),
    taper_in=0.14, taper_out=0.16, curv_gain=1.35, shadow_dir=None,
    boil_seed=None, boil_amp=0.0, samples_per_seg=24
):
    """
    Viviani & Flash (1995) curvature-driven tapered ink contour +
    Winkenbach & Salesin (1994) shadow-side thickening + organic nib taper.
    """
    res = eval_cubic_chain(segments, samples_per_seg=samples_per_seg)
    if res is None:
        return
    xs, ys, nx, ny, kappa, u = res
    n = len(xs)

    # Asymmetric entry/exit nib taper
    taper = np.ones(n, dtype=np.float64)
    if taper_in > 0:
        m = u < taper_in
        taper[m] = np.sin(0.5 * math.pi * (u[m] / taper_in) ** 0.75) ** 0.6
    if taper_out > 0:
        m = u > (1.0 - taper_out)
        taper[m] *= np.sin(0.5 * math.pi * ((1.0 - u[m]) / taper_out) ** 0.75) ** 0.6

    # Curvature thickening (slow at tight bends -> richer ink)
    curv_factor = 1.0 + curv_gain * np.power(np.clip(kappa, 0.0, 0.12), 1.0 / 3.0)
    widths = (w_min + (w_max - w_min) * np.clip((curv_factor - 1.0) * 1.4, 0.0, 1.0)) * taper

    # Shadow-side thickening (normal pointing away from light gets heavier)
    if shadow_dir is not None:
        sdx, sdy = shadow_dir
        smag = math.hypot(sdx, sdy) or 1.0
        sdx, sdy = sdx / smag, sdy / smag
        align = np.clip(nx * sdx + ny * sdy, -1.0, 1.0)
        widths *= (0.72 + 0.48 * (0.5 + 0.5 * align))

    # Optional subtle 8fps line boil
    if boil_seed is not None and boil_amp > 0.0:
        bx = np.array([_hash_noise(ui, boil_seed) * boil_amp for ui in u])
        by = np.array([_hash_noise(ui, boil_seed + 17.3) * boil_amp for ui in u])
        xs = xs + bx
        ys = ys + by

    half_w = widths * 0.5
    lx = xs + nx * half_w
    ly = ys + ny * half_w
    rx = xs - nx * half_w
    ry = ys - ny * half_w

    path = QPainterPath()
    path.moveTo(lx[0], ly[0])
    for i in range(1, n):
        path.lineTo(lx[i], ly[i])
    for i in range(n - 1, -1, -1):
        path.lineTo(rx[i], ry[i])
    path.closeSubpath()

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(*color))
    painter.drawPath(path)

def draw_sumie_bristle_ribbon(
    painter, segments, w_start=18.0, w_end=3.0, color=(12, 16, 28, 235),
    bristles=11, dry_start=0.45, seed=1, samples_per_seg=32
):
    """
    Strassmann (1986) multi-bristle sumi-e dry-brush calligraphy stroke.
    """
    res = eval_cubic_chain(segments, samples_per_seg=samples_per_seg)
    if res is None:
        return
    xs, ys, nx, ny, kappa, u = res
    n = len(xs)
    rng = np.random.default_rng(seed)

    # Outer envelope width
    env = w_start * (1.0 - u) + w_end * u
    env *= np.sin(np.clip(u, 0.0, 1.0) ** 0.55 * math.pi * 0.92 + 0.08)

    r, g, b, a = color
    for bi in range(bristles):
        frac = (bi / max(1, bristles - 1)) * 2.0 - 1.0  # -1..+1
        radial = abs(frac)
        # Outer bristles dry out earlier (arcsin pressure threshold)
        deplete_u = dry_start + (1.0 - dry_start) * (1.0 - 0.65 * radial) + rng.uniform(-0.08, 0.08)
        bw_scale = rng.uniform(0.11, 0.24) * (1.15 - 0.35 * radial)
        wobble_phase = rng.uniform(0, 6.28)
        wobble_freq = rng.uniform(8.0, 22.0)

        offset = frac * env * 0.48 + np.sin(u * wobble_freq + wobble_phase) * (env * 0.05)
        bxs = xs + nx * offset
        bys = ys + ny * offset

        # Visibility mask where bristle still has ink
        mask = u <= deplete_u
        idx = np.where(mask)[0]
        if len(idx) < 3:
            continue
        i0, i1 = idx[0], idx[-1]
        sub_u = (u[i0:i1+1] - u[i0]) / max(1e-6, u[i1] - u[i0])
        sub_w = env[i0:i1+1] * bw_scale * np.sin(np.clip(sub_u, 0, 1) * math.pi) ** 0.45

        lx = bxs[i0:i1+1] + nx[i0:i1+1] * sub_w * 0.5
        ly = bys[i0:i1+1] + ny[i0:i1+1] * sub_w * 0.5
        rx = bxs[i0:i1+1] - nx[i0:i1+1] * sub_w * 0.5
        ry = bys[i0:i1+1] - ny[i0:i1+1] * sub_w * 0.5

        path = QPainterPath()
        path.moveTo(lx[0], ly[0])
        for k in range(1, len(lx)):
            path.lineTo(lx[k], ly[k])
        for k in range(len(rx) - 1, -1, -1):
            path.lineTo(rx[k], ry[k])
        path.closeSubpath()

        ba = int(a * (0.55 + 0.45 * (1.0 - radial)) * rng.uniform(0.75, 1.0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(r, g, b, max(25, min(255, ba))))
        painter.drawPath(path)

def new_layer_image(w, h):
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    return img

def make_painter(img):
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    return p

def qimage_to_bgra_bytes(img):
    """QImage Format_ARGB32 on little-endian ARM64/x64 is already BGRA in memory."""
    if img.format() != QImage.Format.Format_ARGB32:
        img = img.convertToFormat(QImage.Format.Format_ARGB32)
    ptr = img.constBits()
    ptr.setsize(img.sizeInBytes())
    return bytes(ptr)

def smooth_noise_2d(h, w, gh, gw, seed=1):
    rng = np.random.default_rng(seed)
    grid = rng.uniform(0.0, 1.0, (gh, gw)).astype(np.float32)
    y = np.linspace(0, gh - 1, h, dtype=np.float32)
    x = np.linspace(0, gw - 1, w, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = (y - yi)[:, None]
    xf = (x - xi)[None, :]
    yi1 = np.minimum(yi + 1, gh - 1)
    xi1 = np.minimum(xi + 1, gw - 1)
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    v00 = grid[yi[:, None], xi[None, :]]
    v01 = grid[yi[:, None], xi1[None, :]]
    v10 = grid[yi1[:, None], xi[None, :]]
    v11 = grid[yi1[:, None], xi1[None, :]]
    return (v00 * (1 - xf) + v01 * xf) * (1 - yf) + (v10 * (1 - xf) + v11 * xf) * yf

class KritaCinemaDoc:
    """Native Krita 6.0.1 multi-layer .kra builder with Satsuei filters & export."""
    def __init__(self, width=1280, height=720, title="CinemaCut"):
        import krita
        self.w = width
        self.h = height
        self.app = krita.Krita.instance()
        self.doc = self.app.createDocument(width, height, title, "RGBA", "U8", "", 150.0)
        self.doc.setBatchmode(True)
        self.root = self.doc.rootNode()
        for ch in list(self.root.childNodes()):
            self.root.removeChildNode(ch)
        self.layers = {}

    def add_qimage_layer(self, name, img, blend="normal", opacity=255):
        node = self.doc.createNode(name, "paintlayer")
        self.root.addChildNode(node, None)
        node.setPixelData(qimage_to_bgra_bytes(img), 0, 0, self.w, self.h)
        node.setBlendingMode(blend)
        node.setOpacity(opacity)
        self.layers[name] = node
        return node

    def add_bgra_layer(self, name, bgra_bytes, blend="normal", opacity=255):
        node = self.doc.createNode(name, "paintlayer")
        self.root.addChildNode(node, None)
        node.setPixelData(bgra_bytes, 0, 0, self.w, self.h)
        node.setBlendingMode(blend)
        node.setOpacity(opacity)
        self.layers[name] = node
        return node

    def apply_gaussian_blur(self, node, radius=12.0):
        flt = self.app.filter("gaussian blur")
        cfg = flt.configuration()
        cfg.setProperty("horizRadius", float(radius))
        cfg.setProperty("vertRadius", float(radius))
        cfg.setProperty("lockAspect", True)
        flt.setConfiguration(cfg)
        flt.apply(node, 0, 0, self.w, self.h)

    def add_film_grain_layer(self, name="11_Satsuei_FilmGrain", strength=11.0, seed=77, opacity=75):
        # Clumped organic 35mm film grain (2x2 clumped + fine)
        n1 = smooth_noise_2d(self.h, self.w, self.h // 2, self.w // 2, seed=seed)
        rng = np.random.default_rng(seed + 13)
        n2 = rng.normal(0.0, 1.0, (self.h, self.w)).astype(np.float32)
        g = np.clip(128.0 + (n1 - 0.5) * strength * 2.4 + n2 * strength * 0.55, 0, 255).astype(np.uint8)
        a = np.full((self.h, self.w), 255, dtype=np.uint8)
        bgra = np.stack([g, g, g, a], axis=-1).tobytes()
        return self.add_bgra_layer(name, bgra, blend="overlay", opacity=opacity)

    def save_and_export(self, kra_path, png_path, preview_jpg_path=None):
        self.doc.refreshProjection()
        self.doc.waitForDone()
        self.doc.saveAs(kra_path)
        with zipfile.ZipFile(kra_path, "r") as zf:
            with open(png_path, "wb") as f:
                f.write(zf.read("mergedimage.png"))
        if preview_jpg_path:
            qimg = QImage(png_path)
            scaled = qimg.scaled(640, 360, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            scaled.save(preview_jpg_path, "JPG", 84)
        return png_path
