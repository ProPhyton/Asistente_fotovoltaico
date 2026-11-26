# CATÁLOGO DE INVERSORES
# Define las características de potencia y los límites eléctricos usados al comprobar el dimensionado.

from copy import deepcopy


# ==============================================================
# INVERSORES
# ==============================================================

INVERSORES = [

    # ==========================================================
    # HUAWEI SUN2000-MAP0
    # ==========================================================

    {
        "id": "HUAWEI-SUN2000-5K-MAP0",

        "fabricante": "Huawei",
        "familia": "SUN2000-MAP0",
        "modelo": "SUN2000-5K-MAP0",

        "potencia_nominal_kw": 5.0,
        "eficiencia_europea_pct": 97.5,

        # Potencia FV recomendada por Huawei
        "potencia_fv_max_wp": 9000.0,
        "limite_pv_tipo": "recomendado",

        "max_tension_entrada_v": 1100.0,

        "mppt_min_v": 160.0,
        "mppt_max_v": 1000.0,

        "mppt_nominal_min_v": 160.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "HUAWEI-SUN2000-6K-MAP0",

        "fabricante": "Huawei",
        "familia": "SUN2000-MAP0",
        "modelo": "SUN2000-6K-MAP0",

        "potencia_nominal_kw": 6.0,
        "eficiencia_europea_pct": 97.7,

        "potencia_fv_max_wp": 11000.0,
        "limite_pv_tipo": "recomendado",

        "max_tension_entrada_v": 1100.0,

        "mppt_min_v": 160.0,
        "mppt_max_v": 1000.0,

        "mppt_nominal_min_v": 160.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "HUAWEI-SUN2000-8K-MAP0",

        "fabricante": "Huawei",
        "familia": "SUN2000-MAP0",
        "modelo": "SUN2000-8K-MAP0",

        "potencia_nominal_kw": 8.0,
        "eficiencia_europea_pct": 98.0,

        "potencia_fv_max_wp": 14600.0,
        "limite_pv_tipo": "recomendado",

        "max_tension_entrada_v": 1100.0,

        "mppt_min_v": 160.0,
        "mppt_max_v": 1000.0,

        "mppt_nominal_min_v": 160.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "HUAWEI-SUN2000-10K-MAP0",

        "fabricante": "Huawei",
        "familia": "SUN2000-MAP0",
        "modelo": "SUN2000-10K-MAP0",

        "potencia_nominal_kw": 10.0,
        "eficiencia_europea_pct": 98.1,

        "potencia_fv_max_wp": 18000.0,
        "limite_pv_tipo": "recomendado",

        "max_tension_entrada_v": 1100.0,

        "mppt_min_v": 160.0,
        "mppt_max_v": 1000.0,

        "mppt_nominal_min_v": 160.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "HUAWEI-SUN2000-12K-MAP0",

        "fabricante": "Huawei",
        "familia": "SUN2000-MAP0",
        "modelo": "SUN2000-12K-MAP0",

        "potencia_nominal_kw": 12.0,
        "eficiencia_europea_pct": 98.2,

        "potencia_fv_max_wp": 22000.0,
        "limite_pv_tipo": "recomendado",

        "max_tension_entrada_v": 1100.0,

        "mppt_min_v": 160.0,
        "mppt_max_v": 1000.0,

        "mppt_nominal_min_v": 160.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 16.0,
                "isc_max_a": 22.0,
            },
        ],

        "hibrido": True,
    },


    # ==========================================================
    # FRONIUS SYMO GEN24 PLUS
    # ==========================================================

    {
        "id": "FRONIUS-SYMO-GEN24-PLUS-3",

        "fabricante": "Fronius",
        "familia": "Symo GEN24 Plus",
        "modelo": "Symo GEN24 Plus 3.0",

        "potencia_nominal_kw": 3.0,
        "eficiencia_europea_pct": 96.7,

        "potencia_fv_max_wp": 4500.0,
        "limite_pv_tipo": "maximo",

        "max_tension_entrada_v": 1000.0,

        "mppt_min_v": 80.0,
        "mppt_max_v": 800.0,

        # Rango MPP con potencia nominal
        "mppt_nominal_min_v": 125.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 2,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "FRONIUS-SYMO-GEN24-PLUS-4",

        "fabricante": "Fronius",
        "familia": "Symo GEN24 Plus",
        "modelo": "Symo GEN24 Plus 4.0",

        "potencia_nominal_kw": 4.0,
        "eficiencia_europea_pct": 97.2,

        "potencia_fv_max_wp": 6000.0,
        "limite_pv_tipo": "maximo",

        "max_tension_entrada_v": 1000.0,

        "mppt_min_v": 80.0,
        "mppt_max_v": 800.0,

        "mppt_nominal_min_v": 170.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 2,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "FRONIUS-SYMO-GEN24-PLUS-5",

        "fabricante": "Fronius",
        "familia": "Symo GEN24 Plus",
        "modelo": "Symo GEN24 Plus 5.0",

        "potencia_nominal_kw": 5.0,
        "eficiencia_europea_pct": 97.5,

        "potencia_fv_max_wp": 7500.0,
        "limite_pv_tipo": "maximo",

        "max_tension_entrada_v": 1000.0,

        "mppt_min_v": 80.0,
        "mppt_max_v": 800.0,

        "mppt_nominal_min_v": 210.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 2,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "FRONIUS-SYMO-GEN24-PLUS-6",

        "fabricante": "Fronius",
        "familia": "Symo GEN24 Plus",
        "modelo": "Symo GEN24 Plus 6.0",

        "potencia_nominal_kw": 6.0,
        "eficiencia_europea_pct": 97.7,

        "potencia_fv_max_wp": 9000.0,
        "limite_pv_tipo": "maximo",

        "max_tension_entrada_v": 1000.0,

        "mppt_min_v": 80.0,
        "mppt_max_v": 800.0,

        "mppt_nominal_min_v": 174.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 2,

                "corriente_max_a": 25.0,
                "isc_max_a": 40.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "FRONIUS-SYMO-GEN24-PLUS-8",

        "fabricante": "Fronius",
        "familia": "Symo GEN24 Plus",
        "modelo": "Symo GEN24 Plus 8.0",

        "potencia_nominal_kw": 8.0,
        "eficiencia_europea_pct": 97.8,

        "potencia_fv_max_wp": 12000.0,
        "limite_pv_tipo": "maximo",

        "max_tension_entrada_v": 1000.0,

        "mppt_min_v": 80.0,
        "mppt_max_v": 800.0,

        "mppt_nominal_min_v": 224.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 2,

                "corriente_max_a": 25.0,
                "isc_max_a": 40.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },
        ],

        "hibrido": True,
    },


    {
        "id": "FRONIUS-SYMO-GEN24-PLUS-10",

        "fabricante": "Fronius",
        "familia": "Symo GEN24 Plus",
        "modelo": "Symo GEN24 Plus 10.0",

        "potencia_nominal_kw": 10.0,
        "eficiencia_europea_pct": 97.9,

        "potencia_fv_max_wp": 15000.0,
        "limite_pv_tipo": "maximo",

        "max_tension_entrada_v": 1000.0,

        "mppt_min_v": 80.0,
        "mppt_max_v": 800.0,

        "mppt_nominal_min_v": 278.0,

        "numero_mppt": 2,

        "mppts": [

            {
                "id": "MPPT1",
                "entradas": 2,

                "corriente_max_a": 25.0,
                "isc_max_a": 40.0,
            },

            {
                "id": "MPPT2",
                "entradas": 1,

                "corriente_max_a": 12.5,
                "isc_max_a": 20.0,
            },
        ],

        "hibrido": True,
    },
]


# ==============================================================
# OBTENER TODOS
# ==============================================================

def obtener_inversores():

    return deepcopy(
        INVERSORES
    )


# ==============================================================
# OBTENER POR ID
# ==============================================================

def obtener_inversor_por_id(
    inversor_id,
):

    for inversor in INVERSORES:

        if inversor["id"] == inversor_id:

            return deepcopy(
                inversor
            )

    return None
