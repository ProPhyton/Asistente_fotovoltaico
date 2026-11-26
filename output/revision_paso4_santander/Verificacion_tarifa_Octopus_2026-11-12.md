# Verificación de la tarifa Octopus Solar

Fecha de consulta: 12 de noviembre de 2026.

Fuente primaria: https://octopusenergy.es/precios/tarifa-solar

Método: consulta de la página oficial en navegador. La consulta web de texto devolvía 403; la página se pudo leer mediante el navegador. El selector «Con impuestos» estaba desactivado (valor 0). No se efectuó ninguna contratación.

| Concepto | Importe mostrado |
| --- | ---: |
| Energía punta P1 | 0,254 €/kWh |
| Energía llano P2 | 0,187 €/kWh |
| Energía valle P3 | 0,156 €/kWh |
| Excedentes con instalación existente o de otra empresa | 0,035 €/kWh |
| Excedentes si se contrata la instalación con Octopus | 0,07 €/kWh |
| Potencia punta | 3,60 €/kW/mes, calculado para 30 días |
| Potencia valle | 3,60 €/kW/mes, calculado para 30 días |

La página anuncia precios fijos durante doce meses. La información legal desplegada indica que los importes no incluyen IVA y que se añade el coste regulado de financiación del bono social (0,024688 €/día). Se conserva la base fiscal publicada; no se divide de nuevo entre 1,21.

## Aplicación al ejemplo

Se adopta 0,035 €/kWh de excedentes, pues no se presupone una instalación contratada con Octopus. Se actualizan únicamente los precios de compra de energía y su trazabilidad. Las condiciones y límites del monedero ya presentes en el programa no han sido auditadas íntegramente en esta consulta.

El ejemplo sigue comparando términos variables de energía, con costes fijos mensuales iguales a cero y sin factura fiscal completa. No se ha inventado una potencia contratada: esos datos deben proceder del contrato del usuario para valorar la factura completa. Se mantiene el presupuesto de referencia de 2.980,70 € sin IVA; el precio del panel y las partidas auxiliares siguen siendo estimaciones, no ofertas comprobadas.

El recálculo reproducible se obtiene mediante `tmp/revision_caso/calcular_balance_detallado.py`, que utiliza las mismas funciones económicas y la tarifa del programa. Las series horarias energéticas no cambian.

| Resultado del modelo | Valor |
| --- | ---: |
| Coste variable sin FV | 508,1355110350 €/año |
| Compras con FV antes de excedentes | 336,6181088411 €/año |
| Compensación de excedentes | 76,9954987784 €/año |
| Coste variable final sin batería | 259,6226100627 €/año |
| Ahorro anual sin batería | 248,5129009723 €/año |
| Retorno simple FV sin batería | 11,9941459310 años |
| Coste con batería HVS 5.1 y monedero | 139,7030437473 €/año |
| Ahorro adicional HVS 5.1 | 119,9195663154 €/año |
| Retorno adicional HVS 5.1, equipo sin IVA ni instalación | 34,2668850986 años |

El retorno supone mantener constante el ahorro calculado con esta tarifa. No implica que Octopus garantice esos precios durante todo el plazo de amortización.
