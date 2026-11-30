---
name: depuracion
description: Depuración sistemática en Forgeinator. Úsalo ante cualquier fallo antes de proponer un arreglo.
---
1. Reproducir: qué pasó, cuándo, qué versión y canal, desde dónde se abrió (QAM, atajo de Steam, escritorio).
2. Datos: `~/.local/state/forgeinator/<canal>/hub.log` ([foco], [mando], [jugar], [salida]).
3. Comprobar que miras la copia que se ejecuta (`pgrep -af forgeinator`), no `recomp-hub`.
4. Una hipótesis que se pueda desmentir; medir; arreglar la causa; prueba que falle antes y pase después.
5. Dos intentos fallidos iguales: parar y cambiar de enfoque.
Informe: causa (probada / probable / sin confirmar), qué cambió, cómo se comprobó y qué falta.
