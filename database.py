import pandas as pd
import sqlite3

"""
Este codigo está centrado en funciones de consulta a la base de datos (e.g, conectar con la base de datos, 
buscar candidatos por nombre o guardar un candidato )
"""


def conectar_db(db_name):
    """
    Abre conexion con base de datos
    """

    return sqlite3.connect(db_name)

def buscar_candidato(db_name, photpipe_id):
    conn = conectar_db(db_name)
    consulta = """
    SELECT *
    FROM candidates
    WHERE photpipe_id = ? 
    """
    print(photpipe_id)
    # En esa query, en photpipe_id = ? Ese ? es un parámetro de SQLite
    df = pd.read_sql_query(
        consulta, conn, params = (photpipe_id,)
    )
    conn.close()
    print(df)
    return df

def obtener_candidato(db_name, photpipe_id):
    df = buscar_candidato(db_name,photpipe_id)
    if df.empty == True:
        return None
    return df.iloc[0]

def obtener_todos(db_name):
    """
    Usarlo asi idealmente:
            df = obtener_todos()
            print(df.head())
    """
    conn = conectar_db(db_name)
    df = pd.read_sql_query(
        "SELECT * FROM candidates",
        conn
    )
    conn.close()
    return df

def buscar_por_ccd(db_name, ccd):
    #ccd input es un int
    conn = conectar_db(db_name)
    consulta = """
    SELECT *
    FROM candidates
    WHERE ccd = ?
    ORDER BY photpipe_id
    """
    df = pd.read_sql_query(consulta, conn, params=(ccd,))
    conn.close()
    return df

def buscar_por_categoria(db_name, typesn):
    conn = conectar_db(db_name)
    consulta = """
    SELECT *
    FROM candidates
    WHERE typesn = ?
    ORDER BY photpipe_id
    """
    df = pd.read_sql_query(consulta, conn, params=(typesn,))
    conn.close()
    return df

def contar_candidatos(db_name):
    conn = conectar_db(db_name)
    #Cursor es el objeto que habla con SQLite
    cursor = conn.cursor() # La conexion no ejecuta consultas CURSOR SÍ
    cursor.execute(
        "SELECT COUNT(*) FROM candidates"
    )
    total = cursor.fetchone()[0]
    conn.close()
    return total

def obtener_ccds(db_name):
    """
    Para ver que ccds estan agregados
    """

    conn = conectar_db(db_name)
    consulta = """
    SELECT DISTINCT ccd
    FROM candidates
    ORDER BY ccd
    """
    df = pd.read_sql_query(
        consulta,
        conn
    )
    conn.close()

    return df["ccd"].tolist()

def buscar_por_nombre(db_name, texto):
    """
    Buscar algo asi e.g buscar_por_nombre("212") ---> 1.68_2121
    """

    conn = conectar_db(db_name)

    consulta = """
    SELECT *
    FROM candidates
    WHERE photpipe_id LIKE ?
    ORDER BY photpipe_id
    """

    df = pd.read_sql_query(
        consulta,
        conn,
        params=(f"%{texto}%",)
    )

    conn.close()

    return df

def buscar_avanzado(db_name, ccd=None, typesn=None, filtro=None
):

    conn = conectar_db(db_name)

    consulta = """
    SELECT *
    FROM candidates
    WHERE 1=1
    """

    parametros = []


    if ccd:
        consulta += " AND ccd = ?"
        parametros.append(ccd)


    if typesn and typesn != "All":
        consulta += " AND typesn = ?"
        parametros.append(typesn)


    if filtro:
        consulta += " AND filt = ?"
        parametros.append(filtro)


    consulta += " ORDER BY photpipe_id"


    df = pd.read_sql_query(
        consulta,
        conn,
        params=parametros
    )

    conn.close()

    return df

def agregar_columna(db_name, nombre_columna, tipo):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"ALTER TABLE candidates ADD COLUMN {nombre_columna} {tipo}"
        )
        conn.commit()
        print(f"Columna '{nombre_columna}' agregada.")
    except sqlite3.OperationalError as e:
        print(e)

    conn.close()

import sqlite3

def actualizar_revision(
        db_name,
        photpipe_id,
        typesn,
        comments,
        m_peak
):

    conn = sqlite3.connect(db_name)

    cursor = conn.cursor()


    cursor.execute(
        """
        UPDATE candidates

        SET
            typesn = ?,
            comments = ?,
            m_peak = ?

        WHERE photpipe_id = ?

        """,
        (
            typesn,
            comments,
            m_peak,
            photpipe_id
        )
    )


    conn.commit()

    conn.close()

def eliminar_columna(db_name, nombre_columna):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"ALTER TABLE candidates DROP COLUMN {nombre_columna}"
        )
        conn.commit()
        print(f"Columna '{nombre_columna}' eliminada.")
    except sqlite3.OperationalError as e:
        print(f"Error: {e}")

    conn.close()



import sqlite3
import os



def crear_base_datos(nombre_db):

    if os.path.exists(nombre_db):
        print(f"La base {nombre_db} ya existe.")
        return


    conn = sqlite3.connect(nombre_db)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE candidates (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        photpipe_id TEXT UNIQUE,
        ccd INTEGER,

        ra TEXT,
        dec TEXT,
        dosc_id TEXT,

        typesn TEXT,

        m_peak REAL,

        nearest_source TEXT,
        sep REAL,
        ned_nearest_source TEXT,
        ned_sep REAL,
        ned_type TEXT,
        ned_z REAL,

        z_snpy REAL,

        peak_mjd REAL,
        peak_bands TEXT,

        rad REAL,
        host_magnitudes TEXT,

        comments TEXT,

        url TEXT
        url_ned TEXT
    )
    """)

    conn.commit()
    conn.close()

    print(f"Base {nombre_db} creada correctamente")
