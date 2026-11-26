# CATÁLOGO DE BATERÍAS
# Contiene datos técnicos de los equipos que puede evaluar el motor de almacenamiento.
# Capacidad útil, potencia y compatibilidad se emplean en la simulación; no son resultados calculados.

# ==============================================================
# CATÁLOGO DE BATERÍAS
# ==============================================================
#
# El programa ofrece DOS alternativas compatibles
# con cada familia de inversor.
#
# HUAWEI MAP0:
#   - LUNA2000-7-S1
#   - LUNA2000-14-S1
#
# FRONIUS SYMO GEN24 PLUS:
#   - BYD HVS 5.1
#   - BYD HVS 7.7
#
# ==============================================================


BATERIAS = [

    # ==========================================================
    # HUAWEI
    # ==========================================================

    {
        "id": "HUAWEI-LUNA2000-7-S1",

        "fabricante": "Huawei",

        "familia": "LUNA2000-S1",

        "modelo": "LUNA2000-7-S1",

        "tecnologia": "LiFePO4",

        "capacidad_util_kwh": 6.9,

        "potencia_carga_max_kw": 3.5,

        "potencia_descarga_max_kw": 3.5,

        "url_especificaciones": "https://solar.huawei.com/en/products/LUNA2000-7-14-21-S1/specs.html",

        "url_precio": "https://www.senetic.es/product/LUNA2000-7-S1",

        "compatibilidad": "huawei_map0",
    },

    {
        "id": "HUAWEI-LUNA2000-14-S1",

        "fabricante": "Huawei",

        "familia": "LUNA2000-S1",

        "modelo": "LUNA2000-14-S1",

        "tecnologia": "LiFePO4",

        "capacidad_util_kwh": 13.8,

        "potencia_carga_max_kw": 7.0,

        "potencia_descarga_max_kw": 7.0,

        "url_especificaciones": "https://solar.huawei.com/en/products/LUNA2000-7-14-21-S1/specs.html",

        "url_precio": "https://cuencasolar.es/producto/kit-bateria-huawei-luna2000-7-s1-69-kwh-con-bms/",

        "compatibilidad": "huawei_map0",
    },


    # ==========================================================
    # BYD
    # ==========================================================

    {
        "id": "BYD-HVS-5.1",

        "fabricante": "BYD",

        "familia": "Battery-Box Premium HVS",

        "modelo": "HVS 5.1",

        "tecnologia": "LiFePO4",

        "capacidad_util_kwh": 5.12,

        # No inventamos una potencia a partir de V × A.
        # El límite de la simulación lo establecerá
        # principalmente el inversor Fronius.

        "potencia_carga_max_kw": None,

        "potencia_descarga_max_kw": None,

        "url_especificaciones": "https://www.bydbatterybox.com/uploads/downloads/241212_Datasheet_Battery-Box%20HVS_V1.4_EN-675a34b4e7bfb.pdf",

        "url_precio": "https://www.autoconsumosolar.es/es/shop/byd-byd-b-box-premium-hvs-5-1-512-kwh-hvs5-1-21094",

        "compatibilidad":
            "fronius_symo_gen24_plus",
    },

    {
        "id": "BYD-HVS-7.7",

        "fabricante": "BYD",

        "familia": "Battery-Box Premium HVS",

        "modelo": "HVS 7.7",

        "tecnologia": "LiFePO4",

        "capacidad_util_kwh": 7.68,

        "potencia_carga_max_kw": None,

        "potencia_descarga_max_kw": None,

        "url_especificaciones": "https://www.bydbatterybox.com/uploads/downloads/241212_Datasheet_Battery-Box%20HVS_V1.4_EN-675a34b4e7bfb.pdf",

        "url_precio": "https://www.autoconsumosolar.es/es/shop/byd-byd-byd-battery-box-premium-hvs-7-7-768-kwh-hvs7-7-hvs7-7-21038",

        "compatibilidad":
            "fronius_symo_gen24_plus",
    },
]


# ==============================================================
# LÍMITES HUAWEI MAP0
# ==============================================================

LIMITES_HUAWEI_MAP0 = {

    "5K-MAP0": 5.5,

    "6K-MAP0": 6.6,

    "8K-MAP0": 8.8,

    "10K-MAP0": 11.0,

    "12K-MAP0": 12.0,
}


# ==============================================================
# LÍMITES FRONIUS SYMO GEN24 PLUS
# ==============================================================

LIMITES_FRONIUS_GEN24 = {

    "3.0": 3.15,

    "4.0": 4.18,

    "5.0": 5.20,

    "6.0": 6.22,

    "8.0": 8.26,

    "10.0": 10.30,
}

# Condiciones publicadas por los fabricantes. Son límites de funcionamiento,
# no temperaturas óptimas ni curvas de degradación para calcular amortización.
for _equipo in BATERIAS:
    if _equipo['fabricante'] == 'Huawei':
        _equipo.update(
            temperatura_operacion_min_c=-20, temperatura_operacion_max_c=55,
            proteccion='IP66',
            nota_termica='En frío, el calentamiento interno consume energía y reduce la eficiencia.',
            url_manual='https://info.support.huawei.com/Energy/info/es_ES/solar/docView/EDOC1100360297')
    else:
        _equipo.update(
            temperatura_operacion_min_c=-10, temperatura_operacion_max_c=50,
            proteccion='IP55',
            nota_termica='La carga se reduce entre −10 y +5 °C según el fabricante.',
            url_manual='https://www.bydbatterybox.com/uploads/downloads/240819_BYD_Battery-Box_Premium_HVS%26HVM_Operating_Manual_V2.2_EN-66c3074aaaf17.pdf')
del _equipo
