---
name: programacion
description: Flujo para cambiar código en Forgeinator (prueba, versión, CHANGELOG, commit en dev, zip dev). Úsalo en cualquier cambio.
---
1. Entender antes de tocar: `AGENTS.md`, `HANDOFF.md`, `docs/MAPA.md` y el código implicado.
2. Prueba primero (`tests/test_vXYZ.py`); en código de riesgo, pruebas que fijen lo que hace hoy.
3. Cambio pequeño, una cosa por versión. Medir antes y después si se busca rendimiento.
4. `VERSION`, `hub/__init__.py` y `CHANGELOG.md` (causa y efecto; lo no probado en el equipo, «sin confirmar»).
5. Commit en `dev`. Probar con `python3 tools/make_release.py --out dist --dev`.
6. Pasar a `main` y etiquetar solo con permiso.
7. Cerrar actualizando `HANDOFF.md`.
