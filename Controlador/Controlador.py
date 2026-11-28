from PyQt5.QtWidgets import (
    QMessageBox, QPushButton, QFileDialog, QVBoxLayout
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from Modelo.Modelo import (
    ArchivoCSV, ArchivoMAT, suma, resta, multiplicacion
)


class ControladorVentanas:
    def __init__(self, ventana_bienvenida, ventana_login, base_datos, ventana_menu,
             ventana_dicom, ventana_procesamiento, ventana_3d, ventana_csv, ventana_mat):
        self.ventana_bienvenida = ventana_bienvenida
        self.ventana_login = ventana_login
        self.base_datos = base_datos
        self.id_usuario = None
        self.rol_usuario = None
        self.ventana_menu = ventana_menu
        self.ventana_dicom = ventana_dicom
        self.ventana_procesamiento = ventana_procesamiento
        self.ventana_3d = ventana_3d
        self.ventana_csv = ventana_csv
        self.ventana_mat = ventana_mat
        self.lienzos_csv = {}

        self.marcos_csv = {
            "stem": self.ventana_csv.graficaStemFrame,
            "histograma": self.ventana_csv.graficaHistogramaFrame,
            "scatter": self.ventana_csv.graficaScatterFrame,
            "diferencia": self.ventana_csv.graficaDiferenciaFrame
        }

        for marco in self.marcos_csv.values():
            marco.setLayout(QVBoxLayout())
            marco.layout().setContentsMargins(0, 0, 0, 0)

        self.ventana_bienvenida.comenzarButton.clicked.connect(self.abrir_login)
        self.ventana_login.loginButton.clicked.connect(self.iniciar_sesion)

        self.ventana_menu.btnDatosDICOM.clicked.connect(self.abrir_dicom)
        self.ventana_menu.btnProcesamiento.clicked.connect(self.abrir_procesamiento)
        self.ventana_menu.btnReconstruccion3D.clicked.connect(self.abrir_3d)

        self.ventana_menu.analizarGraficasCSVButton.clicked.connect(self.abrir_csv)
        self.ventana_csv.generarStemButton.clicked.connect(self.generar_stem)
        self.ventana_csv.generarHistogramaButton.clicked.connect(self.generar_histograma)
        self.ventana_csv.generarScatterButton.clicked.connect(self.generar_scatter)
        self.ventana_csv.calcularDiferenciaButton.clicked.connect(self.generar_diferencia)
        self.ventana_menu.abrirAnalisisMATButton.clicked.connect(self.abrir_mat)

        self.ventana_dicom.btnVolver.clicked.connect(self.ventana_dicom.close)
        self.ventana_procesamiento.btnVolver.clicked.connect(self.ventana_procesamiento.close)
        self.ventana_3d.btnVolver.clicked.connect(self.ventana_3d.close)

        for boton in self.ventana_menu.findChildren(QPushButton, "btnCerrar"):
            boton.clicked.connect(self.volver_login)

        for ventana in [self.ventana_dicom, self.ventana_procesamiento, self.ventana_3d]:
            for boton in ventana.findChildren(QPushButton):
                if boton.objectName() in ["btnCerrar","pushButton"]:
                    boton.clicked.connect(ventana.close)



        self.ventana_dicom.finished.connect(self.mostrar_menu)
        self.ventana_procesamiento.finished.connect(self.mostrar_menu)
        self.ventana_3d.finished.connect(self.mostrar_menu)
        self.ventana_csv.finished.connect(self.mostrar_menu)
        self.ventana_mat.finished.connect(self.mostrar_menu)
        self.ventana_menu.btnVolver.clicked.connect(self.volver_login)

    def abrir_login(self):
        self.ventana_bienvenida.hide()
        self.ventana_login.show()

    def iniciar_sesion(self):
        nombre = self.ventana_login.identificationInput.text().strip()
        clave = self.ventana_login.passwordInput.text()

        try:
            datos = self.base_datos.ingresar(nombre, clave)

            id_usuario, nombre, rol, fecha = datos

            self.id_usuario = id_usuario
            self.rol_usuario = rol

            self.ventana_menu.usuarioTextoLabel.setText(nombre)
            self.ventana_menu.rolTextoLabel.setText(rol)
            self.ventana_menu.ingresoTextoLabel.setText(fecha)

            if rol == "imagenes":
                self.ventana_menu.menuStackedWidget.setCurrentWidget(
                    self.ventana_menu.paginaImagenes
                )

            elif rol == "senales":
                self.ventana_menu.menuStackedWidget.setCurrentWidget(
                    self.ventana_menu.paginaSenales
                )

            else:
                QMessageBox.warning(
                    self.ventana_login,
                    "Error",
                    "El usuario no tiene un rol válido."
                )
                return

            self.ventana_login.hide()
            self.ventana_menu.show()

        except ValueError as error:
            QMessageBox.warning(
                self.ventana_login,
                "Error de inicio de sesión",
                str(error)
            )

    def abrir_dicom(self):
        self.ventana_menu.hide()
        self.ventana_dicom.show()


    def abrir_procesamiento(self):
        self.ventana_menu.hide()
        self.ventana_procesamiento.show()


    def abrir_3d(self):
        self.ventana_menu.hide()
        self.ventana_3d.show()


    def abrir_csv(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self.ventana_csv,
            "Seleccionar archivo CSV",
            "",
            "Archivos CSV (*.csv);;Archivos Excel (*.xlsx)"
        )

        if not ruta:
            return

        try:
            self.archivo_csv = ArchivoCSV(ruta)

            canales = self.archivo_csv.verCanales()

            combos = [
                self.ventana_csv.canalStemComboBox,
                self.ventana_csv.canalHistogramaComboBox,
                self.ventana_csv.columnaXScatterComboBox,
                self.ventana_csv.columnaYScatterComboBox,
                self.ventana_csv.canalIzquierdoComboBox,
                self.ventana_csv.canalDerechoComboBox
            ]

            for combo in combos:
                combo.clear()
                combo.addItems(canales)

            self.ventana_menu.hide()
            self.ventana_csv.show()

        except Exception as error:
            QMessageBox.warning(self.ventana_menu, "Error", str(error))


    def abrir_mat(self):
        self.ventana_menu.hide()
        self.ventana_mat.show()

    def mostrar_menu(self):
        self.ventana_menu.show()

    def volver_login(self):
        self.ventana_menu.hide()
        self.ventana_login.show()

    
    def mostrar_grafica(self, nombre, titulo, dibujar):
        marco = self.marcos_csv[nombre]

        while marco.layout().count():
            elemento = marco.layout().takeAt(0)
            widget = elemento.widget()
            if widget:
                widget.deleteLater()

        figura = Figure()
        lienzo = FigureCanvas(figura)
        eje = figura.add_subplot(111)

        dibujar(eje)
        eje.set_title(titulo)
        figura.tight_layout()

        marco.layout().addWidget(lienzo)
        self.lienzos_csv[nombre] = lienzo

    def generar_stem(self):
        canal = self.ventana_csv.canalStemComboBox.currentText()
        tabla = self.archivo_csv.verTabla()

        self.mostrar_grafica(
            "stem", "Gráfica de tallos",
            lambda ax: (
                ax.stem(tabla.index, tabla[canal]),
                ax.axvline(0, color="red", linestyle="--")
            )
        )

    def generar_histograma(self):
        canal = self.ventana_csv.canalHistogramaComboBox.currentText()
        tabla = self.archivo_csv.verTabla()

        self.mostrar_grafica(
            "histograma", "Histograma",
            lambda ax: ax.hist(tabla[canal].dropna(), bins=30)
        )

    def generar_scatter(self):
        x = self.ventana_csv.columnaXScatterComboBox.currentText()
        y = self.ventana_csv.columnaYScatterComboBox.currentText()
        tabla = self.archivo_csv.verTabla()

        self.mostrar_grafica(
            "scatter", "Gráfica de dispersión",
            lambda ax: ax.scatter(tabla[x], tabla[y])
        )

    def generar_diferencia(self):
        izquierdo = self.ventana_csv.canalIzquierdoComboBox.currentText()
        derecho = self.ventana_csv.canalDerechoComboBox.currentText()

        if izquierdo == derecho:
            QMessageBox.warning(self.ventana_csv, "Error",
                                "Selecciona dos canales diferentes.")
            return

        diferencia = self.archivo_csv.diferenciaInterhemisferica(
            izquierdo, derecho, "Diferencia"
        )

        self.mostrar_grafica(
            "diferencia", "Diferencia interhemisférica",
            lambda ax: ax.plot(diferencia.index, diferencia.values)
        )
