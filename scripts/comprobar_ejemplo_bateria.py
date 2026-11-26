"""Repite un ejemplo ficticio sin modificar la instalación guardada del usuario.

Ejecutar desde la raíz: .venv/Scripts/python.exe scripts/comprobar_ejemplo_bateria.py
La serie PVGIS descargada permite repetir la comprobación sin conexión.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from core.baterias import analizar_baterias, limitar_produccion, perfil_pvgis_local
from core.dimensionado import seleccionar_inversor
from core.perfil_consumo import obtener_perfil_personalizado
from core.precios_mercado import estimar_presupuesto
from datos.modulos_fv import MODULOS_FV
from pasos.baterias import aplicar_criterio_economico_baterias


def preparar_ejemplo(consumo_anual=15000, tipo="nocturno"):
    """Usa el mismo dimensionado, perfiles y criterio económico de la aplicación."""
    modulo = deepcopy(next(m for m in MODULOS_FV if m["modelo"] == "CS3Y-500MS"))
    seleccion = seleccionar_inversor(modulo, 20, 10)["seleccion"]
    assert seleccion and seleccion["valido_electrico"]
    inversor = seleccion["inversor"]
    pvgis = json.loads((RAIZ / "datos/cache/pvgis_demo_madrid_10kwp.json").read_text())
    info = obtener_perfil_personalizado({"consumo_anual_kwh": consumo_anual}, tipo)
    fv = limitar_produccion(perfil_pvgis_local(pvgis, 2026), inversor)
    resultado = aplicar_criterio_economico_baterias(
        analizar_baterias(info["perfil_horario"], fv, inversor), 2026,
    )
    datos = {
        "ubicacion": {"latitud": 40.4, "longitud": -3.7},
        "solar": {"inclinacion": 30, "azimut": 0, "perdidas_sistema_pct": 14},
        "consumo": {"consumo_anual_kwh": consumo_anual},
        "dimensionado": {
            "modulo": modulo, "numero_paneles": 20, "potencia_kwp": 10,
            "inversor": inversor, "estrategia": "mayor_potencia",
        },
        "bateria": {"tipo_perfil": tipo},
    }
    return datos, info, fv, resultado, pvgis


def resumen_ejemplo():
    datos, info, fv, resultado, pvgis = preparar_ejemplo()
    recomendada = resultado["recomendada"]
    presupuesto = estimar_presupuesto(datos["dimensionado"], recomendada)
    sin_bateria = sum(presupuesto[k] for k in (
        "paneles", "inversor", "estructura", "electricidad", "montaje", "legalizacion", "otros",
    ))
    return {
        "caso": "Demostración ficticia en Madrid, no vivienda medida",
        "ubicacion": datos["ubicacion"],
        "consumo_anual_kwh": datos["consumo"]["consumo_anual_kwh"],
        "perfil": info["tipo_perfil"] if "tipo_perfil" in info else "nocturno",
        "fuente_consumo": info["fuente"],
        "anio_meteorologico_pvgis": pvgis["anio_pvgis"],
        "anio_calendario_simulacion": 2026,
        "horas_simuladas": len(fv),
        "produccion_fv_kwh": sum(fv),
        "inversor": datos["dimensionado"]["inversor"]["modelo"],
        "sin_bateria": {k: v for k, v in resultado["balance_sin_bateria"].items()
                        if not isinstance(v, list)},
        "baterias_evaluadas": [{k: b.get(k) for k in (
            "modelo", "capacidad_util_kwh", "coste_estimado_equipo_eur",
            "energia_desde_bateria_kwh", "compra_red_kwh", "excedentes_restantes_kwh",
            "coste_energia_sin_bateria_eur", "coste_energia_con_bateria_eur",
            "ahorro_anual_bateria_eur", "retorno_simple_equipo_anios", "recomendada",
        )} for b in resultado["baterias"]],
        "presupuesto_orientativo_sin_iva": presupuesto,
        "total_sin_bateria_eur": round(sin_bateria, 2),
        "total_con_bateria_eur": round(sin_bateria + presupuesto["bateria"], 2),
    }


if __name__ == "__main__":
    print(json.dumps(resumen_ejemplo(), indent=2, ensure_ascii=True))
