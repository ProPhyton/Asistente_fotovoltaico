"""Vista anual: evolución mensual y horario de uso de la misma curva simulada.

El dibujo no genera consumos ni modifica los cálculos de batería. Recibe los
doce totales y sus franjas, ya sumados a partir del perfil horario seleccionado.
"""
import math

import flet as ft
import flet.canvas as cv

from ui.estilos import CapsulaVidrio


MESES = ('Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
         'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic')
MESES_COMPLETOS = ('Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
                  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre')


def resumir_consumo_anual(meses, franjas):
    """Valida datos y conserva los totales, también cuando proceden de un CSV.

    En un CSV parcial, el total mensual definitivo puede sustituir al estimado:
    se conserva la proporción horaria del mes, sin cambiar su energía total.
    """
    if len(meses) != 12 or len(franjas) != 12:
        raise ValueError('La vista anual necesita exactamente doce meses.')
    meses = [float(v) for v in meses]
    if any(not math.isfinite(v) or v < 0 for v in meses):
        raise ValueError('Los consumos mensuales deben ser finitos y no negativos.')
    ajustadas = []
    for total, fila in zip(meses, franjas):
        fila = [float(v) for v in fila]
        if len(fila) != 3 or any(not math.isfinite(v) or v < 0 for v in fila):
            raise ValueError('Cada mes necesita tres franjas válidas.')
        suma = math.fsum(fila)
        if total > 0 and suma <= 0:
            raise ValueError('Falta el reparto horario de un mes con consumo.')
        ajustadas.append([v * total / suma if suma else 0.0 for v in fila])
    total = math.fsum(meses)
    return {
        'meses': meses, 'total': total, 'media': total / 12,
        'mes_maximo': meses.index(max(meses)),
        'franjas': [math.fsum(f[i] for f in ajustadas) for i in range(3)],
    }


def crear_vista_consumo_anual(meses, franjas, color, ancho_inicial=800):
    """Línea con puntos, media discontinua y lectura directa de los doce kWh.

    Canvas es parte de Flet: no añade librerías ni imágenes de vista previa.
    Se redibuja al cambiar el ancho; no hay cuadros emergentes al pasar el ratón.
    """
    resumen = resumir_consumo_anual(meses, franjas)

    def numero(valor, decimales=0):
        return f'{valor:,.{decimales}f}'.replace(',', '_').replace('.', ',').replace('_', '.')

    def indicador(titulo, valor):
        return CapsulaVidrio(
            expand=True, height=47, padding=ft.Padding.symmetric(horizontal=12, vertical=5),
            border_radius=16, tinte=color,
            content=ft.Column([
                ft.Text(titulo, size=10, color='#475569'),
                ft.Text(valor, size=14, weight=ft.FontWeight.BOLD, color=color),
            ], spacing=1),
        )

    # Altura acotada: un Canvas con expand vertical dentro de una columna de
    # altura natural puede provocar un área vacía o un error de disposición.
    curva = cv.Canvas(height=158, key='curva_consumo_12_meses')

    def dibujar(ancho):
        # El eje siempre parte de cero: pequeños cambios no parecen diferencias
        # enormes. La media es anual / 12, no una segunda serie inventada.
        ancho = max(320, float(ancho))
        izquierda, derecha, arriba, base = 45, ancho - 21, 24, 128
        techo = max(resumen['meses'], default=0) * 1.25 or 1
        puntos = [(izquierda + (derecha - izquierda) * i / 11,
                   base - (base - arriba) * v / techo)
                  for i, v in enumerate(resumen['meses'])]
        shapes = []
        for i in range(4):
            valor = techo * i / 3
            y = base - (base - arriba) * i / 3
            shapes.extend([
                cv.Line(izquierda, y, derecha, y, ft.Paint(color='#E2E8F0', stroke_width=1)),
                cv.Text(izquierda - 7, y, numero(valor),
                        alignment=ft.Alignment.CENTER_RIGHT,
                        style=ft.TextStyle(size=9, color='#64748B')),
            ])
        # Relleno translúcido bajo la línea, sin ocultar la cuadrícula.
        shapes.append(cv.Path([
            cv.Path.MoveTo(izquierda, base),
            *[cv.Path.LineTo(x, y) for x, y in puntos],
            cv.Path.LineTo(derecha, base), cv.Path.Close(),
        ], ft.Paint(color=ft.Colors.with_opacity(.10, color))))
        y_media = base - (base - arriba) * resumen['media'] / techo
        shapes.append(cv.Line(izquierda, y_media, derecha, y_media,
                              ft.Paint(color='#64748B', stroke_width=1.2,
                                       stroke_dash_pattern=[5, 4])))
        shapes.append(cv.Path([
            cv.Path.MoveTo(*puntos[0]),
            *[cv.Path.LineTo(x, y) for x, y in puntos[1:]],
        ], ft.Paint(color=color, stroke_width=2.7, style=ft.PaintingStyle.STROKE)))
        for i, ((x, y), valor) in enumerate(zip(puntos, resumen['meses'])):
            # Cifras con una decimal; las doce usan el mismo tamaño y unidad.
            shapes.extend([
                cv.Circle(x, y, 3.8, ft.Paint(color=color)),
                cv.Circle(x, y, 1.5, ft.Paint(color='#FFFFFF')),
                cv.Text(x, y - 13, numero(valor, 1), alignment=ft.Alignment.CENTER,
                        style=ft.TextStyle(size=9 if ancho < 700 else 10,
                                           color=color, weight=ft.FontWeight.BOLD)),
                cv.Text(x, base + 16, MESES[i], alignment=ft.Alignment.CENTER,
                        style=ft.TextStyle(size=10, color='#475569')),
            ])
        shapes.append(cv.Text(izquierda, 3, 'kWh/mes',
                              style=ft.TextStyle(size=9, color='#475569')))
        curva.shapes = shapes

    def redimensionar(e):
        dibujar(e.width)
        curva.update()

    curva.on_resize = redimensionar
    dibujar(ancho_inicial)
    colores = ('#64748B', '#D97706', '#7C3AED')
    tramos = ('00–07 h', '08–17 h', '18–23 h')
    # Estos porcentajes se calculan para cada hábito a partir de sus horas;
    # permiten ver diferencias aunque sus totales mensuales sean parecidos.
    reparto = ft.Row([
        ft.Row([
            ft.Container(width=8, height=8, border_radius=4, bgcolor=tono),
            ft.Text(f'{tramo}: {numero(100 * valor / resumen["total"] if resumen["total"] else 0)} %',
                    size=10, color='#334155'),
        ], spacing=4, tight=True)
        for tramo, tono, valor in zip(tramos, colores, resumen['franjas'])
    ], spacing=12, wrap=True)
    return ft.Column([
        ft.Row([
            indicador('Consumo anual', f'{numero(resumen["total"])} kWh/año'),
            indicador('Media mensual · línea discontinua', f'{numero(resumen["media"], 1)} kWh/mes'),
            indicador('Mes con mayor consumo', MESES_COMPLETOS[resumen['mes_maximo']]),
        ], spacing=8),
        curva,
        ft.Row([ft.Text('Reparto anual por horario', size=10, color='#475569'), reparto],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
    ], spacing=5, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
       key='vista_consumo_12_meses', data=resumen)
