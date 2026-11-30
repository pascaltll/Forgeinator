---
name: codigo-limpio
description: Reglas de calidad y refactorización para Forgeinator. Úsalo al refactorizar o revisar un cambio.
---
1. Causa raíz, no parche: un `except: pass` que esconde un fallo no es arreglo.
2. Quitar antes de añadir.
3. Las pruebas miran lo que hace el código, no cómo.
4. Refactor de riesgo: primero pruebas que fijen el comportamiento actual.
5. Complejidad ciclomática de más de ~15 es señal de dividir en piezas con nombre.
6. Separar decidir de dibujar: la lógica, sin pygame y probada; `ui_*` solo pinta y recoge entradas.
7. Al tercer bloque copiado, una función.
8. Nombres claros y un tema por módulo; `ui.py` no crece más.
