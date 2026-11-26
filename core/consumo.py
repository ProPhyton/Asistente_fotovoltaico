# LECTURA DEL CONSUMO DE DISTRIBUIDORA
# Interpreta números, fechas y horas del CSV para obtener una serie de consumo utilizable.
# La interfaz recibe los datos preparados y los mensajes de validación de esta capa.

import csv
import io
from datetime import datetime


# ==============================================================
# NORMALIZAR NOMBRES DE COLUMNAS
# ==============================================================

def normalizar_columna(texto):
    return (
        str(texto)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("/", "_")
    )


# ==============================================================
# CONVERTIR NÚMERO
# ==============================================================

def convertir_numero(valor):

    texto = str(valor).strip()

    if not texto:
        raise ValueError("Valor vacío")

    # ----------------------------------------------------------
    # Formato español:
    # 1.234,56  -> 1234.56
    # 0,503     -> 0.503
    # ----------------------------------------------------------

    if "," in texto and "." in texto:

        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "")
            texto = texto.replace(",", ".")

    elif "," in texto:

        texto = texto.replace(",", ".")

    return float(texto)


# ==============================================================
# CONVERTIR FECHA
# ==============================================================

def convertir_fecha(texto):

    if not texto:
        return None

    formatos = [
        "%d/%m/%Y",
        "%Y-%m-%d",
        "%d-%m-%Y",
    ]

    for formato in formatos:

        try:
            return datetime.strptime(
                texto.strip(),
                formato,
            ).date()

        except ValueError:
            pass

    return None


def convertir_hora(texto):
    """Devuelve la hora de inicio del intervalo (acepta, por ejemplo, 00:00)."""
    if texto is None or str(texto).strip() == "":
        return None

    valor = str(texto).strip()
    if ":" in valor:
        partes = valor.split(":")
        try:
            hora = int(partes[0])
            minuto = int(partes[1])
        except (ValueError, IndexError):
            raise ValueError(f"Hora no válida: {valor}")
        if minuto != 0:
            raise ValueError("El perfil debe contener intervalos horarios en punto.")
        return hora

    numero = float(valor.replace(",", "."))
    if not numero.is_integer():
        raise ValueError("La hora debe ser un número entero.")
    return int(numero)


# ==============================================================
# LEER CSV DE CONSUMOS
# ==============================================================

# Interpreta las columnas del fichero y prepara el consumo horario que utilizarán gráficas y simulación.
def leer_consumo_csv(ruta):

    # ==========================================================
    # LEER ARCHIVO
    # ==============================================================

    contenido = None

    for codificacion in [
        "utf-8-sig",
        "utf-8",
        "latin-1",
    ]:

        try:

            with open(
                ruta,
                "r",
                encoding=codificacion,
                newline="",
            ) as archivo:

                contenido = archivo.read()

            break

        except UnicodeDecodeError:
            continue


    if contenido is None:

        raise ValueError(
            "No se ha podido leer el archivo."
        )


    # ==========================================================
    # DETECTAR SEPARADOR
    # ==============================================================

    primera_linea = (
        contenido.splitlines()[0]
        if contenido.splitlines()
        else ""
    )

    if primera_linea.count(";") >= primera_linea.count(","):
        separador = ";"
    else:
        separador = ","


    lector = csv.DictReader(
        io.StringIO(contenido),
        delimiter=separador,
    )


    if not lector.fieldnames:

        raise ValueError(
            "El archivo no contiene una cabecera válida."
        )


    # ==========================================================
    # MAPA DE COLUMNAS
    # ==============================================================

    columnas = {
        normalizar_columna(nombre):
            nombre

        for nombre in lector.fieldnames
    }


    # ==========================================================
    # BUSCAR COLUMNA DE CONSUMO
    # ==============================================================

    posibles_consumo = [
        "consumo_kwh",
        "consumokwh",
        "consumo",
        "energia_kwh",
        "energia",
    ]


    columna_consumo = None

    for candidata in posibles_consumo:

        if candidata in columnas:

            columna_consumo = (
                columnas[candidata]
            )

            break


    if columna_consumo is None:

        raise ValueError(
            "No encuentro la columna de consumo. "
            "Debe existir una columna como "
            "'Consumo_kWh'."
        )


    # ==========================================================
    # BUSCAR FECHA Y HORA
    # ==============================================================

    columna_fecha = (
        columnas.get("fecha")
    )

    columna_hora = (
        columnas.get("hora")
    )


    # ==========================================================
    # PROCESAR DATOS
    # ==============================================================

    perfil = []

    consumo_total = 0.0

    fechas_validas = []


    for fila in lector:

        valor = fila.get(
            columna_consumo
        )


        if valor in (
            None,
            "",
        ):

            continue


        try:

            consumo = convertir_numero(
                valor
            )

        except ValueError:

            continue


        consumo_total += consumo


        fecha_texto = (
            fila.get(columna_fecha)
            if columna_fecha
            else None
        )

        hora_texto = (
            fila.get(columna_hora)
            if columna_hora
            else None
        )


        fecha_convertida = (
            convertir_fecha(
                fecha_texto
            )
        )


        if fecha_convertida:

            fechas_validas.append(
                fecha_convertida
            )


        try:
            hora = convertir_hora(hora_texto)
        except ValueError:
            hora = hora_texto


        perfil.append({
            "fecha":
                fecha_texto,

            "hora":
                hora,

            "consumo_kwh":
                consumo,
        })


    # ==========================================================
    # VALIDAR
    # ==============================================================

    if not perfil:

        raise ValueError(
            "No se han encontrado registros "
            "de consumo válidos."
        )


    if consumo_total <= 0:

        raise ValueError(
            "El consumo total del archivo "
            "no es válido."
        )


    # ==========================================================
    # PERIODO
    # ==============================================================

    fecha_inicial = None
    fecha_final = None
    dias_periodo = None


    if fechas_validas:

        inicio = min(
            fechas_validas
        )

        fin = max(
            fechas_validas
        )

        fecha_inicial = (
            inicio.strftime(
                "%d/%m/%Y"
            )
        )

        fecha_final = (
            fin.strftime(
                "%d/%m/%Y"
            )
        )

        dias_periodo = (
            fin - inicio
        ).days + 1


    es_periodo_anual = (

        dias_periodo is None

        or

        330 <= dias_periodo <= 370
    )


    # ==========================================================
    # RESULTADO
    # ==============================================================

    return {

        "consumo_anual_kwh":
            consumo_total,

        "consumo_periodo_kwh":
            consumo_total,

        "perfil_horario":
            perfil,

        "numero_registros":
            len(perfil),

        "fecha_inicial":
            fecha_inicial,

        "fecha_final":
            fecha_final,

        "dias_periodo":
            dias_periodo,

        "es_periodo_anual":
            es_periodo_anual,
    }
