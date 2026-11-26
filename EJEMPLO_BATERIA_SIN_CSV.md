# Variante ficticia con batería, sin CSV

Comprobación: 14 de noviembre de 2026.

## Cambios respecto a las capturas

- Mantener ubicación Madrid (40,4; −3,7), tejado medido 108,07 m²,
  consumo manual 11.947 kWh/año, cuatro personas y aire habitual.
- Cambiar radiadores eléctricos a **No** y guardar Datos del hogar.
- Perfil: **Más consumo al volver del trabajo**.
- Solar: consulta inicial 10 kWp, inclinación 30°, azimut 0°, pérdidas 14 %.
- Panel Canadian Solar CS3Y-500MS y estrategia **Cubrir consumo**.
- Configuración esperada con la producción de las capturas: 15 paneles,
  7,5 kWp, inversor Huawei SUN2000-8K-MAP0.
- Precio actualizado del conjunto Huawei LUNA2000-7-S1, batería 6,9 kWh
  y módulo de control: **2.981,40 € sin IVA** (3.607,49 € con IVA).

Este caso mantiene intencionadamente un consumo anual elevado sin calefacción
eléctrica. Es una vivienda ficticia distinta del supuesto anterior: no debe
presentarse como consumo medido ni como estimación automática para cuatro personas.
No se añaden consumos de climatización a los 11.947 kWh introducidos.

## Resultado reproducible

Con la forma horaria PVGIS guardada y normalizada a la producción de referencia
visible de 16.135 kWh por 10 kWp:

- Ahorro adicional batería: **385,59 €/año**.
- Retorno simple del equipo: **7,73 años**.
- El programa recomienda la **LUNA2000-7-S1 de 6,9 kWh**.

La simulación mantiene la tarifa, eficiencias y criterio de ocho años del programa.
El retorno no incluye montaje, transporte, IVA, degradación ni sustituciones.
Una consulta horaria nueva puede cambiar las cifras y la recomendación.
Con los radiadores habituales del supuesto anterior el nuevo precio, por sí
solo, no alcanza el umbral: esta prueba obtiene 10,45 años.

## Fuentes consultadas

- Oferta del propio vendedor: https://www.senetic.es/product/LUNA2000-7-S1
  La sección «Producto en el conjunto» identifica un módulo LUNA2000-7-E1 y un
  control LUNA2000-10KW-C1. Sus precios netos son 2.198,84 + 782,56 = 2.981,40 €.
- Ficha Huawei: https://solar.huawei.com/admin/asset/v1/pro/view/8da96b44831242eea1ddc3f4bf94a518.pdf
  Capacidad útil 6,9 kWh, potencia 3,5 kW y compatibilidad MAP0.

## Repetir la prueba

```powershell
.\.venv\Scripts\python.exe scripts/comprobar_variante_bateria_sin_csv.py
```

La prueba no modifica la ranura del usuario. Reiniciar la aplicación para cargar
el precio actualizado; guardar Datos del hogar y volver al análisis de batería.
Si cambian la producción o los equipos confirmados, recalcular los pasos afectados.
