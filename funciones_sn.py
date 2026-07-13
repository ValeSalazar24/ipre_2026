import matplotlib.pyplot as plt
import pandas as pd
from bs4 import BeautifulSoup
import requests
import re
from urllib.parse import urljoin
import numpy as np
from io import StringIO
import time
import sqlite3
from tqdm import tqdm
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import FormatStrFormatter
from matplotlib.colors import to_rgba
from statsmodels.nonparametric.smoothers_lowess import lowess
import os
import requests
from urllib.parse import urljoin



patron = r"(.+?)\s+(\d{2}:\d{2}:\d+\.\d+)\s+([+-]\d{2}:\d{2}:\d+\.\d+)"

# Paso 1: Abrir el archivo HTML y leer su contenido
def leer_ccd(numero_ccd):
    datos = []
    url = f"http://rubin.astro.puc.cl:3672/dosc/Shallow24A/3672/ccd{numero_ccd}.html"
    respuesta = requests.get(url)

    if respuesta.status_code != 200: #la 200 es la buena

        return None
    
    soup = BeautifulSoup(respuesta.text, "html.parser")

    # Codigo para extraer datos

    columnas = soup.find_all("div", class_ = "column")
    
    candidatos_tot = len(columnas)

    for candidato in tqdm(columnas, desc=f"Leyendo CCD {numero_ccd}"):
        # Estos son todos los candidatos del mismo ccd.
        texto = candidato.find("div", class_="text-overlay").get_text(" ", strip=True) 
        m = re.search(patron, texto)
        links = candidato.find_all("a")

        
        if m:
            nombre = m.group(1)
            typesn = None
            ra = m.group(2)
            dec = m.group(3) 
            links = candidato.find_all("a")
            dosc_id = f"{numero_ccd:02d}_{ra.replace(':','')}{dec.replace(':','')}"
            url_candidato = None
            m_peak = 0

            # Para encontrar el url del candidato
            for link in links:
                href = link.get("href")

                if href and "index.html" in href:
                    url_candidato = urljoin(url, href)
                    break
            print("URL candidato:", url_candidato)
            url_ned = obtener_NED_nearest_source(candidato) 
            ned_source =  None #leer_NED_source(url_candidato)
            
            
            nearest_type, nearest_offset, nearest_filter = obtener_tipo_nearest(candidato)
            
            m2 = re.search(r"(.+?)\s*\((.+)\)", nombre)
            if m2:
                nombre = m2.group(1).strip()
                typesn = m2.group(2).strip()
            

            datos.append({
                "photpipe_id": nombre,
                "ccd": numero_ccd,
                "ra": ra,
                "dec": dec,
                "dosc_id": dosc_id,
                "typesn": typesn,
                "m_peak": m_peak,

                "nearest_source": nearest_type,
                "sep": '-',

                "ned_nearest": "",
                "ned_sep": "",
                "ned_type": "",
                "ned_z": "",

                "z_snpy": "",
                "peak_mjd": '-',
                "peak_bands": '-',
                "rad": '-',
                "host_magnitudes": '-',
                "comments": "",

                "url": url_candidato,
                "url_ned": url_ned
            })



    return pd.DataFrame(datos)

def leer_forcedlc(ruta_forcedlc):

    df = pd.read_csv(
        ruta_forcedlc,
        sep=r"\s+",
        comment="#",
        names=[
            "MJD",
            "dateobs",
            "photcode",
            "filt",
            "flux_c",
            "dflux_c",
            "type",
            "chisqr",
            "ZPTMAG_c",
            "m",
            "dm",
            "ra",
            "dec",
            "cmpfile",
            "tmpl"
        ],
        engine="python"
    )

    return df


def obtener_forcedlc(url_candidato, photpipe_id):
    """"
    Esta funcion lo que hace es encontrar la url al forcedlc. Solo eso. 
    No extrae ningún tipo de informacion o data más que eso.
    """
    respuesta = requests.get(url_candidato)
    if respuesta.status_code != 200:
        print("No pude entrar al candidato")
        return None
    
    # Extraer numero del ID
    candidato_id = photpipe_id.split("_")[-1] 
    
    soup = BeautifulSoup(respuesta.text, "html.parser")

    enlaces = soup.find_all("a")
    
    for enlace in enlaces:
        href = enlace.get("href")
        if href and f"cand{candidato_id}.forced.difflc.txt" in href:
            return href
    
    return None



def descargar_forcedlc(url_candidato, photpipe_id, carpeta="forcedlc"):
    """
    Descarga el archivo forcedlc de un candidato y lo guarda en disco.

    Parameters
    ----------
    url_candidato : str
        URL de la página del candidato.
    photpipe_id : str
        Nombre del candidato.
    carpeta : str
        Carpeta donde guardar los archivos.
    """

    # Crear carpeta si no existe
    os.makedirs(carpeta, exist_ok=True)

    # Buscar el enlace al forcedlc
    href = obtener_forcedlc(url_candidato, photpipe_id)

    if href is None:
        print(f"No se encontró forcedlc para {photpipe_id}")
        return None

    # URL completa
    url_forcedlc = urljoin(url_candidato, href)

    # Nombre del archivo
    ruta = os.path.join(
        carpeta,
        f"{photpipe_id}.forcedlc"
    )

    # Si ya existe no lo descargamos nuevamente
    if os.path.exists(ruta):
        return ruta

    # Descargar
    respuesta = requests.get(url_forcedlc)

    if respuesta.status_code != 200:
        print(f"Error descargando {photpipe_id}")
        return None

    with open(ruta, "wb") as f:
        f.write(respuesta.content)

    return ruta
def graficar_forcedlc(candidato):
    
    colores = {
        "g": "blue",
        "r": "green",
        "i": "red",
        "z": "magenta"
    }

    marcadores = {
        "g": "D",
        "r": "o",
        "i": "s",
        "z": "^"
    }


    # ----------------------------
    # Obtener forced light curve
    # ----------------------------

    photpipe_id = candidato["photpipe_id"]

    ruta_forcedlc = os.path.join(
        "forcedlc",
        f"{photpipe_id}.forcedlc"
    )

    if not os.path.exists(ruta_forcedlc):
        print(f"No existe {ruta_forcedlc}")
        return

    df = leer_forcedlc(ruta_forcedlc)

    # ----------------------------
    # Preparar datos
    # ----------------------------
    limite_error = 0.15
    df["m"] = pd.to_numeric(df["m"], errors="coerce")
    df["dm"] = pd.to_numeric(df["dm"], errors="coerce")

    df["m_calculada"] = (
        df["ZPTMAG_c"] - 2.5*np.log10(df["flux_c"])
    )

    df["mag_final"] = df["m"]

    df.loc[
        df["mag_final"].isna(),
        "mag_final"
    ] = df.loc[
        df["mag_final"].isna(),
        "m_calculada"
    ]


    # solo magnitudes con error
    df_mag = df.dropna(subset=["m", "dm"])
    df["flux_norm"] = df["flux_c"] / np.nanmax(np.abs(df["flux_c"]))
    peak_mjd, peak_mag, peak_filtro = encontrar_peak_magnitud(df)

    # ----------------------------
    # Crear figura
    # ----------------------------

    fig, axes = plt.subplots(
    2,
    1,
    figsize=(4.2, 5.2),
    sharex=True,
    gridspec_kw={
        "height_ratios":[1,1],
        "hspace":0.01
    }
)

    # ----------------------------
    # Magnitud
    # ----------------------------

    for banda, color in colores.items():

        datos = df_mag[df_mag["filt"] == banda]
        datos_buenos = datos[datos["dm"] < limite_error]
        datos_malos = datos[datos["dm"] >= limite_error]


        axes[0].errorbar(
            datos_malos["MJD"],
            datos_malos["mag_final"],
            yerr=datos_malos["dm"],
            fmt=marcadores[banda],
            markersize=4,
            markerfacecolor="none",
            markeredgecolor=color,
            color=color,
            ecolor=to_rgba(color, 0.25)
        )

        axes[0].errorbar(
            datos_buenos["MJD"],
            datos_buenos["mag_final"],
            yerr=datos_buenos["dm"],
            fmt=marcadores[banda],
            markersize=4,
            markerfacecolor=color,      # <-- relleno
            markeredgecolor='black',
            color=color,
            ecolor=to_rgba(color, 0.25)
        )



    axes[0].invert_yaxis()
    axes[0].set_ylabel("Magnitude")
    # Números del eje Y cada 1 magnitud
    axes[0].xaxis.set_major_locator(MultipleLocator(50))
    axes[0].xaxis.set_minor_locator(MultipleLocator(10))
    axes[0].yaxis.set_major_locator(MultipleLocator(1))
    axes[0].yaxis.set_minor_locator(MultipleLocator(0.2))
    
    #axes[0].set_ylim(25.5,)
    
    
    axes[0].grid(which="major", color="0.85", linewidth=0.8)
    axes[0].grid(
            which="minor",
            color="0.90",
            linewidth=0.5,
            alpha=0.6
            )
    axes[0].scatter(
        peak_mjd,
        peak_mag,
        marker="*",
        s=150,
        color="black",
        label= f"Peak = {peak_mag}"
                    )
    ymin = df_mag["mag_final"].max() + 0.2
    ymax = df_mag["mag_final"].min() - 0.2

    axes[0].set_ylim(ymin, ymax)
    
    axes[0].legend(
        fontsize=6,
        frameon=False,
        handlelength=1,
        borderpad=0.2
    )
    axes[0].tick_params(
    labelbottom=False
        )


    # ----------------------------
    # Flux
    # ----------------------------

    for banda, color in colores.items():

        datos = df[df["filt"] == banda]

        axes[1].plot(
            datos["MJD"],
            datos["flux_norm"],
            linestyle="None",
            marker=marcadores[banda],
            markersize=4,
            markerfacecolor="none",
            markeredgecolor=color,
            color=color,
            label=banda,
            alpha=0.25
        )

    # ----------------------------
    # Dibujar una única curva LOWESS
    # ----------------------------

    datos = df.sort_values("MJD")

    suave = lowess(
        datos["flux_norm"],
        datos["MJD"],
        frac=0.2
    )

    axes[1].plot(
        suave[:,0],
        suave[:,1],
        color="0.35",
        linewidth=2,
        zorder=1
    )

    # Líneas verticales cada 10 MJD
    axes[1].xaxis.set_minor_locator(
        MultipleLocator(10)
    )


    axes[1].xaxis.set_major_locator(MultipleLocator(50))
    axes[1].xaxis.set_minor_locator(MultipleLocator(10))


    axes[1].set_xlabel("MJD")
    axes[1].set_ylabel("Flux")
    # Sólo las verticales mayores
    axes[1].grid(which="major", axis="x", color="0.85")

    # Verticales cada 10 días
    axes[1].grid(
        which="minor",
        axis="x",
        color="0.85",
        linewidth=0.5,
        alpha=0.35
    )

    axes[1].axhline(
        y=0,
        color="gray",
        linewidth=2,
        linestyle=":"
    )
    axes[1].tick_params(
    left=True,
    labelleft=False
)
    
    
    
    return (fig, peak_mag) # Al llamar a la funcion noabrira una ventana independiente.


def obtener_dosc_id(candidato):
    
    ccd = int(candidato["CCD"])
    
    ra = candidato["ra"].replace(":", "")
    dec = candidato["dec"].replace(":", "")
    
    dosc_id = f"{ccd:02d}_{ra}{dec}"
    
    return dosc_id

def encontrar_peak_magnitud(df):
    
    # Solo datos con magnitud válida
    datos = df.dropna(subset=["mag_final"])

    # encontrar índice de menor magnitud
    idx_peak = datos["mag_final"].idxmin()

    peak_mjd = datos.loc[idx_peak, "MJD"]
    peak_mag = datos.loc[idx_peak, "mag_final"]
    peak_filtro = datos.loc[idx_peak, "filt"]

    return peak_mjd, peak_mag, peak_filtro

def obtener_tipo_nearest(candidato):

    texto = candidato.get_text(" ", strip=True)

    patron = r"([griz])=([\d.]+)\"\s+\((Star|Gal)\)"

    matches = re.findall(patron, texto)

    if matches:

        offsets = []

        for filtro, offset, tipo in matches:
            offsets.append({
                "filtro": filtro,
                "offset": float(offset),
                "tipo": tipo
            })

        # buscar el menor offset
        minimo = min(offsets, key=lambda x: x["offset"])

        return minimo["tipo"], minimo["offset"], minimo["filtro"]

    return None, None, None

from urllib.parse import urljoin, urldefrag

def obtener_NED_nearest_source(candidato):

    links = candidato.find_all("a")

    for link in links:
        href = link.get("href")

        if href and "ned.ipac.caltech.edu" in href:
            return href

    return None

def leer_NED_source(url_ned):

    respuesta = requests.get(url_ned)

    soup = BeautifulSoup(respuesta.text, "html.parser")

    tablas = pd.read_html(StringIO(respuesta.text))


def guardar_candidatos_sqlite(db_name,df):

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    agregados = 0
    duplicados = 0

    for _, fila in tqdm(
        df.iterrows(),
        total=len(df),
        desc="Guardando candidatos"
    ):

        cursor.execute("""
                INSERT INTO candidates
                (
                photpipe_id,
                ccd,
                

                ra,
                dec,
                dosc_id,
                typesn,

                m_peak,

                nearest_source,

                sep,
                ned_nearest_source,
                ned_sep,
                ned_type,
                ned_z,
                

                z_snpy,

                peak_mjd,
                peak_bands,

                rad,
                host_magnitudes,

                comments,

                url,
                url_ned
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                       
                ON CONFLICT(photpipe_id) DO UPDATE SET
                    ned_nearest_source = excluded.ned_nearest_source
                """,
                (
                fila["photpipe_id"],
                fila["ccd"],

                fila["ra"],
                fila["dec"],
                fila["dosc_id"],
                fila["typesn"],

                fila.get("m_peak"),

                fila.get("nearest_source"),
                fila.get("sep"),
                fila.get("ned_nearest_source"),
                fila.get("ned_sep"),
                fila.get("ned_type"),
                fila.get("ned_z"),              
                

                fila.get("z_snpy"),

                fila.get("peak_mjd"),
                fila.get("peak_bands"),

                fila.get("rad"),
                fila.get("host_magnitudes"),

                fila.get("comments"),

                fila.get("url"),
                fila.get("url_ned"),
                ))


        if cursor.rowcount == 1:
            agregados += 1
        else:
            duplicados += 1


    conn.commit()
    conn.close()


    return {
        "agregados": agregados,
        "duplicados": duplicados
    }