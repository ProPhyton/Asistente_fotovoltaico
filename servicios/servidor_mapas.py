# SERVIDOR LOCAL DEL MAPA
# Permite atender el contenido del mapa en segundo plano sin detener la interfaz principal.

import threading
import urllib.parse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from config import SERVER_PORT

# Almacenamos lo que hace el usuario en la app (objetivo) y lo que hace en el mapa (clic)
datos_mapa = {"lat": "", "lon": "", "lat_objetivo": "", "lon_objetivo": ""}

class MapHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        
        # El mapa pregunta si hay nuevas coordenadas desde la app
        if parsed.path == "/estado":
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            respuesta = {"lat": datos_mapa["lat_objetivo"], "lon": datos_mapa["lon_objetivo"]}
            self.wfile.write(json.dumps(respuesta).encode())
            return
                
        # El mapa envía coordenadas cuando el usuario hace clic
        if 'lat' in query and 'lon' in query:
            datos_mapa["lat"] = query['lat'][0][:8]
            datos_mapa["lon"] = query['lon'][0][:8]
            
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b"OK")

def arrancar_en_segundo_plano():
    def iniciar_servidor():
        try:
            server = HTTPServer(('127.0.0.1', SERVER_PORT), MapHandler)
            server.serve_forever()
        except Exception:
            pass
    threading.Thread(target=iniciar_servidor, daemon=True).start()
