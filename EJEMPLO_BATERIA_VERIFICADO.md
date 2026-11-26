> Revisión 05/11/2026: ejemplo histórico con precios anteriores. Con el conjunto Huawei de 6,9 kWh + BMS a 3.665,95 EUR sin IVA, el ahorro de 400,24 EUR/año implica 9,16 años y ya no supera el filtro de ocho años. Ejecutar scripts/comprobar_ejemplo_bateria.py para obtener resultados vigentes.

# Ejemplo completo: cuándo recomienda una batería el programa

Comprobación realizada el 29 de octubre de 2026 con las funciones de la aplicación.
Es una instalación ficticia de demostración; no representa una vivienda medida ni
una oferta comercial. No se han modificado los datos guardados del usuario.

## 1. Datos que puedes introducir

| Parámetro | Valor del ejemplo |
|---|---|
| Ubicación genérica | Madrid: latitud 40,4; longitud −3,7 |
| Tejado de demostración | 6 × 9,5 m = 57 m²; caben 20 paneles en el modelo geométrico |
| Consumo anual introducido manualmente | 15.000 kWh/año |
| Perfil | Más consumo al volver del trabajo |
| Módulo | Canadian Solar CS3Y-500MS, 500 Wp |
| Estrategia | Mayor potencia |
| Paneles instalados | 20 × 500 Wp = 10 kWp |
| Inversor | Huawei SUN2000-10K-MAP0, 10 kW |
| Inclinación | 30° |
| Azimut en la aplicación | 0°, orientación sur |
| Pérdidas de sistema | 14 % |

Es un consumo elevado, equivalente a 41,1 kWh/día de media anual. Se utiliza
para demostrar una recomendación positiva; no es el consumo habitual que deba
asumirse para cualquier vivienda. En un caso real se introduciría el consumo real.

En el paso de estimación solar puedes consultar 10 kWp. La potencia definitiva
de la simulación de batería procede de los 20 paneles del paso de dimensionado.

La curva de consumo es una estimación adaptada al hábito nocturno a partir de la
referencia residencial Barcelona–Datadis 2019–2022. Sus datos originales están
agrupados en franjas de seis horas; las diferencias horarias de los cuatro hábitos
son supuestos del programa, no lecturas reales de cuatro viviendas. Su suma se
ajusta exactamente a 15.000 kWh/año. Con CSV se utiliza la curva del usuario.

La consulta horaria oficial PVGIS seleccionó automáticamente el año meteorológico
2025 y devolvió 8.760 valores. El programa los trasladó al calendario local de
simulación 2026. La producción obtenida es **15.421,73 kWh/año**. Esta cifra es una
estimación solar, no una producción medida ni una media meteorológica de seis años.

## 2. Calcular primero la instalación sin batería

Para cada hora, con consumo C y producción solar G:

- Uso solar directo = mínimo(C, G).
- Compra a la red = máximo(C − G, 0).
- Excedente = máximo(G − C, 0).

Al sumar las 8.760 horas del ejemplo:

| Resultado sin batería | Energía anual |
|---|---:|
| Consumo de la vivienda | 15.000,00 kWh |
| Producción solar | 15.421,73 kWh |
| Solar aprovechada directamente | 5.717,13 kWh |
| Compra a la red | 9.282,87 kWh |
| Excedente vertido | 9.704,60 kWh |

Que la producción anual supere al consumo no elimina la compra de electricidad:
gran parte del consumo ocurre en horas distintas de la generación.

## 3. Simular cada batería compatible

El catálogo del programa evalúa LUNA2000-7-S1 y LUNA2000-14-S1 para el inversor
Huawei seleccionado. La menor tiene 6,9 kWh útiles y potencia máxima de carga y
descarga de 3,5 kW. La mayor tiene 13,8 kWh y 7 kW, sujetos al límite del inversor.

La batería empieza vacía. El modelo aplica una eficiencia de carga del 95 % y
otra de descarga del 95 %: 90,25 % en el ciclo completo. Son hipótesis constantes
de simulación. Primero se cubre el consumo directamente con los paneles; la batería
se carga con el excedente y se descarga cuando falta producción solar.

En cada hora se limita la carga por el excedente, la potencia y el espacio libre.
La descarga se limita por la demanda pendiente, la potencia y la energía almacenada.

Ejemplo elemental: si entran 3,5 kWh solares a una batería vacía, se almacenan
3,325 kWh. Al descargarlos pueden entregarse 3,15875 kWh a la vivienda. La
diferencia corresponde a las pérdidas del modelo, no a energía ahorrada.

Para la batería de 6,9 kWh, la simulación anual obtiene:

| Resultado | Sin batería | Con batería de 6,9 kWh |
|---|---:|---:|
| Solar directa | 5.717,13 kWh | 5.717,13 kWh |
| Energía entregada por batería | 0,00 kWh | 2.186,41 kWh |
| Compra a la red | 9.282,87 kWh | 7.096,45 kWh |
| Excedentes vertidos | 9.704,60 kWh | 7.281,98 kWh |

La batería recibe 2.422,62 kWh solares durante el año, pero entrega 2.186,41 kWh
por las pérdidas. No se debe suponer que entrega su capacidad completa todos los
días del año: eso depende del sol disponible y del consumo de cada hora.

## 4. Traducir la energía a euros

La prueba utiliza los precios de referencia guardados en `datos/tarifas.py`:
P1 = 0,273 €/kWh, P2 = 0,170 €/kWh, P3 = 0,143 €/kWh y excedentes = 0,035 €/kWh.
Son los valores configurados para esta prueba, no una garantía de precio vigente.

Se valora cada compra al precio de su periodo y se liquidan los excedentes mes a
mes con la compensación y Solar Wallet modeladas. El ahorro se obtiene comparando
los dos costes finales; así ya se descuenta la compensación de los excedentes que
dejas de verter al cargar la batería. No se añade otra vez como ahorro separado.

- Coste anual de energía con FV sin batería: **1.322,50 €**.
- Coste anual de energía con FV y batería de 6,9 kWh: **921,15 €**.
- Ahorro adicional de la batería: **401,35 €/año**.

Son costes de energía modelados después de compensación, sin términos fijos ni
impuestos. No representan el total de una factura real.

## 5. Comparar ahorro e inversión adicional

Retorno simple = precio adicional de la batería ÷ ahorro anual adicional.

| Equipo evaluado | Precio de referencia del equipo | Ahorro anual | Retorno simple |
|---|---:|---:|---:|
| LUNA2000-7-S1, 6,9 kWh | 3.100 € | 401,35 € | 7,72 años |
| LUNA2000-14-S1, 13,8 kWh | 5.800 € | 677,86 € | 8,56 años |

El programa recomienda **LUNA2000-7-S1**: cumple su criterio de retorno de ocho
años o menos y tiene mejor retorno que la alternativa mayor. La mayor ahorra más
energía y dinero, pero su precio adicional tarda más en recuperarse.

Ocho años es un criterio de decisión del programa, no una garantía, una vida útil
ni un límite universal. El retorno usa solo el precio del equipo, sin montaje
específico de batería ni IVA; añadirlos puede cambiar la recomendación. Tampoco
incluye degradación, financiación, sustituciones ni cambios futuros de tarifa.

El presupuesto orientativo de la aplicación para este ejemplo es 5.428,76 € sin
batería y 8.528,76 € con ella, ambos sin IVA. Los 3.100 € de diferencia son los que
se comparan con el ahorro adicional de la batería; no se divide toda la inversión
fotovoltaica entre el ahorro de almacenamiento.

## 6. Comprobaciones del programa

Han pasado 14 pruebas automáticas, incluidas:

- Conservación del consumo y la energía solar, pérdidas y límites de carga.
- Recorrido anual de 8.760 horas y estado de carga dentro de los límites.
- Selección de la batería de mejor retorno y rechazo del caso de consumo bajo.
- Apertura inicial desde cualquiera de los tres menús y cambios repetidos entre
  batería, rentabilidad y comparación, ejecutando sus funciones reales.
- Presupuesto con y sin batería, cálculo económico automático y presencia de las
  opciones de la barra inferior y de abrir carpeta.
- Referencia de los cuatro perfiles y conservación del CSV del usuario.

Las pruebas de interfaz comprueban construcción de controles y ejecución de sus
acciones con una página de prueba. No certifican el aspecto visual de la ventana
nativa de Windows ni una ejecución completa de todos los pasos del programa.

Para repetir el ejemplo desde la carpeta del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts/comprobar_ejemplo_bateria.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

La respuesta PVGIS se conserva en `datos/cache/pvgis_demo_madrid_10kwp.json` para
repetir esta comprobación sin conexión. Si cambian precios, perfiles o hipótesis,
los resultados pueden variar y la prueba lo señalará.

## Referencias

- [PVGIS: servicio oficial de la Comisión Europea](https://photovoltaic-geographic-information-system.ec.europa.eu/).
- [Barcelona–Datadis: conjunto de datos de consumo](https://opendata-ajuntament.barcelona.cat/data/es/dataset/consum-electricitat-bcn).
- [Ficha técnica oficial Huawei LUNA2000-S1](https://solar.huawei.com/admin/asset/v1/pro/view/8da96b44831242eea1ddc3f4bf94a518.pdf).
- [Tarifa Octopus Solar](https://octopusenergy.es/precios/tarifa-solar).
- [Condiciones oficiales de Octopus](https://octopusenergy.es/documents/T%26C_v2025_05.pdf).

