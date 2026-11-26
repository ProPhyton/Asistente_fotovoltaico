# TARIFA DE REFERENCIA
# Guarda precios y condiciones utilizados por el cálculo económico.
# Son valores de referencia del código; mostrar el enlace oficial no actualiza automáticamente los precios.

# Tarifas de referencia para el balance económico.
# Los valores se fijan en código; la interfaz solo los muestra como referencia.

OCTOPUS_SOLAR = {
    "id": "octopus_solar",
    "comercializadora": "Octopus Energy",
    "nombre": "Octopus Solar",

    # Precio de compra de energía.
    "precio_p1_eur_kwh": 0.254,
    "precio_p2_eur_kwh": 0.187,
    "precio_p3_eur_kwh": 0.156,

    # Compensación de excedentes.
    "precio_excedente_eur_kwh": 0.035,

    # Solar Wallet.
    "solar_wallet": True,
    "limite_wallet_kwh_mes": 1000.0,

    # Condición especial al contratar la instalación con Octopus.
    "precio_excedente_instalacion_octopus_eur_kwh": 0.07,

    # Información de referencia.
    "fecha_referencia": "2026-11-12",
    # Energía y excedentes contrastados en la web oficial mediante navegador.
    # Esta verificación de precios no implica revisar todas las condiciones de Wallet.
    "precios_verificados": True,
    "fecha_intento_verificacion": "2026-11-12",
    "fecha_verificacion": "2026-11-12",
    "metodo_verificacion": "Web oficial; selector Con impuestos desactivado",
    "fuente": "https://octopusenergy.es/precios/tarifa-solar",
    "fuente_wallet": (
        "https://octopusenergy.es/blog/"
        "nuevas-condiciones-excedentes-solares"
    ),
    "fuente_condiciones": "https://octopusenergy.es/documents/T%26C_v2025_05.pdf",
    "base_fiscal": (
        "Precios publicados con selector Con impuestos desactivado; "
        "no incluyen IVA/IGIC"
    ),
    "editable": False,
}

# Cambiar la tarifa invalida los análisis económicos guardados en los pasos 4 y 5.
VERSION_TARIFA = "octopus_solar_2026_11_12"
