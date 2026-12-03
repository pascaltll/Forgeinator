"""v3.30 · Aspecto de terminal del tema Fósforo: pantalla de tubo (brillo del fósforo, viñeta, líneas de barrido),
cajas de línea recta, foco con corchetes en las esquinas. Todo se prepara una vez por tamaño y color (caché)."""
import random

import pygame

_cache: dict = {}


def _keep(key, surf):
    if len(_cache) > 400:
        _cache.clear()
    _cache[key] = surf
    return surf


def screen(w, h, bg, fg, scale=1.0):
    """Fondo de tubo: el fósforo brilla un poco en el centro, los bordes se oscurecen y hay líneas de barrido finas."""
    key = ("s", w, h, tuple(bg), tuple(fg), round(scale, 2))
    hit = _cache.get(key)
    if hit is not None:
        return hit
    sw, sh = 160, max(8, int(160 * h / w))
    sm = pygame.Surface((sw, sh))
    cx, cy = sw / 2, sh / 2
    for y in range(sh):
        for x in range(sw):
            dx, dy = (x - cx) / cx, (y - cy) / cy
            d = dx * dx * 0.9 + dy * dy                     # elipse algo más ancha que alta, como un tubo
            glow = max(0.0, 1 - d) ** 2 * 0.07              # brillo del fósforo en el centro
            vig = min(1.0, max(0.0, d - 0.55) * 0.9)        # esquinas que se apagan
            sm.set_at((x, y), tuple(max(0, min(255, int(bg[i] + (fg[i] - bg[i]) * glow - bg[i] * vig * 0.8))) for i in range(3)))
    big = pygame.transform.smoothscale(sm, (w, h))
    lines = pygame.Surface((w, h), pygame.SRCALPHA)
    step = max(2, round(3 * scale))
    for y in range(0, h, step):
        pygame.draw.line(lines, (0, 0, 0, 55), (0, y), (w, y))
    rng = random.Random(f"crt{w}x{h}")
    for _ in range(w * h // 900):                             # algo de grano, muy poco
        lines.set_at((rng.randrange(w), rng.randrange(h)), (*fg[:3], rng.randrange(6, 16)))
    big.blit(lines, (0, 0))
    return _keep(key, big.convert() if pygame.display.get_surface() else big)


def brackets(w, h, color, arm, width):
    """Corchetes en las cuatro esquinas (marca de selección de terminal): superficie con margen `pad`."""
    key = ("b", w, h, tuple(color), arm, width)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    pad = width + 2
    s = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    x0, y0, x1, y1 = pad, pad, pad + w - 1, pad + h - 1
    c = (*color[:3], 255)
    for (ax, ay), (dx, dy) in (((x0, y0), (1, 1)), ((x1, y0), (-1, 1)), ((x0, y1), (1, -1)), ((x1, y1), (-1, -1))):
        pygame.draw.line(s, c, (ax, ay), (ax + dx * arm, ay), width)
        pygame.draw.line(s, c, (ax, ay), (ax, ay + dy * arm), width)
    return _keep(key, (s, pad))
