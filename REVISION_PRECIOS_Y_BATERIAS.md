# Revisión de precios y simulación — 2 de noviembre de 2026

## Qué representa el presupuesto

Los importes del programa se expresan sin IVA. No se consultan precios en tiempo real. La potencia instalada se expresa en kWp; kWh expresa energía y capacidad de almacenamiento.

- Huawei SUN2000-8K-MAP0: referencia comercial consultada de 1.655 EUR con IVA del 21 %, equivalente a 1.367,77 EUR sin IVA. Se actualiza el importe del programa.
  https://eltejadosolar.com/producto/inversor-trifasico-huawei-map0-8-kw-sun2000/
- Huawei SUN2000-10K-MAP0: la página consultada publica 1.788 EUR con IVA del 21 %, equivalente a 1.477,69 EUR sin IVA; coincide con el código.
  https://energytec.es/inversores-solares/1223-inversor-huawei-sun2000-10k-map0.html
- Otros inversores: el código usa una hipótesis de precio por potencia; no una oferta comprobada de cada modelo.
- Paneles: los 95–120 EUR por unidad son una hipótesis del proyecto. La antigua fuente Solarhogar ya no publica los importes atribuidos. Se sustituye el enlace general, sin presentar su precio orientativo como oferta del modelo Canadian exacto.
- Baterías: 3.100 / 5.800 EUR para las opciones Huawei son supuestos del proyecto, no ofertas exactas verificadas en esta revisión. Debe confirmarse si una oferta incluye control y módulos, IVA, accesorios y montaje.
- Estructura, electricidad, montaje y legalización: 10 %, 10 %, 15 % y 5 % sobre paneles + inversor. Son reglas del programa, no presupuestos de instaladores. Pueden infravalorar instalaciones pequeñas con costes mínimos de montaje.

Referencia comercial general, no del equipo exacto: AutoSolar publica para conexión a red 4 kW aproximadamente 3.300–4.500 EUR y 5 kW aproximadamente 4.100–5.000 EUR. No extrapolar las tablas de instalaciones aisladas con batería a una vivienda conectada a red ni comparar sin revisar IVA y alcance.
https://autosolar.es/mi-experiencia-placas-solares/cuanto-cuesta-una-instalacion-fotovoltaica

Conclusión: no se ha impuesto artificialmente un total de 8.000–9.000 EUR para 4–5 kWp. Ese importe requiere conocer si incluye batería, IVA, tipo de cubierta, equipos y montaje. Los importes no verificados se mantienen identificados como estimaciones; falta un presupuesto real para validarlos por completo.

## Cómo se estudia la batería

Se usa la producción horaria PVGIS local después del límite del inversor y el perfil horario del hogar. Primero se atiende el consumo directo; el excedente restante carga la batería hasta sus límites de capacidad y potencia. Se incluyen todas las horas, también las de generación nula. La energía almacenada se utiliza en horas posteriores, descontando pérdidas.

No se añade un servicio de amanecer/atardecer: esas horas no determinan cuánta energía se produce. PVGIS ya proporciona producción horaria basada en radiación y condiciones meteorológicas, y el código convierte UTC a hora local. El umbral de 0,01 kWh/h solo identifica producción nula o casi nula, no noche astronómica.
https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-tools/hourly-radiation_en

Las tarjetas muestran capacidad, entrada anual, entrega anual, consumo cubierto por solar, solar útil recibida por el hogar después de pérdidas, compras restantes, ahorro y retorno simple del equipo. Una capacidad mayor se compara con la menor para mostrar su coste y beneficio marginal.

El filtro económico de 8 años es orientativo. El usuario puede elegir cualquier opción compatible o seguir sin batería; la elección explícita se respeta aunque no pase ese filtro. Solo la opción elegida se añade al presupuesto.
