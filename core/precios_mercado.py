# ESTIMACIÓN DEL PRESUPUESTO
# Asigna importes orientativos al equipo y calcula partidas auxiliares a partir del subtotal FV.
# Los enlaces son referencias de consulta: no se descargan precios en tiempo real.
# Los importes se expresan sin IVA y no equivalen a un presupuesto de instalador.

"""Precios orientativos de mercado para completar un presupuesto inicial.

Importes sin IVA y sujetos a revisión. No son ofertas ni precios garantizados.
"""

from decimal import Decimal, ROUND_HALF_UP

FECHA_REFERENCIA = "2026-11-05"
VERSION_PRECIOS = "ofertas_modelo_2026_11_14_luna7"

FUENTES = {
    "paneles": "https://autosolar.es/mi-experiencia-placas-solares/cuanto-cuesta-una-instalacion-fotovoltaica",
    "inversores": "https://energytec.es/inversores-solares/1223-inversor-huawei-sun2000-10k-map0.html",
    "baterias": "https://energiasolarhogar.es/huawei-luna2000-precio-instalacion-espana/",
}

# Referencias de consulta: los importes auxiliares siguen siendo una estimación
# del programa, no precios extraídos de estos catálogos o presupuestos.
# Cada oferta conserva el importe publicado y su base fiscal. El programa
# trabaja sin IVA; nunca se divide un precio que ya es neto por 1,21.
def oferta(importe, url, proveedor, incluye_iva=True, alcance='Equipo; sin montaje', estado='oferta_modelo'):
    bruto = Decimal(str(importe))
    neto = (bruto / Decimal('1.21') if incluye_iva else bruto).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return dict(precio_sin_iva=float(neto), importe_publicado=float(bruto),
                iva_incluido=incluye_iva, tipo_iva=0.21 if incluye_iva else None,
                fuente=url, proveedor=proveedor, alcance=alcance,
                estado=estado, fecha=FECHA_REFERENCIA)

# Referencias minoristas de modelos exactos, no medias de gamas ni precios mínimos garantizados.
PRECIOS_MODELO = {}
for kw, neto, identificador in [
    (5,924.79,'25108250'), (6,1033.88,'25106568'), (8,1225.62,'25107145'),
    (10,1377.69,'25108260'), (12,1488.43,'25108189'),
]:
    modelo=f'SUN2000-{kw}K-MAP0'
    PRECIOS_MODELO[modelo]=oferta(neto,
        f'https://www.obramat.es/productos/inversor-de-red-hibrido-trifasico-{kw}kw-huawei-sun2000-{kw}k-map0-{identificador}.html',
        'Obramat', incluye_iva=False)
for kw, importe, fuente, proveedor, iva in [
    (3,1529.07,'https://www.senetic.es/category/fronius-25451/','Senetic',False),
    (4,1630.23,'https://www.senetic.es/category/fronius-25451/','Senetic',False),
    (5,2023.70,'https://solarify.es/productos/fronius-symo-gen24-5-0-plus/','Solarify',True),
    (6,2509.22,'https://solarcomponents.es/producto/fronius-symo-gen24-6-0-plus/','Solar Components',False),
    (8,2870.90,'https://store.climaverd.com/product/fronius-symo-gen24-8-0-plus/','ClimaVerd',True),
    (10,2991.40,'https://store.climaverd.com/product/fronius-symo-gen24-10-0-plus/','ClimaVerd',True),
]:
    PRECIOS_MODELO[f'SYMO GEN24 PLUS {kw}.0']=oferta(importe,fuente,proveedor,iva)

URL_KIT_HUAWEI='https://cuencasolar.es/producto/kit-bateria-huawei-luna2000-7-s1-69-kwh-con-bms/'
URL_MODULO_HUAWEI='https://cuencasolar.es/producto/huawei-luna2000-7-s1-modulo-de-bateria-69kwh/'
PRECIOS_MODELO['LUNA2000-7-S1']=oferta(2981.40,
    'https://www.senetic.es/product/LUNA2000-7-S1', 'Senetic', incluye_iva=False,
    alcance='1 LUNA2000-7-E1 de 6,9 kWh + 1 control LUNA2000-10KW-C1; sin montaje ni transporte')
PRECIOS_MODELO['LUNA2000-7-S1']['fecha']='2026-11-14'
# Torre de 13,8 kWh: kit de un módulo + segundo módulo; se cuenta un solo BMS.
PRECIOS_MODELO['LUNA2000-14-S1']=oferta(7732.23,URL_KIT_HUAWEI,'CuencaSolar',
    alcance='Kit 4.435,80 EUR + módulo 3.296,43 EUR: 2 módulos + 1 BMS; sin montaje', estado='suma_componentes')
PRECIOS_MODELO['LUNA2000-14-S1']['fuentes_componentes']=[URL_KIT_HUAWEI, URL_MODULO_HUAWEI]
PRECIOS_MODELO['HVS 5.1']=oferta(4109.27,
    'https://www.autoconsumosolar.es/es/shop/byd-byd-b-box-premium-hvs-5-1-512-kwh-hvs5-1-21094',
    'AutoconsumoSolar', incluye_iva=False,
    alcance='Oferta HVS 5.1: confirmar expresamente BCU/base con el proveedor; sin montaje', estado='oferta_alcance_por_confirmar')
PRECIOS_MODELO['HVS 7.7']=oferta(5787.38,
    'https://www.autoconsumosolar.es/es/shop/byd-byd-byd-battery-box-premium-hvs-7-7-768-kwh-hvs7-7-hvs7-7-21038',
    'AutoconsumoSolar', incluye_iva=False, alcance='3 módulos HVS + unidad de control; sin montaje')
REFERENCIAS_PRECIOS_VERIFICADOS = {modelo:r['fuente'] for modelo,r in PRECIOS_MODELO.items()}


def referencia_precio(equipo):
    """Trazabilidad del precio exacto; los modelos sin oferta siguen estimados."""
    modelo=str((equipo or {}).get('modelo_unitario') or (equipo or {}).get('modelo') or '').upper()
    return PRECIOS_MODELO.get(modelo)

REFERENCIAS_PARTIDAS = {
    "estructura": "https://cuencasolar.es/categoria/estructuras/",
    "electricidad": "https://www.suenergiasolar.com/tienda/categoria/protecciones-corriente-continua/",
    "montaje": "https://www.sfe-solar.com/paneles-solares/instalacion/",
    "legalizacion": "https://www.manitassevilla.com/placas-solares/",
    "otros": "https://www.sfe-solar.com/",
}

def precio_panel(modulo):
    """Precio unitario estimado del módulo, sin IVA."""
    potencia = float(modulo.get("potencia_w") or 0)
    # Hipótesis de precio unitario del proyecto, no oferta del modelo exacto.
    # La antigua referencia ya no publica los importes que se le atribuían.
    if potencia <= 0:
        return 108.0
    return round(max(95.0, min(120.0, 95.0 + (potencia - 400.0) * 0.25)), 2)


def precio_inversor(inversor):
    referencia = referencia_precio(inversor)
    if referencia:
        return referencia['precio_sin_iva']
    potencia = float(inversor.get("potencia_nominal_kw") or 0)
    return round(max(800.0, potencia * 150.0), 2)


def precio_bateria(bateria):
    modelo = str(bateria.get("modelo_unitario") or bateria.get("modelo") or "").upper()
    capacidad = float(bateria.get("capacidad_util_kwh") or 0)
    unidades = int(bateria.get("numero_baterias") or 1)
    if unidades == 2 and bateria.get("modelo_unitario"):
        return 2 * precio_bateria({
            "modelo": bateria["modelo_unitario"],
            "capacidad_util_kwh": capacidad / 2,
        })
    referencia = referencia_precio(bateria)
    if referencia:
        return referencia['precio_sin_iva']
    # Referencia de mercado para baterías residenciales cuando no hay precio
    # público del modelo concreto.
    return round(capacidad * 650.0, 2)


# Paneles = cantidad × precio unitario; inversor = referencia del modelo.
# Las partidas auxiliares se estiman sobre el subtotal paneles + inversor: 10 % estructura,
# 10 % electricidad, 15 % montaje y 5 % legalización. La batería se añade por separado.
def estimar_presupuesto(dimensionado, bateria):
    """Devuelve partidas basadas en equipo seleccionado y costes auxiliares."""
    modulo = dimensionado.get("modulo") or {}
    inversor = dimensionado.get("inversor") or {}
    numero_paneles = int(dimensionado.get("numero_paneles") or 0)
    paneles = round(numero_paneles * precio_panel(modulo), 2)
    inversor_coste = precio_inversor(inversor)
    subtotal_equipos = paneles + inversor_coste
    return {
        "paneles": paneles,
        "inversor": inversor_coste,
        "estructura": round(subtotal_equipos * 0.10, 2),
        "electricidad": round(subtotal_equipos * 0.10, 2),
        "montaje": round(subtotal_equipos * 0.15, 2),
        "legalizacion": round(subtotal_equipos * 0.05, 2),
        "otros": 0.0,
        "bateria": precio_bateria(bateria) if bateria else 0.0,
        "fuentes": dict(FUENTES,
            inversores=(referencia_precio(inversor) or {}).get('fuente', FUENTES['inversores']),
            baterias=(referencia_precio(bateria) or {}).get('fuente', FUENTES['baterias'])),
        "referencias_equipos": {
            'inversor': referencia_precio(inversor), 'bateria': referencia_precio(bateria),
            'paneles': {'estado': 'estimado_sin_oferta_modelo', 'fuente': FUENTES['paneles']},
        },
        "version_precios": VERSION_PRECIOS,
        "fecha_referencia": FECHA_REFERENCIA,
    }
