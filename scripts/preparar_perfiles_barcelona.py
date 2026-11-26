"""Referencia doméstica 2019–2022 de Barcelona–Datadis, con franjas de 6 horas.

Descarga únicamente datos públicos; la aplicación utiliza el JSON compacto.
Normaliza cada año antes de promediar para darles igual peso.
"""
import calendar
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SOURCE = 'https://github.com/datosgobes/Laboratorio-de-Datos/tree/main/Visualizaciones/An%C3%A1lisis_predictivo_consumo_BCN/Datos_origen'
RAW = 'https://raw.githubusercontent.com/datosgobes/Laboratorio-de-Datos/main/Visualizaciones/An%C3%A1lisis_predictivo_consumo_BCN/Datos_origen'


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', str(texto)) if unicodedata.category(c) != 'Mn').lower()


def preparar():
    # La copia estatal publica cuatro CSV originales descargables; el portal
    # municipal puede fallar y no se necesita durante la ejecución de la app.
    def leer(year):
        session = requests.Session()
        session.mount('https://', HTTPAdapter(max_retries=Retry(total=5, backoff_factor=1, status_forcelist=[429,502,503,504])))
        url = f'{RAW}/{year}_consumo_BCN.csv'
        response = session.get(url, timeout=120)
        response.raise_for_status()
        frame = pd.read_csv(io.BytesIO(response.content))
        sectores = {s: normalizar(s) for s in frame.Sector_Economic.unique()}
        nombres = [s for s, n in sectores.items() if 'dom' in n or 'residenc' in n]
        if len(nombres) != 1:
            raise ValueError(f'Sector doméstico ambiguo: {sectores}')
        frame = frame[frame.Sector_Economic == nombres[0]].copy()
        frame['franja'] = frame.Tram_Horari.map(lambda s: int(re.search(r'(\d{2}):', s).group(1)) // 6 if re.search(r'(\d{2}):', s) else -1)
        sin_franja = float(frame.loc[frame.franja == -1, 'Valor'].sum())
        frame = frame[frame.franja >= 0]
        if frame.duplicated(['Data','Codi_Postal','franja']).any():
            raise ValueError(f'Filas duplicadas: {year}')
        frame['fecha'] = pd.to_datetime(frame.Data)
        frame['Valor'] = pd.to_numeric(frame.Valor, errors='raise')
        if frame.Valor.isna().any() or (frame.Valor < 0).any():
            raise ValueError(f'Valores inválidos: {year}')
        diario = frame.groupby(['fecha','franja']).Valor.sum().unstack('franja')
        fechas = pd.date_range(f'{year}-01-01', f'{year+1}-01-01', freq='D', inclusive='left')
        if not diario.index.equals(fechas) or list(diario.columns) != [0,1,2,3] or diario.isna().any().any():
            raise ValueError(f'Año incompleto: {year}')
        total = float(diario.sum().sum())
        if total <= 0:
            raise ValueError(f'Consumo nulo: {year}')
        # Pesos relativos: no se equiparan los valores municipales a kWh de una vivienda.
        normalizado = diario / total
        matriz = []
        for month in range(1,13):
            matriz.append([normalizado[(fechas.month==month) & ((fechas.dayofweek>=5)==bool(weekend))].mean().tolist() for weekend in (0,1)])
        informe = {'year':year,'days':len(fechas),'postal_codes':int(frame.Codi_Postal.nunique()),'sector':nombres[0], 'rows':len(frame),'url':url,'sha256':hashlib.sha256(response.content).hexdigest(),'unclassified_fraction':sin_franja/(total+sin_franja)}
        print(year, informe, flush=True)
        return matriz, informe
    with ThreadPoolExecutor(max_workers=2) as executor:
        datos = list(executor.map(leer, range(2019,2023)))
    pesos = [[[sum(d[0][m][w][b] for d in datos)/len(datos) for b in range(4)] for w in range(2)] for m in range(12)]
    result = {'schema':1,'model':'barcelona_datadis_2019_2022_v1','source':SOURCE,'years':list(range(2019,2023)), 'publisher':'Ajuntament de Barcelona / Datadis; copia en datos.gob.es','license':'CC-BY-4.0','source_resolution_hours':6,'weights_month_weekend_band':pesos,'validation':[d[1] for d in datos], 'method':'Sector residencial; suma por fecha y franja de todos los códigos postales disponibles; cada año se normaliza por su total; promedio con igual peso por año, por mes, laborable/fin de semana y franja de seis horas. Se excluye No consta. Incluye 2020–2021; no representa un escenario sin pandemia.'}
    output=Path(__file__).resolve().parents[1]/'datos'/'perfiles_barcelona.json'
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    # El resumen CSV permite inspeccionar los mismos pesos que usa la app.
    resumen=output.with_name('perfiles_barcelona_resumen_2019_2022.csv')
    with resumen.open('w', encoding='utf-8', newline='') as archivo:
        filas=csv.writer(archivo)
        filas.writerow(['mes','tipo_dia','franja','peso_normalizado','periodo','fuente'])
        for mes, pareja in enumerate(pesos, 1):
            for fin_semana, franjas in enumerate(pareja):
                for indice, peso in enumerate(franjas):
                    filas.writerow([mes,'fin_de_semana' if fin_semana else 'laborable',f'{indice*6:02d}:00-{(indice+1)*6:02d}:00',peso,'2019-2022','Barcelona-Datadis'])
    print('Generado',output,flush=True)


if __name__ == '__main__':
    preparar()
