import os
from PyQt5 import uic
from PyQt5.QtWidgets import QMainWindow, QWidget, QDialog
import Recursos.bioapp_rc
from Vista.Renderizado import Renderizado

# Cada clase carga el diseño original elaborado por el grupo en Qt Designer (archivos .ui).
CARPETA = os.path.dirname(__file__)


class VentanaBienvenida(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, "bienvenida.ui"), self)


class VentanaLogin(QWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, "login.ui"), self)


class VentanaMenu(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, 'menurol.ui'), self)


class VentanaDatos(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, 'datos_dicom.ui'), self)


class VentanaProcesamiento(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, 'procesamiento.ui'), self)


class VentanaCSV(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, 'analisis_csv.ui'), self)


class VentanaMAT(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, 'analisis_mat.ui'), self)


class Ventana3D(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(CARPETA, 'reconstruccion_3d.ui'), self)

    def prepararRender(self, volumen, voxel, formaOriginal):
        self.renderizado = Renderizado(self.frameModelo3D, volumen, voxel)
        self.lblTamanoVolumen.setText(f"Matriz original: {formaOriginal}\nMatriz escalada: {volumen.shape}")

    def generarRender(self):
        self.renderizado.generar(self.cmbTipoVisualizacion.currentText(), self.cmbCalidad.currentIndex(), self.sldOpacidad.value()/100)

    def cambiarOpacidad(self):
        self.renderizado.opacidad(self.sldOpacidad.value()/100)

    def cerrarRender(self):
        if hasattr(self, 'renderizado'):
            self.renderizado.cerrar()
