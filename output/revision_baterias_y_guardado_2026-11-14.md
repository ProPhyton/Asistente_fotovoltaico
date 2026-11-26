# Revisión del caso de Madrid y del guardado — 14/11/2026

## Datos de las capturas

El caso mostrado tiene un consumo de 11.947 kWh/año, cuatro ocupantes,
aire acondicionado habitual, radiadores eléctricos habituales y perfil
«Más consumo al volver del trabajo». La cubierta medida es de 108,07 m²,
con dimensiones medias de 8,07 × 13,48 m.

La consulta inicial es de 10 kWp, pero la configuración final mostrada es
«Cubrir consumo»: 15 módulos de 500 Wp = 7,5 kWp y Huawei SUN2000-8K-MAP0.
Los 36 paneles mostrados son la capacidad máxima geométrica aproximada,
no el número finalmente instalado. El encaje usa dimensiones medias de
una cubierta rectangular equivalente; no verifica el encaje de cada panel
en un polígono irregular ni pasillos o retranqueos.

## Comprobación de las cifras visibles

- Climatización estimada: 1.080 + 7.680 = 8.760 kWh/año.
- Consumo del ejemplo: 3.187 + 8.760 = 11.947 kWh/año.
- Producción escalada: 16.135 × 7,5 / 10 = 12.101,25 kWh/año.
  La pantalla muestra 12.102; la referencia de 16.135 está redondeada,
  por lo que esa diferencia inferior a 1 kWh no demuestra un error.
- Ahorro adicional: 1.228,70 − 925,29 = 303,41 €/año.
- Retorno: 3.665,95 / 303,41 = 12,0825 años, mostrado como 12,08.
- Aporte de batería: 1.956 / 11.947 × 100 = 16,37 puntos porcentuales.
  Sumado al 31,9 % directo es aproximadamente 48,3 %.
- La conclusión de que supera el criterio de ocho años es coherente.

No se ha reproducido exactamente el coste anual de las capturas: para ello
se necesita la misma serie horaria y todos los valores sin redondear.
Se han verificado las operaciones visibles y la conservación de energía
del motor con las pruebas existentes.

## Correcciones realizadas

1. El guardado general descartaba todo salvo ubicación y tejado. Ahora
   conserva también consumo, hogar, parámetros solares, dimensionado,
   selección de batería, resultados y progreso, excluyendo controles y callbacks.
2. La carga conserva los apartados guardados y abre desde ubicación.
3. La firma de las entradas del análisis es estable al serializar fechas
   y coordenadas: guardar y cargar no invalida por sí solo la batería.
4. Los cambios de coordenadas anulan producción y cálculos posteriores.
   Los cambios de geometría o consumo anulan el dimensionado y sus derivados.
   Se conservan las entradas del hogar y el módulo/estrategia elegidos.
5. Recalcular PVGIS invalida los resultados posteriores y elimina la curva
   solar anterior. Guardar parámetros solares cambiados también los invalida.
6. Se impide el guardado general mientras haya ediciones locales pendientes.
7. El 14 % de la tarjeta solar es la pérdida de sistema introducida;
   se ha corregido el título «Pérdidas totales PVGIS».

## Verificación y uso

44 pruebas satisfactorias mediante:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Seis regresiones nuevas cubren guardado/carga en disco, sobrescritura con
cambios, exclusión de objetos de interfaz, firma estable, invalidación,
reconstrucción del formulario y conservación del perfil anual del caso.
Se actualizó una prueba de estilo cuyo selector usaba un título antiguo.

Las pruebas usan ranuras temporales dentro del proyecto: no se ha escrito
en la ranura real del usuario. No se ha realizado una ejecución visual
completa en la ventana nativa de Windows.

Para conservar cambios entre sesiones: guardar cada apartado editado y,
después, pulsar Guardar en el guardado general del proyecto. Los apartados
que la versión anterior no escribió en su ranura no pueden recuperarse
a partir de ese archivo antiguo.
