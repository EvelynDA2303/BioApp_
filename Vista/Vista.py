import os
from PyQt5 import uic
from PyQt5.QtWidgets import QMainWindow, QWidget, QDialog, QVBoxLayout, QHBoxLayout
from PyQt5.QtCore import Qt
import Recursos.bioapp_rc
from PyQt5.QtWidgets import QMainWindow, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel


class VentanaBienvenida(QMainWindow):
    def __init__(self):
        super().__init__()

        ruta = os.path.join(os.path.dirname(__file__), "bienvenida.ui")
        uic.loadUi(ruta, self)



class VentanaLogin(QWidget):
    def __init__(self):
        super().__init__()

        ruta = os.path.join(os.path.dirname(__file__), "login.ui")
        uic.loadUi(ruta, self)

class VentanaMenuRol(QMainWindow):
    def __init__(self):
        super().__init__()

        ruta = os.path.join(os.path.dirname(__file__), "menurol.ui")
        uic.loadUi(ruta, self)

        self.usuarioTextoLabel.setGeometry(290, 14, 270, 20)
        self.rolTextoLabel.setGeometry(290, 38, 270, 20)
        self.ingresoTextoLabel.setGeometry(290, 62, 580, 20)

        self.idUsuarioTextoLabel = QLabel(self.headerFrame)
        self.idUsuarioTextoLabel.setGeometry(600, 14, 250, 20)
        self.idUsuarioTextoLabel.setStyleSheet(
            "color: #A9B8CA; font-size: 13px; background-color: transparent;"
        )

class VentanaDatosDICOM(QDialog):
    def __init__(self):
        super().__init__()
        ruta = os.path.join(os.path.dirname(__file__), "datos_dicom.ui")
        uic.loadUi(ruta, self)


class VentanaProcesamiento(QDialog):
    def __init__(self):
        super().__init__()
        ruta = os.path.join(os.path.dirname(__file__), "procesamiento.ui")
        uic.loadUi(ruta, self)


class VentanaReconstruccion3D(QDialog):
    def __init__(self):
        super().__init__()
        ruta = os.path.join(os.path.dirname(__file__), "reconstruccion_3d.ui")
        uic.loadUi(ruta, self)



class VentanaAnalisisCSV(QDialog):
    def __init__(self):
        super().__init__()

        ruta = os.path.join(os.path.dirname(__file__), "analisis_csv.ui")
        uic.loadUi(ruta, self)

        self.resize(1200, 800)
        self.setMinimumSize(900, 600)


        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(20, 20, 20, 20)
        layout_principal.setSpacing(15)

        self.headerFrameCSV.setFixedHeight(100)
        layout_principal.addWidget(self.headerFrameCSV)
        layout_principal.addWidget(self.contenidoAnalisisCSVFrame, 1)

        layout_contenido = QVBoxLayout(self.contenidoAnalisisCSVFrame)
        layout_contenido.setContentsMargins(15, 15, 15, 15)
        layout_contenido.addWidget(self.csvAnalisisTabWidget)


        layout_stem = QVBoxLayout(self.tabStemCSV)
        layout_stem.setContentsMargins(15, 15, 15, 15)
        self.controlesStemFrame.setFixedHeight(100)
        self.notaStemLabel.setFixedHeight(40)
        layout_stem.addWidget(self.controlesStemFrame)
        layout_stem.addWidget(self.graficaStemFrame, 1)
        layout_stem.addWidget(self.notaStemLabel)

        layout_histograma = QVBoxLayout(self.tabHistogramaCSV)
        layout_histograma.setContentsMargins(15, 15, 15, 15)
        self.controlesHistogramaFrame.setFixedHeight(100)
        self.notaHistogramaLabel.setFixedHeight(25)
        layout_histograma.addWidget(self.controlesHistogramaFrame)
        layout_histograma.addWidget(self.graficaHistogramaFrame, 1)
        layout_histograma.addWidget(self.notaHistogramaLabel)


        layout_scatter = QVBoxLayout(self.tabScatterCSV)
        layout_scatter.setContentsMargins(15, 15, 15, 15)
        self.controlesScatterFrame.setFixedHeight(150)
        self.notaScatterLabel.setFixedHeight(25)
        layout_scatter.addWidget(self.controlesScatterFrame)
        layout_scatter.addWidget(self.graficaScatterFrame, 1)
        layout_scatter.addWidget(self.notaScatterLabel)

        layout_diferencia = QVBoxLayout(self.tabDiferenciaCSV)
        layout_diferencia.setContentsMargins(15, 15, 15, 15)
        self.controlesDiferenciaFrame.setFixedHeight(150)
        self.notaDiferenciaLabel.setFixedHeight(25)
        layout_diferencia.addWidget(self.controlesDiferenciaFrame)
        layout_diferencia.addWidget(self.graficaDiferenciaFrame, 1)
        layout_diferencia.addWidget(self.notaDiferenciaLabel)

class VentanaAnalisisMAT(QDialog):
    def __init__(self):
        super().__init__()

        ruta = os.path.join(os.path.dirname(__file__), "analisis_mat.ui")
        uic.loadUi(ruta, self)

        self.resize(1200, 800)
        self.setMinimumSize(900, 600)

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(20, 20, 20, 20)
        layout_principal.setSpacing(15)

        self.headerFrameMAT.setFixedHeight(100)
        layout_principal.addWidget(self.headerFrameMAT)
        layout_principal.addWidget(self.contenidoAnalisisMATFrame, 1)

        layout_contenido = QVBoxLayout(self.contenidoAnalisisMATFrame)
        layout_contenido.setContentsMargins(15, 15, 15, 15)
        layout_contenido.addWidget(self.matAnalisisTabWidget)

        layout_operaciones = QVBoxLayout(self.tabOperacionesMAT)
        layout_operaciones.setContentsMargins(15, 15, 15, 15)
        self.controlesOperacionesMATFrame.setFixedHeight(190)
        layout_operaciones.addWidget(self.controlesOperacionesMATFrame)
        layout_operaciones.addWidget(self.graficasOperacionesMATFrame, 1)

        layout_estadistica = QVBoxLayout(self.tabEstadisticaMAT)
        layout_estadistica.setContentsMargins(15, 15, 15, 15)
        self.controlesEstadisticaMATFrame.setFixedHeight(115)
        self.resultadosEstadisticaMATFrame.setFixedHeight(75)
        layout_estadistica.addWidget(self.controlesEstadisticaMATFrame)
        layout_estadistica.addWidget(self.resultadosEstadisticaMATFrame)
        layout_estadistica.addWidget(self.graficasEstadisticaMATFrame, 1)
