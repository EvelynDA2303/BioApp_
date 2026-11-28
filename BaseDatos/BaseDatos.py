import io, sqlite3, hashlib, hmac, secrets, json, zlib
from contextlib import closing
from datetime import datetime
import numpy as np


class BaseDatos:
    def __init__(self, ruta):
        self.ruta = ruta
        with closing(sqlite3.connect(ruta)) as db, db:
            db.executescript('''CREATE TABLE IF NOT EXISTS usuarios(id INTEGER PRIMARY KEY,nombre TEXT UNIQUE,rol TEXT,sal TEXT,clave TEXT);
            CREATE TABLE IF NOT EXISTS ingresos(id INTEGER PRIMARY KEY,usuario INTEGER,fecha TEXT);
            CREATE TABLE IF NOT EXISTS archivos(id INTEGER PRIMARY KEY,usuario INTEGER,tipo TEXT,meta TEXT,datos BLOB);
            CREATE TABLE IF NOT EXISTS imagenes(id INTEGER PRIMARY KEY,usuario INTEGER,fecha TEXT,nombre TEXT,paciente TEXT,modalidad TEXT,
                filas INTEGER,columnas INTEGER,cortes INTEGER,voxel_alto REAL,voxel_largo REAL,voxel_ancho REAL,
                forma TEXT,huella TEXT,meta TEXT,matriz BLOB);''')
            for nombre, rol in [('imagenes','imagenes'),('senales','senales')]:
                sal=secrets.token_hex(16)
                db.execute('INSERT OR IGNORE INTO usuarios(nombre,rol,sal,clave) VALUES(?,?,?,?)',(nombre,rol,sal,self.hashClave('Bio12345',sal)))

    def hashClave(self, clave, sal):
        return hashlib.pbkdf2_hmac('sha256',clave.encode(),bytes.fromhex(sal),200000).hex()

    def ingresar(self,nombre,clave):
        with closing(sqlite3.connect(self.ruta)) as db, db:
            fila=db.execute('SELECT * FROM usuarios WHERE nombre=?',(nombre,)).fetchone()
            if not fila or not hmac.compare_digest(fila[4],self.hashClave(clave,fila[3])): raise ValueError('Credenciales incorrectas')
            fecha=datetime.now().isoformat(sep=' ',timespec='seconds')
            db.execute('INSERT INTO ingresos(usuario,fecha) VALUES(?,?)',(fila[0],fecha))
            return fila[0],fila[1],fila[2],fecha

    # ---------------- imágenes (un registro por serie cargada) ----------------
    def __empaquetar(self, matriz):
        """Guarda la matriz comprimida; si son enteros que caben en int16 se baja el tipo sin perder datos."""
        matriz = np.asarray(matriz)
        if matriz.dtype.kind == 'f' and np.array_equal(matriz, np.round(matriz)) and matriz.min() >= -32768 and matriz.max() <= 32767:
            matriz = matriz.astype(np.int16)
        b = io.BytesIO(); np.save(b, matriz, allow_pickle=False)
        return zlib.compress(b.getvalue(), 1)

    def guardarImagen(self, usuario, info, matriz):
        """Inserta un registro con los datos del dataset y la matriz de píxeles.

        info es el diccionario de SerieDicom.verInformacion(). Si el mismo usuario ya guardó
        exactamente la misma matriz no se duplica: se devuelve (id_existente, False)."""
        matriz = np.ascontiguousarray(matriz)
        huella = hashlib.sha256(matriz.tobytes() + str(matriz.shape).encode()).hexdigest()
        with closing(sqlite3.connect(self.ruta)) as db, db:
            previo = db.execute('SELECT id FROM imagenes WHERE usuario=? AND huella=?', (usuario, huella)).fetchone()
            if previo:
                return previo[0], False
            fecha = datetime.now().isoformat(sep=' ', timespec='seconds')
            nuevo = db.execute('INSERT INTO imagenes(usuario,fecha,nombre,paciente,modalidad,filas,columnas,cortes,voxel_alto,voxel_largo,voxel_ancho,forma,huella,meta,matriz) '
                               'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                               (usuario, fecha, str(info.get('Nombre', '')), str(info.get('Paciente', '')), str(info.get('Modalidad', '')),
                                int(info.get('Filas', 0)), int(info.get('Columnas', 0)), int(info.get('Cortes adquiridos', matriz.shape[0])),
                                float(info.get('Voxel alto (mm)', 0)), float(info.get('Voxel largo (mm)', 0)), float(info.get('Voxel ancho (mm)', 0)),
                                json.dumps(list(matriz.shape)), huella, json.dumps(info, default=str), self.__empaquetar(matriz)))
            return nuevo.lastrowid, True

    def verImagenes(self, usuario):
        """Lista (id, fecha, nombre, paciente, modalidad, filas, columnas, cortes) sin cargar las matrices."""
        with closing(sqlite3.connect(self.ruta)) as db:
            return db.execute('SELECT id,fecha,nombre,paciente,modalidad,filas,columnas,cortes FROM imagenes WHERE usuario=? ORDER BY id', (usuario,)).fetchall()

    def recuperarMatriz(self, usuario, identificador):
        with closing(sqlite3.connect(self.ruta)) as db:
            fila = db.execute('SELECT matriz FROM imagenes WHERE usuario=? AND id=?', (usuario, identificador)).fetchone()
        if fila is None:
            raise ValueError('Registro no disponible')
        return np.load(io.BytesIO(zlib.decompress(fila[0])), allow_pickle=False)

    # ---------------- archivos genéricos ----------------
    def guardar(self,usuario,tipo,meta,matriz):
        b=io.BytesIO(); np.save(b,matriz,allow_pickle=False)
        with closing(sqlite3.connect(self.ruta)) as db, db:
            db.execute('INSERT INTO archivos(usuario,tipo,meta,datos) VALUES(?,?,?,?)',(usuario,tipo,json.dumps(meta,default=str),b.getvalue()))

    # Se almacenan las tablas por usuario, sin ejecutar SQL recibido de la interfaz.
    def guardarTabla(self, usuario, tabla):
        with closing(sqlite3.connect(self.ruta)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS tablas(id INTEGER PRIMARY KEY, usuario INTEGER, datos TEXT)')
            return db.execute('INSERT INTO tablas(usuario,datos) VALUES(?,?)', (usuario, tabla.to_json(orient='table', force_ascii=False))).lastrowid

    def verTablas(self, usuario):
        with closing(sqlite3.connect(self.ruta)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS tablas(id INTEGER PRIMARY KEY, usuario INTEGER, datos TEXT)')
            return [r[0] for r in db.execute('SELECT id FROM tablas WHERE usuario=?', (usuario,))]

    def recuperarTabla(self, usuario, identificador):
        import pandas as pd
        with closing(sqlite3.connect(self.ruta)) as db:
            fila = db.execute('SELECT datos FROM tablas WHERE usuario=? AND id=?', (usuario, identificador)).fetchone()
        if fila is None:
            raise ValueError('Tabla no disponible')
        return pd.read_json(io.StringIO(fila[0]), orient='table')
