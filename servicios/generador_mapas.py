# APERTURA DEL MAPA DE ESTUDIO
# Prepara el acceso al mapa utilizando los datos de la ubicación.

import folium
import os
from config import SERVER_PORT

def abrir_mapa_estudio(lat=None, lon=None):
    lat_i = float(lat) if lat not in [None, ""] else 40.4167
    lon_i = float(lon) if lon not in [None, ""] else -3.7032
    
    zoom = 14 if (lat not in [None, ""] and lon not in [None, ""]) else 6
    mapa = folium.Map(location=[lat_i, lon_i], zoom_start=zoom, max_zoom=22)
    
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri World Imagery', name='Satélite', overlay=False, max_native_zoom=19, max_zoom=22
    ).add_to(mapa)

    if lat not in [None, ""] and lon not in [None, ""]:
        folium.Marker(
            location=[lat_i, lon_i],
            popup=f"Coordenadas:<br>Lat: {lat_i}<br>Lon: {lon_i}",
            icon=folium.Icon(color="red", icon="info-sign")
        ).add_to(mapa)

    script_js = """
    <script>
        document.addEventListener('DOMContentLoaded', function() {
            setTimeout(function() {
                for (let key in window) {
                    if (key.startsWith('map_') && window[key] instanceof L.Map) {
                        var mapa = window[key];
                        mapa.flyTo(mapa.getCenter(), 19, {animate: true, duration: 1.5});
                        
                        mapa.on('click', function(e) {
                            var lat = e.latlng.lat.toFixed(5);
                            var lon = e.latlng.lng.toFixed(5);
                            
                            mapa.flyTo(e.latlng, 19, {animate: true, duration: 1.2});
                            
                            if (window.marcadorActivo) {
                                mapa.removeLayer(window.marcadorActivo);
                            }
                            window.marcadorActivo = L.marker(e.latlng).addTo(mapa)
                                .bindPopup("📍 Clic capturado<br>Lat: " + lat + "<br>Lon: " + lon)
                                .openPopup();
                                
                            fetch('http://127.0.0.1:PUERTO_LOCAL/?lat=' + lat + '&lon=' + lon);
                        });
                    }
                }
            }, 500);
        });
    </script>
    """.replace("PUERTO_LOCAL", str(SERVER_PORT))

    mapa.get_root().html.add_child(folium.Element(script_js))
    ruta = os.path.abspath("mapa_estudio.html")
    mapa.save(ruta)
