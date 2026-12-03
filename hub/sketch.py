"""v3.29 · Dibujo «a mano» del tema Tinta: papel con textura, contornos de pluma que tiemblan, subrayados garabateados,
rotulador y tramas. Inspirado en el tema Ink Journal de Obsidian (xyndox, MIT): solo la idea, sin su código.

Todo se prepara UNA vez por tamaño y color (superficies en caché) y es determinista: el mismo rectángulo tiembla siempre igual,
así nada «baila» entre fotogramas. Solo pygame y random con semilla fija."""
import math
import random

import pygame

_cache: dict = {}
_bytes = [0]


def _keep(key, surf):
    if len(_cache) > 700 or _bytes[0] > 60_000_000:
        _cache.clear()
        _bytes[0] = 0
    _cache[key] = surf
    img = surf[0] if isinstance(surf, tuple) else surf
    _bytes[0] += img.get_width() * img.get_height() * 4
    return surf


def _line(rng, p0, p1, amp, step):
    """Puntos de un trazo de pluma entre p0 y p1: se desvía un poco y suavemente (no en zigzag)."""
    (x0, y0), (x1, y1) = p0, p1
    length = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(length / step))
    nx, ny = (-(y1 - y0) / length, (x1 - x0) / length) if length else (0.0, 0.0)
    phase, freq = rng.uniform(0, math.tau), rng.uniform(0.8, 1.6)
    drift = rng.uniform(-amp, amp)
    pts = []
    for i in range(n + 1):
        t = i / n
        off = math.sin(phase + t * math.pi * freq) * amp * 0.7 + drift * t + rng.uniform(-amp, amp) * 0.25
        pts.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
    return pts


def _stroke(surf, color, pts, width):
    if len(pts) > 1:
        pygame.draw.lines(surf, color, False, pts, width)
        r = max(1, width // 2)
        for p in (pts[0], pts[-1]):                      # extremos redondos, como la punta de una pluma
            pygame.draw.circle(surf, color, (int(p[0]), int(p[1])), r)


def outline(w, h, color, width=2, seed=0, amp=None, double=True):
    """Contorno de un rectángulo dibujado a pluma (superficie transparente de w×h con un margen de `pad`).
    Las esquinas se pasan un poco de largo y, si `double`, un segundo trazo más tenue y desplazado da el aire de boceto."""
    amp = amp if amp is not None else max(1.0, min(3.0, min(w, h) / 40))
    key = ("o", w, h, tuple(color), width, seed, round(amp, 1), double)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    pad = int(amp * 2 + width + 4)
    s = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    rng = random.Random(f"{w}x{h}:{seed}")
    over = max(2.0, width * 1.5)
    x0, y0, x1, y1 = pad, pad, pad + w - 1, pad + h - 1
    sides = (((x0 - over, y0), (x1 + over * 0.6, y0)), ((x1, y0 - over * 0.6), (x1, y1 + over)),
             ((x1 + over * 0.5, y1), (x0 - over * 0.8, y1)), ((x0, y1 + over * 0.4), (x0, y0 - over)))
    for a, b in sides:
        _stroke(s, (*color[:3], 255), _line(rng, a, b, amp, 9), width)
    if double:
        rng2 = random.Random(f"{w}x{h}:{seed}:2")
        faint = (*color[:3], 115)
        shift = max(1, width // 2 + 1)
        for a, b in sides:
            _stroke(s, faint, _line(rng2, (a[0] + shift, a[1] - shift * 0.5), (b[0] + shift, b[1] - shift * 0.5), amp * 1.2, 11), max(1, width - 1))
    return _keep(key, (s, pad))


def scribble(w, color, width=2, seed=0):
    """Subrayado garabateado bajo un título: dos trazos sueltos que no coinciden del todo."""
    key = ("u", w, tuple(color), width, seed)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    h = 12 + width * 2
    s = pygame.Surface((w + 8, h), pygame.SRCALPHA)
    rng = random.Random(f"u{w}:{seed}")
    _stroke(s, (*color[:3], 235), _line(rng, (2, h * 0.45), (w + 2, h * 0.40), 1.6, 10), width)
    _stroke(s, (*color[:3], 150), _line(rng, (w * 0.08, h * 0.78), (w * 0.86, h * 0.70), 1.4, 12), max(1, width - 1))
    return _keep(key, s)


def hatch(w, h, color, gap=7, width=2, alpha=150):
    """Trama diagonal a pluma (para lo que antes era un relleno de color: botones principales, barras)."""
    key = ("h", w, h, tuple(color), gap, width, alpha)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(-h, w + h, gap):
        pygame.draw.line(s, (*color[:3], alpha), (x, h), (x + h, 0), width)
    return _keep(key, s)


def marker(w, h, color, alpha=140):
    """Rotulador: banda con los extremos en diagonal, como al pasar un subrayador."""
    key = ("m", w, h, tuple(color), alpha)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cut = max(3, h // 4)
    pygame.draw.polygon(s, (*color[:3], alpha), [(cut, 0), (w, 0), (w - cut, h), (0, h)])
    return _keep(key, s)


def paper(w, h, base, ink, kind="dots", scale=1.0, margin=None):
    """Hoja de papel: grano suave y, según `kind`, rejilla de puntos («dots»), renglones con margen («lines») o liso («plain»)."""
    key = ("p", w, h, tuple(base), tuple(ink), kind, round(scale, 2), tuple(margin) if margin else None)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    s = pygame.Surface((w, h))
    s.fill(base)
    light = sum(base) > 380
    # grano: motas pequeñas y pocas (en una superficie reducida que se amplía: barato y sin «ruido de televisor»)
    gw, gh = max(8, w // 3), max(8, h // 3)
    g = pygame.Surface((gw, gh), pygame.SRCALPHA)
    rng = random.Random(f"grano{w}x{h}")
    tone = (0, 0, 0) if light else (255, 255, 255)
    for _ in range(gw * gh // 9):
        g.set_at((rng.randrange(gw), rng.randrange(gh)), (*tone, rng.randrange(5, 15)))
    s.blit(pygame.transform.scale(g, (w, h)), (0, 0))
    step = max(14, int(24 * scale))
    if kind == "dots":
        r = max(1, round(1.3 * scale))
        dot = (*ink[:3], 70 if light else 60)
        d = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(step // 2, h, step):
            for x in range(step // 2, w, step):
                pygame.draw.circle(d, dot, (x, y), r)
        s.blit(d, (0, 0))
    elif kind == "lines":
        d = pygame.Surface((w, h), pygame.SRCALPHA)
        rule = (70, 110, 190, 46) if light else (*ink[:3], 30)
        for y in range(int(step * 3.2), h, int(step * 1.35)):
            pygame.draw.line(d, rule, (0, y), (w, y), max(1, int(scale)))
        mx = int(step * 3.4)
        pygame.draw.line(d, (*(margin or (200, 60, 60)), 90), (mx, 0), (mx, h), max(1, int(1.5 * scale)))
        s.blit(d, (0, 0))
    return _keep(key, s.convert() if pygame.display.get_surface() else s)


def checkbox(size, color, done=False, pen=None, seed=0):
    """Casilla dibujada: cuadrado abierto que se pasa en una esquina; marcada, con un trazo de pluma."""
    key = ("c", size, tuple(color), done, tuple(pen) if pen else None, seed)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    s = pygame.Surface((size + 6, size + 6), pygame.SRCALPHA)
    rng = random.Random(f"c{size}:{seed}")
    w = max(2, size // 9)
    p = [(4, 3), (size + 2, 4), (size + 1, size + 2), (3, size + 1), (3, 1)]
    for a, b in zip(p, p[1:]):
        _stroke(s, (*color[:3], 255), _line(rng, a, b, 0.9, 6), w)
    if done:
        c = (*(pen or color)[:3], 255)
        _stroke(s, c, [(size * 0.25, size * 0.55), (size * 0.45, size * 0.8), (size + 4, 0)], w + 1)
    return _keep(key, s)
