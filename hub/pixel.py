"""v3.32 · Aspecto de consola de 8/16 bits del tema Píxel: ventanas de diálogo de RPG con esquinas escalonadas,
botones con relieve de un bloque, flecha ▶ como cursor y fondo con tramado ordenado (Bayer). Bloque = `s` píxeles."""
import pygame

_cache: dict = {}
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def stepped(surf, rc, color, s):
    """Rectángulo con las cuatro esquinas recortadas un bloque (como dibujado en una rejilla de píxeles)."""
    rc = pygame.Rect(rc)
    if rc.w <= 2 * s or rc.h <= 2 * s:
        return pygame.draw.rect(surf, color, rc)
    pygame.draw.rect(surf, color, (rc.x + s, rc.y, rc.w - 2 * s, rc.h))
    pygame.draw.rect(surf, color, (rc.x, rc.y + s, rc.w, rc.h - 2 * s))
    return rc


def window(surf, rc, fill, light, dark, s):
    """Ventana de diálogo: contorno oscuro, marco claro de un bloque y relleno."""
    stepped(surf, rc, dark, s)
    stepped(surf, pygame.Rect(rc).inflate(-2 * s, -2 * s), light, s)
    stepped(surf, pygame.Rect(rc).inflate(-4 * s, -4 * s), fill, s)


def outline(surf, rc, color, s):
    """Solo el borde escalonado, de un bloque de grosor."""
    rc = pygame.Rect(rc)
    x0, y0, x1, y1 = rc.x, rc.y, rc.right, rc.bottom
    for r in ((x0 + s, y0, rc.w - 2 * s, s), (x0 + s, y1 - s, rc.w - 2 * s, s), (x0, y0 + s, s, rc.h - 2 * s), (x1 - s, y0 + s, s, rc.h - 2 * s)):
        pygame.draw.rect(surf, color, r)


def arrow(surf, x, cy, color, s):
    """Cursor ▶ hecho de bloques (columnas de 5, 3 y 1 bloques), con la punta en x."""
    for i, h in enumerate((5, 3, 1)):
        pygame.draw.rect(surf, color, (x - (3 - i) * s, cy - h * s // 2, s, h * s))


def dithered(w, h, top, bottom, s):
    """Fondo en degradado vertical hecho con tramado ordenado 4×4 en bloques de `s` (sin bandas suaves de alta definición)."""
    key = ("d", w, h, tuple(top), tuple(bottom), s)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    cols, rows = w // s + 1, h // s + 1
    small = pygame.Surface((cols, rows))
    levels = 4                                            # pocas tintas, como una paleta limitada
    shades = [mix(top, bottom, i / (levels - 1)) for i in range(levels)]
    for y in range(rows):
        t = y / max(1, rows - 1) * (levels - 1)
        base = int(t)
        frac = t - base
        for x in range(cols):
            k = base + (1 if frac * 16 > BAYER[y % 4][x % 4] + 0.5 and base < levels - 1 else 0)
            small.set_at((x, y), shades[k])
    big = pygame.transform.scale(small, (cols * s, rows * s)).subsurface((0, 0, w, h)).copy()
    if len(_cache) > 50:
        _cache.clear()
    _cache[key] = big.convert() if pygame.display.get_surface() else big
    return _cache[key]
