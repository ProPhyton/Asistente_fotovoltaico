# PERSISTENCIA LOCAL
# Escribe y lee la ranura en el perfil del usuario mediante JSON.
# Este módulo serializa los datos recibidos; main.py decide qué parte del proyecto se conserva.

"""Persistencia de una única ranura local para el proyecto fotovoltaico."""

from __future__ import annotations

import json
import hashlib
import os
import sys
from datetime import date, datetime
from pathlib import Path


VERSION_RANURA = 1


def copiar_datos_persistentes(valor):
    """Excluye controles, callbacks y estados de tareas de la instantánea."""
    if isinstance(valor, dict):
        return {k: copiar_datos_persistentes(v) for k, v in valor.items()
                if (not k.startswith('_') or k == '_firma_entrada_analisis') and not callable(v)}
    if isinstance(valor, (list, tuple)):
        return [copiar_datos_persistentes(v) for v in valor]
    return valor


def firma_entrada_analisis(datos):
    entradas = [datos.get(k) for k in ('ubicacion', 'solar', 'dimensionado', 'consumo')]
    contenido = json.dumps(copiar_datos_persistentes(entradas), sort_keys=True,
                           default=_serializar_especial, ensure_ascii=False)
    return hashlib.sha256(contenido.encode('utf-8')).hexdigest()


def invalidar_instalacion(datos, solar=False):
    """Conserva entradas del usuario y descarta cálculos dependientes antiguos."""
    if solar:
        for clave in ('resultados', 'respuesta_pvgis', 'perfil_fv_horario'):
            datos.setdefault('solar', {}).pop(clave, None)
        datos['solar']['completado'] = False
    dimensionado = datos.setdefault('dimensionado', {})
    dimensionado.update(completado=False, confirmado=False)
    for clave in ('perfil_fv_horario', 'numero_paneles', 'potencia_kwp',
                  'produccion_anual_kwh', 'inversor', 'inversor_seleccionado',
                  'inversor_valido', 'alternativas', 'strings'):
        dimensionado.pop(clave, None)
    perfil = (datos.get('bateria') or {}).get('tipo_perfil', 'diurno')
    datos['bateria'] = {'tipo_perfil': perfil, 'completado': False}
    datos['balance_economico'] = {}
    progreso = datos.setdefault('progreso', {})
    progreso['max_paso_desbloqueado'] = min(progreso.get('max_paso_desbloqueado', 1), 2 if solar else 3)


def ruta_ranura() -> Path:
    """Devuelve una ruta persistente del usuario, fuera de la carpeta del código."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "AsistenteAutoconsumo" / "ranura_proyecto.json"


def _serializar_especial(valor):
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    if isinstance(valor, Path):
        return str(valor)
    raise TypeError(f"Tipo de dato no compatible con el guardado: {type(valor).__name__}")


def guardar_ranura(datos: dict) -> dict:
    """Guarda el estado completo de la aplicación reemplazando la ranura anterior."""
    destino = ruta_ranura()
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardado_en = datetime.now().astimezone().isoformat(timespec="seconds")
    temporal = destino.with_suffix(".tmp")
    envoltorio = {
        "version": VERSION_RANURA,
        "guardado_en": guardado_en,
        "datos": datos,
    }
    try:
        with temporal.open("w", encoding="utf-8") as archivo:
            json.dump(
                envoltorio,
                archivo,
                ensure_ascii=False,
                indent=2,
                default=_serializar_especial,
            )
        os.replace(temporal, destino)
    finally:
        if temporal.exists():
            temporal.unlink()
    return {"guardado_en": guardado_en, "ruta": destino}


def cargar_ranura() -> dict | None:
    """Lee la ranura y comprueba que contiene una estructura de proyecto válida."""
    origen = ruta_ranura()
    if not origen.is_file():
        return None
    with origen.open("r", encoding="utf-8") as archivo:
        envoltorio = json.load(archivo)
    if not isinstance(envoltorio, dict) or envoltorio.get("version") != VERSION_RANURA:
        raise ValueError("La ranura guardada no es compatible con esta versión del programa.")
    datos = envoltorio.get("datos")
    if not isinstance(datos, dict) or not isinstance(datos.get("paso"), int):
        raise ValueError("El archivo de guardado no contiene un proyecto válido.")
    if not 1 <= datos["paso"] <= 6:
        raise ValueError("El paso guardado está fuera del intervalo permitido.")
    return {"guardado_en": envoltorio.get("guardado_en"), "datos": datos}

