# Auditoría de simulación

Base actualizada de GitHub `main`, commit `b0f03e1`.
Se trabajó en `audit/paper-simulation`. No se modificó el historial de operaciones.
La copia del escritorio tenía cambios locales y una referencia remota antigua.
Se preservó sin mezclar esos cambios con la rama actual de GitHub.

## Hallazgos

- El cruce requiere cambiar de lado de ambas SMA en dos velas consecutivas.
  En el contexto de 26.280 velas hubo 87 cruces alcistas y 88 bajistas.
  Con ADX ≥ 30 quedaron 36 alcistas. Esto explica parte de la baja actividad.
- La reproducción de las 1.364 velas prospectivas guardadas produjo 7 cruces
  alcistas, 6 bajistas, 5 rechazos por ADX y 2 entradas con 2 stops. El estado
  resultante coincide con el JSON guardado. No se detectaron entradas omitidas
  en esta reproducción. No demuestra que todas las velas de cada ejecución
  estuvieran disponibles en su momento.
- Una respuesta vacía o truncada de Binance podía confundirse con ausencia de
  novedades. Ahora se exige la última vela cerrada y se rechazan duplicados
  dentro del lote y horas desalineadas.
- Se añadieron comprobaciones del punto de reanudación y un informe por ejecución
  con señales, rechazos, operaciones, costes y resultado. El workflow guarda
  el historial JSONL. Un intervalo superior a dos horas genera WARNING.
- La API de GitHub mostró 29 ejecuciones programadas en los siete días anteriores
  al último registro observado, frente a unas 168 horas esperadas. Las 29
  figuraban como exitosas. La programación de GitHub es de mejor esfuerzo.
  No se ha determinado la causa individual de cada hora ausente.

## Comparación histórica

Los escenarios usan el mismo contexto anterior al período prospectivo y las
reglas del motor. No se seleccionó un filtro nuevo. Los resultados incluyen
cierre al final de la prueba y una aproximación del recorrido intravela OHLC.

| ADX mínimo | Cruces elegibles | Cierres | Neto USD | DD máximo | Factor de beneficio |
|---|---:|---:|---:|---:|---:|
| Sin filtro | 87 | 87 | 4,6467 | 17,31% | 1,37 |
| 20 | 67 | 67 | 5,5388 | 10,64% | 1,59 |
| 25 | 52 | 52 | 5,3493 | 13,46% | 1,70 |
| 30 | 36 | 36 | 4,6303 | 11,96% | 1,91 |
| 35 | 24 | 24 | 5,5759 | 9,02% | 2,81 |

Los detalles, costes, tasas de acierto, duración y señales están en
`historical_comparison.json`. El resultado histórico no garantiza rendimiento
futuro. La estrategia principal conserva ADX 30.

## Estado prospectivo guardado

Dos pérdidas, saldo 19,526540816 USD, rentabilidad −2,3673% y drawdown registrado
2,3673%. La reproducción coincide con el estado. Véase `forward_replay.json`.
El orden intravela no puede conocerse con exactitud usando sólo OHLC.

## Verificación

Se ejecutaron 46 pruebas con Python 3.14, todas correctas. El resultado individual
figura en `tests.txt`. En una copia aislada se descargó una vela pública de
Binance y se procesó. Una segunda ejecución no repitió la vela ni las
operaciones. También se comprobó la recuperación de estado mediante pruebas.
No se usaron claves privadas ni se activó trading real.

Para repetir desde la raíz, ejecutar `python -m unittest discover -v`,
`python audit_history.py`, `python audit_forward.py` y
`python paper_trader.py --offline` en una copia de trabajo. El último comando
puede actualizar los archivos de estado de esa copia.

## Pendiente

- Verificar una ejecución de GitHub Actions de esta rama después de integrarla.
- Investigar la frecuencia efectiva de la programación y establecer una alerta
  externa si se requiere garantía de ejecución horaria. El aviso de intervalo
  sólo aparece cuando vuelve a ejecutarse el bot.
- La estimación de drawdown intravela depende del orden supuesto de máximos y
  mínimos. No hay datos de ticks para resolverlo.
