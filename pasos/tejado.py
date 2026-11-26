# GEOMETRÍA DEL TEJADO
# Convierte las coordenadas de los vértices en distancias, superficie y orientación aproximadas.
# Separa el cálculo geométrico de los controles visuales del mapa.

import math


# ==============================================================
# CONSTANTES
# ==============================================================

RADIO_TIERRA = 6371000.0


# ==============================================================
# DISTANCIA ENTRE DOS COORDENADAS
# ==============================================================

def calcular_distancia(punto1, punto2):
    """
    Calcula la distancia entre dos coordenadas GPS
    utilizando la fórmula de Haversine.

    Devuelve metros.
    """

    lat1, lon1 = punto1
    lat2, lon2 = punto2

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    diferencia_latitud = lat2 - lat1
    diferencia_longitud = lon2 - lon1

    a = (
        math.sin(diferencia_latitud / 2) ** 2
        +
        math.cos(lat1)
        * math.cos(lat2)
        * math.sin(diferencia_longitud / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    distancia = RADIO_TIERRA * c

    return distancia


# ==============================================================
# CALCULAR LOS CUATRO LADOS
# ==============================================================

def calcular_lados(puntos):
    """
    Calcula los cuatro lados del tejado.

    Los vértices deben marcarse siguiendo el perímetro:

        1 -------- 2
        |          |
        |          |
        4 -------- 3
    """

    if len(puntos) != 4:

        return None

    lado_12 = calcular_distancia(
        puntos[0],
        puntos[1],
    )

    lado_23 = calcular_distancia(
        puntos[1],
        puntos[2],
    )

    lado_34 = calcular_distancia(
        puntos[2],
        puntos[3],
    )

    lado_41 = calcular_distancia(
        puntos[3],
        puntos[0],
    )

    return (
        lado_12,
        lado_23,
        lado_34,
        lado_41,
    )


# ==============================================================
# CALCULAR DIMENSIONES
# ==============================================================

def calcular_dimensiones(puntos):
    """
    Calcula las dimensiones del tejado a partir de sus lados.

    El ancho se define como el lado corto y el alto como el lado largo,
    aunque el tejado esté girado respecto a los ejes del mapa. Cada dimensión
    es la media de uno de los dos pares de lados opuestos. Las distancias se
    calculan con Haversine directamente sobre las coordenadas GPS.
    """

    if len(puntos) != 4:

        return 0.0, 0.0

    puntos_ordenados = ordenar_puntos_perimetro(puntos)
    lados = calcular_lados(puntos_ordenados)
    # Durante el arrastre una esquina puede coincidir temporalmente con otra
    # o dejar los cuatro puntos alineados. En ese instante la envolvente
    # convexa tiene menos de cuatro vértices y no hay cuatro lados que medir.
    if lados is None:
        return 0.0, 0.0

    longitud_par_a = (lados[0] + lados[2]) / 2
    longitud_par_b = (lados[1] + lados[3]) / 2
    ancho = min(longitud_par_a, longitud_par_b)
    alto = max(longitud_par_a, longitud_par_b)

    return ancho, alto


def ordenar_puntos_perimetro(puntos):
    """Devuelve las cuatro esquinas en orden de perímetro, sin cruces.

    Se calcula la envolvente convexa en un plano local. Esto hace que el área
    no dependa del orden en que el usuario haya pulsado las esquinas.
    """

    if len(puntos) < 3:
        return list(puntos)

    latitud_referencia = math.radians(
        sum(punto[0] for punto in puntos) / len(puntos)
    )
    longitud_referencia = math.radians(
        sum(punto[1] for punto in puntos) / len(puntos)
    )

    proyectados = []
    for indice, (latitud, longitud) in enumerate(puntos):
        x = (
            RADIO_TIERRA
            * (math.radians(longitud) - longitud_referencia)
            * math.cos(latitud_referencia)
        )
        y = RADIO_TIERRA * (
            math.radians(latitud) - latitud_referencia
        )
        proyectados.append((x, y, indice))

    proyectados.sort()

    def giro(origen, punto_a, punto_b):
        return (
            (punto_a[0] - origen[0])
            * (punto_b[1] - origen[1])
            - (punto_a[1] - origen[1])
            * (punto_b[0] - origen[0])
        )

    mitad_inferior = []
    for punto in proyectados:
        while (
            len(mitad_inferior) >= 2
            and giro(mitad_inferior[-2], mitad_inferior[-1], punto) <= 0
        ):
            mitad_inferior.pop()
        mitad_inferior.append(punto)

    mitad_superior = []
    for punto in reversed(proyectados):
        while (
            len(mitad_superior) >= 2
            and giro(mitad_superior[-2], mitad_superior[-1], punto) <= 0
        ):
            mitad_superior.pop()
        mitad_superior.append(punto)

    envolvente = mitad_inferior[:-1] + mitad_superior[:-1]
    return [puntos[punto[2]] for punto in envolvente]


# ==============================================================
# CALCULAR ÁREA
# ==============================================================

def calcular_area(puntos):
    """
    Calcula el área del cuadrilátero a partir de sus cuatro vértices.

    Para una cubierta residencial, proyecta las coordenadas GPS a un plano
    local en metros y aplica la fórmula del polígono (shoelace). Así el área
    refleja los vértices ajustados aunque el tejado no sea perfectamente
    rectangular.
    """

    if len(puntos) != 4:

        return 0.0

    latitud_referencia = math.radians(
        sum(punto[0] for punto in puntos) / len(puntos)
    )
    longitud_referencia = math.radians(
        sum(punto[1] for punto in puntos) / len(puntos)
    )

    puntos_ordenados = ordenar_puntos_perimetro(puntos)

    coordenadas_xy = []
    for latitud, longitud in puntos_ordenados:
        x = (
            RADIO_TIERRA
            * (math.radians(longitud) - longitud_referencia)
            * math.cos(latitud_referencia)
        )
        y = RADIO_TIERRA * (
            math.radians(latitud) - latitud_referencia
        )
        coordenadas_xy.append((x, y))

    suma_cruzada = sum(
        coordenadas_xy[indice][0]
        * coordenadas_xy[(indice + 1) % len(coordenadas_xy)][1]
        - coordenadas_xy[(indice + 1) % len(coordenadas_xy)][0]
        * coordenadas_xy[indice][1]
        for indice in range(len(coordenadas_xy))
    )

    return abs(suma_cruzada) / 2.0


# ==============================================================
# CALCULAR RUMBO ENTRE DOS PUNTOS
# ==============================================================

def calcular_rumbo(punto1, punto2):
    """
    Calcula el rumbo desde punto1 hacia punto2.

    Resultado:

        0°   -> Norte
        90°  -> Este
        180° -> Sur
        270° -> Oeste
    """

    lat1, lon1 = punto1
    lat2, lon2 = punto2

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    diferencia_longitud = math.radians(
        lon2 - lon1
    )

    x = (
        math.sin(diferencia_longitud)
        * math.cos(lat2)
    )

    y = (
        math.cos(lat1)
        * math.sin(lat2)
        -
        math.sin(lat1)
        * math.cos(lat2)
        * math.cos(diferencia_longitud)
    )

    rumbo = math.degrees(
        math.atan2(x, y)
    )

    rumbo = (
        rumbo + 360
    ) % 360

    return rumbo


# ==============================================================
# CALCULAR ORIENTACIÓN
# ==============================================================

def calcular_orientacion(puntos):
    """
    Calcula la orientación aproximada del lado más largo
    del tejado.
    """

    lados = calcular_lados(
        puntos
    )

    if lados is None:

        return 0.0

    lado_12, lado_23, lado_34, lado_41 = lados

    # ==========================================================
    # COMPARAR LAS DOS DIRECCIONES PRINCIPALES
    # ==============================================================

    longitud_horizontal = (
        lado_12 + lado_34
    ) / 2.0

    longitud_vertical = (
        lado_23 + lado_41
    ) / 2.0

    # ==========================================================
    # ELEGIR EL LADO LARGO
    # ==============================================================

    if longitud_horizontal >= longitud_vertical:

        punto_inicio = puntos[0]
        punto_fin = puntos[1]

    else:

        punto_inicio = puntos[1]
        punto_fin = puntos[2]

    orientacion = calcular_rumbo(
        punto_inicio,
        punto_fin,
    )

    return orientacion
