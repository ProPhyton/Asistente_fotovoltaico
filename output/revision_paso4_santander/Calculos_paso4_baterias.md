# Paso 4. Evaluación del almacenamiento

Se analiza una instalación de cinco módulos Canadian Solar CS3Y-500MS de 500 W, con una potencia de 2,50 kWp y una producción anual estimada de 3.048,75 kWh. Se mantiene el inversor Fronius Symo GEN24 3.0 Plus propuesto por el motor en el paso anterior. La compatibilidad de su conexión trifásica con el suministro de la vivienda continúa pendiente de confirmación.

## 1. Perfil de consumo adoptado

Se selecciona el perfil «al volver del trabajo», identificado internamente como `nocturno`. Se mantienen los 2.650 kWh/año introducidos, tres ocupantes, radiadores eléctricos de uso ocasional y ausencia de aire acondicionado. El dato de climatización no se suma al consumo anual: el modelo ajusta su reparto estacional y horario conservando la energía anual.

La distribución se genera a partir de una referencia agregada Barcelona–Datadis de 2019–2022 y modificadores horarios del programa. La fuente original tiene franjas de seis horas; su desagregación y el hábito elegido son estimaciones, no mediciones de esta vivienda. El reparto calibrado corresponde a 1.524,56 kWh de consumo base y 1.125,44 kWh de radiadores.

\[
\sum_{h=1}^{8760}C_h=2.650\ \text{kWh/año}
\]

Se ha consultado PVGIS v6 para la ubicación del ejemplo, 33,47° de inclinación, orientación sur, 14 % de pérdidas y 2,50 kWp. Se utiliza la serie solicitada para 2025, trasladada al calendario local de referencia 2026 y normalizada al total anual del paso 3, igual que en la aplicación. La respuesta contiene nueve intervalos sin dato, tratados como cero conforme al código. No se obtiene recorte adicional por el límite de 3 kW del inversor.

## 2. Balance sin batería

Por cada intervalo horario se calculan:

\[
D_h=\min(C_h,G_h),\quad X_h=\max(G_h-C_h,0),\quad R_h=\max(C_h-G_h,0)
\]

| Magnitud | Resultado anual |
|---|---:|
| Consumo | 2.650,00 kWh |
| Producción FV | 3.048,75 kWh |
| Autoconsumo directo | 848,88 kWh |
| Excedentes | 2.199,87 kWh |
| Compras a la red | 1.801,12 kWh |
| Autosuficiencia | 32,03 % |

Se verifican las igualdades:

\[
848,88+1.801,12=2.650,00\ \text{kWh}
\]

\[
848,88+2.199,87=3.048,75\ \text{kWh}
\]

La diferencia entre producción y consumo anuales, 398,75 kWh, no equivale al excedente horario acumulado.

## 3. Equipos e hipótesis

Se comparan las dos baterías configuradas para la familia del inversor:

| Equipo | Capacidad útil modelada | Tecnología |
|---|---:|---|
| BYD Battery-Box Premium HVS 5.1 | 5,12 kWh | LiFePO4 |
| BYD Battery-Box Premium HVS 7.7 | 7,68 kWh | LiFePO4 |

El modelo supone una eficiencia de carga del 95 % y de descarga del 95 %, energía almacenada inicial nula y pasos de una hora. No se carga desde la red. Se utiliza un límite agregado de carga y descarga de 3,15 kW según la simplificación incorporada al programa para el inversor; no se reproduce una curva de potencia dependiente de la tensión o del BMS. En este ejemplo las potencias horarias máximas de carga calculadas son 1,72 y 1,82 kW, y la descarga máxima es 1,11 kW para ambas alternativas.

Las eficiencias son hipótesis de simulación, no rendimientos certificados atribuidos a los equipos. No se modelan envejecimiento, consumo auxiliar ni reducción dinámica por temperatura.

\[
\eta_{\text{ciclo}}=0,95\times0,95=0,9025=90,25\ \%
\]

Si S_h es la energía almacenada al comienzo de la hora y B la capacidad útil:

\[
E_{\text{entrada},h}=\min\left(X_h,P_c\Delta t,\frac{B-S_h}{\eta_c}\right)
\]

\[
S'_h=S_h+\eta_c E_{\text{entrada},h}
\]

\[
E_{\text{salida},h}=\min\left(\max(C_h-G_h,0),P_d\Delta t,\eta_d S'_h\right)
\]

\[
S_{h+1}=S'_h-\frac{E_{\text{salida},h}}{\eta_d}
\]

Para llenar desde vacío los 5,12 kWh útiles se necesitan 5,12/0,95 = 5,39 kWh de excedente. Una descarga completa entrega 5,12 × 0,95 = 4,86 kWh al consumo. Son operaciones ideales del modelo, condicionadas por los excedentes y déficits horarios disponibles.

## 4. Resultados energéticos

| Magnitud anual | Sin batería | HVS 5.1 | HVS 7.7 |
|---|---:|---:|---:|
| Autoconsumo directo, kWh | 848,88 | 848,88 | 848,88 |
| FV enviada a batería, kWh | 0,00 | 872,29 | 914,89 |
| Energía entregada por batería, kWh | 0,00 | 787,24 | 825,69 |
| Compras a la red, kWh | 1.801,12 | 1.013,88 | 975,43 |
| Excedentes a la red, kWh | 2.199,87 | 1.327,58 | 1.284,98 |
| Pérdidas de almacenamiento, kWh | 0,00 | 85,05 | 89,20 |
| Autosuficiencia | 32,03 % | 61,74 % | 63,19 % |

Para la batería de 5,12 kWh:

\[
848,88+787,24+1.013,88=2.650,00\ \text{kWh}
\]

\[
848,88+872,29+1.327,58=3.048,75\ \text{kWh}
\]

\[
872,29-787,24=85,05\ \text{kWh de pérdidas}
\]

La igualdad de pérdidas utiliza que la energía almacenada inicial y final de esta simulación son cero. En general debe incluirse la variación de energía almacenada.

\[
\text{Autosuficiencia}_{5,12}=\frac{848,88+787,24}{2.650}\times100=61,74\ \%
\]

La batería menor consigue el 787,24/825,69 × 100 = 95,34 % de la reducción de compras obtenida con la mayor. La ampliación aporta 38,45 kWh/año adicionales. El criterio energético del programa prefiere la menor cuando alcanza al menos el 90 % de la mejora máxima entre ambas alternativas.

## 5. Utilización de la capacidad

| Indicador | HVS 5.1 | HVS 7.7 |
|---|---:|---:|
| Carga máxima alcanzada sobre capacidad útil | 100 % | 100 % |
| Media anual de los máximos diarios | 77,68 % | 73,67 % |
| Días que alcanzan la capacidad útil completa | 223 | 198 |

El porcentaje se refiere a la capacidad útil modelada, no al SOC físico mostrado por el BMS. La media se calcula sobre el máximo de cada día; no es el promedio de todas las horas ni el porcentaje de capacidad descargada diariamente.

## 6. Evaluación económica preliminar

Se reproduce la tarifa de referencia guardada en el código: compra en P1/P2/P3 de 0,273/0,170/0,143 €/kWh, compensación de 0,035 €/kWh y las reglas de Solar Wallet del modelo. No se ha podido confirmar la vigencia comercial de esa tarifa; los resultados no constituyen una oferta actual. Se calcula el ahorro adicional frente a FV sin batería, descontando el valor de los excedentes que dejan de compensarse.

| Magnitud | HVS 5.1 | HVS 7.7 |
|---|---:|---:|
| Coste de referencia del equipo, sin IVA | 4.109,27 € | 5.787,38 € |
| Ahorro adicional modelado | 116,55 €/año | 121,21 €/año |
| Retorno simple del equipo | 35,26 años | 47,75 años |

\[
T_{5,12}=\frac{4.109,27}{116,55}\simeq35,26\ \text{años}
\]

Estos cocientes suponen ahorro constante y omiten instalación, impuestos, degradación, sustituciones y actualización monetaria. No predicen que el equipo vaya a funcionar durante esos plazos. La referencia de ocho años es una decisión del programa, no un límite técnico ni una garantía del fabricante. Ninguna alternativa supera ese filtro y la recomendación económica final es continuar sin batería bajo estas hipótesis.

El barrido adicional del programa no encuentra una alternativa con retorno de ocho años o menos en los niveles ensayados entre 2.650 y 13.250 kWh/año, manteniendo la misma FV y escalando el mismo perfil horario. Se trata de un barrido discreto, no una demostración para todos los consumos intermedios ni un umbral universal. Aumentar el consumo no garantiza mejorar la rentabilidad del almacenamiento.

## 7. Texto de conclusión para el informe

La incorporación de almacenamiento incrementa la autosuficiencia estimada del 32,03 % al 61,74 % mediante una batería de 5,12 kWh. Esta alternativa aprovecha la mayor parte de la mejora energética obtenida con el equipo de 7,68 kWh, cuya aportación adicional es de 38,45 kWh/año. Sin embargo, la inversión no satisface el criterio económico adoptado por la aplicación, al obtenerse un retorno simple preliminar de aproximadamente 35 años para el equipo menor. Por ello, con los precios, el perfil y las hipótesis considerados, se mantiene la instalación sin batería como configuración de referencia.

## Trazabilidad

- Consulta horaria: [API PVGIS v6](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/redoc). Parámetros exactos en `resultados.json` y `tmp/revision_caso/pvgis_santander_consulta.json`.
- Equipos: [BYD Battery-Box Premium](https://site.bydbatterybox.com/).
- Referencia de precio HVS 5.1: [AutoconsumoSolar](https://www.autoconsumosolar.es/es/shop/byd-byd-b-box-premium-hvs-5-1-512-kwh-hvs5-1-21094). Debe confirmarse el alcance BCU/base antes de presupuestar una instalación.
- Referencia de precio HVS 7.7: [AutoconsumoSolar](https://www.autoconsumosolar.es/es/shop/byd-byd-byd-battery-box-premium-hvs-7-7-768-kwh-hvs7-7-hvs7-7-21038).
- Reproducción: `tmp/revision_caso/calcular_paso4.py`. Se importan las funciones del programa sin modificar sus módulos ni el proyecto guardado.
- Resultados completos: `resultados.json`, `simulacion_completa.json` y `balance_horario.csv` en este directorio. Se verifican balances de consumo, producción y almacenamiento con residuos numéricos inferiores a 10⁻⁸ kWh.
