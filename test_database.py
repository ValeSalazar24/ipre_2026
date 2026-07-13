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

from database import *
from funciones_sn import graficar_forcedlc

photpipe = "1.68_2121" # Este tiene que ser el photpipe_id
candidato = obtener_candidato(photpipe)
# Index(['id', 'photpipe_id', 'ccd', 'categoria', 'ra', 'dec', 'url', 'dosc_id',
#       'nearest_type', 'nearest_offset', 'nearest_filter', 'ned_source'],
#      dtype='str')

graficar_forcedlc(candidato) 
from database import *

print("Total candidatos:")
print(contar_candidatos())

print("\nCCD cargados:")
print(obtener_ccds())

print("\nBuscar un candidato:")
print(obtener_candidato("1.68_2121"))

print("\nBuscar CCD 1:")
print(buscar_por_ccd(1).head())

print("\nBuscar SN?:")
print(buscar_por_categoria("SN?"))

print("\nBuscar '212':")
print(buscar_por_nombre("212"))