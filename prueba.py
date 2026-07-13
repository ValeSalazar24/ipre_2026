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

from database import buscar_candidato
from database import obtener_candidato
from funciones_sn import graficar_forcedlc

photpipe = "1.68_2121" # Este tiene que ser el photpipe_id
candidato = obtener_candidato(photpipe)
# Index(['id', 'photpipe_id', 'ccd', 'categoria', 'ra', 'dec', 'url', 'dosc_id',
#       'nearest_type', 'nearest_offset', 'nearest_filter', 'ned_source'],
#      dtype='str')
print(candidato.index)

graficar_forcedlc(candidato) 