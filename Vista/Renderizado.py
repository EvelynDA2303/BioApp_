import numpy as np
import cv2
from PyQt5.QtWidgets import QVBoxLayout


# Esta clase se encarga de presentar el volumen entregado por el modelo.
class Renderizado:
    def __init__(self, contenedor, volumen, voxel):
        import pyvista as pv
        from pyvistaqt import QtInteractor
        self.pv = pv
        self.volumen = np.asarray(volumen)
        self.voxel = tuple(float(v) for v in voxel)
        if self.volumen.ndim != 3 or min(self.volumen.shape) < 2:
            raise ValueError('Se requiere un volumen con al menos dos cortes y dos pixeles por eje')
        if not np.isfinite(self.voxel).all() or min(self.voxel) <= 0:
            raise ValueError('Espaciado no valido')
        layout = contenedor.layout()
        if layout is None:
            layout = QVBoxLayout(contenedor)
        self.plotter = QtInteractor(contenedor)
        layout.addWidget(self.plotter.interactor)
        self.plotter.set_background('#071B2E')  
        self.actor = None
        self.malla = None
        self.superficie = None
        self.tipo = None
        self.camara_inicial = None

    @staticmethod
    def _otsu(datos):
        # Umbral de Otsu: separa fondo (aire) de tejido sin elegir un valor a mano.
        hist, bordes = np.histogram(datos.ravel(), bins=256)
        p = hist / hist.sum()
        w = np.cumsum(p)
        mu = np.cumsum(p * np.arange(256))
        denom = w * (1 - w)
        denom[denom == 0] = np.nan
        sigma = (mu[-1] * w - mu) ** 2 / denom
        return float(bordes[int(np.nanargmax(sigma)) + 1])

    def generar(self, tipo, calidad, opacidad):
        # El volumen viene en orden cortes, filas, columnas.
        paso = (4, 2, 1)[calidad]
        paso = min(paso, max(1, min(self.volumen.shape) - 1))
        datos = self.volumen[::paso, ::paso, ::paso].transpose(2, 1, 0)
        datos = np.asarray(datos, dtype=np.float32)
        if not np.isfinite(datos).all():
            raise ValueError('El volumen contiene valores no finitos')
        bajo, alto = float(datos.min()), float(datos.max())
        if bajo == alto:
            raise ValueError('El volumen no presenta contraste')
        if tipo == 'Superficie' and datos.size < 20_000_000:
            from scipy.ndimage import gaussian_filter
            datos = gaussian_filter(datos, sigma=1.0)  
        dy, dx, dz = self.voxel
        malla = self.pv.ImageData(dimensions=datos.shape, spacing=(dx*paso, dy*paso, dz*paso))
        malla.point_data['Intensidad'] = datos.ravel(order='F')
        superficie = None
        if tipo == 'Superficie':
            # Umbral de Otsu: separa el cuerpo del fondo. El punto medio entre minimo y maximo solo captaba el 1 % mas brillante.
            u8 = cv2.normalize(datos[::2, ::2, ::2], None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8).reshape(-1, 1)
            t, _ = cv2.threshold(u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            superficie = malla.contour([bajo + (alto - bajo) * t / 255], scalars='Intensidad')
            if superficie.n_points == 0:
                raise ValueError('No se encontro una superficie para este umbral')
            superficie = superficie.smooth(n_iter=15)   # suaviza el escalonado de los cortes gruesos
        self.plotter.clear()
        self.plotter.set_background('#0b1a2a')
        self.actor = None
        self.malla, self.superficie, self.tipo = malla, superficie, tipo
        if superficie is not None:
         self.actor = self.plotter.add_mesh(superficie, color='lightgray', smooth_shading=True, opacity=opacidad)
        else:
         self.actor = self.plotter.add_volume(malla, scalars='Intensidad', cmap='gray', opacity=np.linspace(0, opacidad, 256), clim=(bajo, alto), show_scalar_bar=False)
        self.plotter.reset_camera()
        self.camara_inicial = self.plotter.camera_position
        self.plotter.render()

    def opacidad(self, valor):
        if self.actor is None:
            return
        if self.superficie is not None:
            self.actor.prop.opacity = valor
        else:
            bajo, alto = self.malla.get_data_range('Intensidad')
            funcion = self.actor.GetProperty().GetScalarOpacity()
            funcion.RemoveAllPoints()
            funcion.AddPoint(float(bajo), 0.0)
            funcion.AddPoint(float(alto), float(valor))
        self.plotter.render()

    def restablecer(self):
        if self.camara_inicial is None:
            return

        self.plotter.camera_position = self.camara_inicial
        self.plotter.reset_camera_clipping_range()
        self.plotter.render()

    def guardar(self, ruta):
        if self.actor is None:
            raise ValueError('Primero genere la reconstruccion')
        objeto = self.superficie if self.superficie is not None else self.malla
        objeto.save(ruta)

    def cerrar(self):
        self.plotter.close()
