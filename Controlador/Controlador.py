import os

from PyQt5.QtWidgets import (
    QMessageBox, QPushButton, QFileDialog, QVBoxLayout, QTableWidgetItem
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
        self.archivo_csv = None
        self.archivo_mat = None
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

        self.marcos_mat = {
            "operaciones": self.ventana_mat.graficasOperacionesMATFrame,
            "estadisticas": self.ventana_mat.graficasEstadisticaMATFrame
        }

        self.lienzos_mat = {}

        for marco in self.marcos_mat.values():
            marco.setLayout(QVBoxLayout())
            marco.layout().setContentsMargins(5, 5, 5, 5)
          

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

        self.ventana_menu.cargarArchivoButton.clicked.connect(self.seleccionar_archivo_senales)

        self.ventana_menu.infoCSVButton.clicked.connect(self.mostrar_info_csv)

        self.ventana_menu.describeCSVButton.clicked.connect(self.mostrar_descripcion_csv)

        self.ventana_mat.generarOperacionesMATButton.clicked.connect(self.generar_operaciones_mat)
        self.ventana_mat.calcularEstadisticaMATButton.clicked.connect(self.generar_estadisticas_mat)
        self.ventana_mat.claveMATComboBox.currentTextChanged.connect(self.cargar_matriz_mat)

        self.ventana_mat.operacionMATComboBox.clear()
        self.ventana_mat.operacionMATComboBox.addItems([
            "Suma",
            "Resta",
            "Multiplicacion"
        ])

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
        if self.archivo_csv is None:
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
            except Exception as error:
                QMessageBox.warning(self.ventana_menu, "Error", str(error))
                return

        try:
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
        if self.archivo_mat is None:
            ruta, _ = QFileDialog.getOpenFileName(
                self.ventana_mat,
                "Seleccionar archivo MAT",
                "",
                "Archivos MAT (*.mat)"
            )

            if not ruta:
                return

            try:
                self.archivo_mat = ArchivoMAT(ruta)
            except Exception as error:
                QMessageBox.warning(self.ventana_menu, "Error", str(error))
                return

        combo = self.ventana_mat.claveMATComboBox
        combo.clear()
        combo.addItems(self.archivo_mat.verLlaves())

        self.ventana_menu.hide()
        self.ventana_mat.show()

    def seleccionar_archivo_senales(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self.ventana_menu,
            "Seleccionar archivo",
            "",
            "Archivos de señales (*.csv *.xlsx *.mat)"
        )

        if not ruta:
            return

        try:
            extension = os.path.splitext(ruta)[1].lower()

            self.archivo_csv = None
            self.archivo_mat = None

            if extension in [".csv", ".xlsx"]:
                self.archivo_csv = ArchivoCSV(ruta)

                self.ventana_menu.archivoSeleccionadoLabel.setText(
                    os.path.basename(ruta)
                )
                self.ventana_menu.estadoCargaLabel.setText(
                    "ESTADO: ARCHIVO CARGADO CORRECTAMENTE"
                )

            elif extension == ".mat":
                self.archivo_mat = ArchivoMAT(ruta)

                combo = self.ventana_mat.claveMATComboBox
                combo.clear()
                combo.addItems(self.archivo_mat.verLlaves())

                self.ventana_menu.archivoMATLabel.setText(
                    os.path.basename(ruta)
                )
                self.ventana_menu.estadoCargaLabel.setText(
                    "ESTADO: ARCHIVO CARGADO CORRECTAMENTE"
                )

        except Exception as error:
            QMessageBox.warning(self.ventana_menu, "Error", str(error))

    def llenar_tabla_csv(self, filas):
        tabla = self.ventana_menu.tablaResultadosCSV
        tabla.setRowCount(len(filas))

        for i, (campo, resultado) in enumerate(filas):
            tabla.setItem(i, 0, QTableWidgetItem(str(campo)))
            tabla.setItem(i, 1, QTableWidgetItem(str(resultado)))

    def mostrar_info_csv(self):
        if self.archivo_csv is None:
            QMessageBox.warning(
                self.ventana_menu,
                "Archivo CSV",
                "Primero selecciona un archivo CSV en la pestaña Archivos."
            )
            return

        tabla = self.archivo_csv.verTabla()

        filas = [
            ("Cantidad de filas", len(tabla)),
            ("Cantidad de columnas", len(tabla.columns) + 1),
            ("Canales disponibles", ", ".join(self.archivo_csv.verCanales())),
            ("Condiciones", ", ".join(map(str, self.archivo_csv.verCondiciones())))
        ]

        self.llenar_tabla_csv(filas)

    def mostrar_descripcion_csv(self):
        if self.archivo_csv is None:
            QMessageBox.warning(
                self.ventana_menu,
                "Archivo CSV",
                "Primero selecciona un archivo CSV en la pestaña Archivos."
            )
            return

        descripcion = self.archivo_csv.verTabla().describe()
        filas = []

        for canal in descripcion.columns:
            for estadistico in descripcion.index:
                filas.append((
                    f"{canal} - {estadistico}",
                    round(descripcion.loc[estadistico, canal], 4)
                ))

        self.llenar_tabla_csv(filas)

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

    def cargar_matriz_mat(self, llave):
        if not llave:
            return

        try:
            matriz = self.archivo_mat.cargarLlave(llave)

            canales = [str(i) for i in range(matriz.shape[0])]

            for nombre in [
                "canal1MATComboBox",
                "canal2MATComboBox",
                "canal3MATComboBox",
                "canal4MATComboBox"
            ]:
                combo = getattr(self.ventana_mat, nombre)
                combo.clear()
                combo.addItems(canales)

            for nombre in ["eje1MATComboBox", "eje2MATComboBox"]:
                combo = getattr(self.ventana_mat, nombre)
                combo.clear()
                combo.addItems(["0", "1", "2"])

            self.ventana_mat.rangoMinimoMATSpinBox.setMinimum(0)
            self.ventana_mat.rangoMinimoMATSpinBox.setMaximum(matriz.shape[1] - 1)

            self.ventana_mat.spinBox_2.setMinimum(0)
            self.ventana_mat.spinBox_2.setMaximum(matriz.shape[1] - 1)
            self.ventana_mat.spinBox_2.setValue(matriz.shape[1] - 1)

        except ValueError as error:
            QMessageBox.warning(
                self.ventana_mat,
                "Archivo MAT",
                str(error)
            )

    
    def generar_operaciones_mat(self):
        try:
            v = self.ventana_mat

            operaciones = {
                "suma": suma,
                "resta": resta,
                "multiplicacion": multiplicacion
            }

            operacion = (
                v.operacionMATComboBox.currentText()
                .lower()
                .replace("ó", "o")
            )

            funcion = operaciones[operacion]

            canales = [
                int(v.canal1MATComboBox.currentText()),
                int(v.canal2MATComboBox.currentText()),
                int(v.canal3MATComboBox.currentText()),
                int(v.canal4MATComboBox.currentText())
            ]

            if len(set(canales)) != 4:
                QMessageBox.warning(
                    v, "Error", "Selecciona cuatro canales diferentes."
                )
                return

            tiempo, datos, resultado = self.archivo_mat.operarCanales(
                funcion,
                canales,
                v.rangoMinimoMATSpinBox.value(),
                v.spinBox_2.value()
            )

            marco = self.marcos_mat["operaciones"]

            while marco.layout().count():
                elemento = marco.layout().takeAt(0)
                if elemento.widget():
                    elemento.widget().deleteLater()

            figura = Figure(figsize=(10, 12))
            lienzo = FigureCanvas(figura)

            for i in range(4):
                ax = figura.add_subplot(5, 1, i + 1)
                ax.plot(tiempo, datos[i], label=f"Canal {canales[i]}")
                ax.set_ylabel("Amplitud (µV)")
                ax.legend(loc="upper right")
                ax.grid(True)

            ax = figura.add_subplot(5, 1, 5)
            ax.plot(tiempo, resultado, label=operacion.capitalize())
            ax.set_ylabel("Resultado (µV)")
            ax.set_xlabel("Tiempo (s)")
            ax.legend(loc="upper right")
            ax.grid(True)

            figura.suptitle("Operación entre cuatro canales")
            figura.tight_layout(h_pad=2.5, rect=[0, 0, 1, 0.97])

            marco.layout().addWidget(lienzo)
            self.lienzos_mat["operaciones"] = lienzo

        except Exception as error:
            QMessageBox.warning(
                self.ventana_mat,
                "Error en operación MAT",
                str(error)
            )

    def generar_estadisticas_mat(self):
        try:
            v = self.ventana_mat

            eje1 = int(v.eje1MATComboBox.currentText())
            eje2 = int(v.eje2MATComboBox.currentText())

            if eje1 == eje2:
                QMessageBox.warning(
                    v, "Error", "Selecciona dos ejes diferentes."
                )
                return

            media, desviacion = self.archivo_mat.estadisticos3D(
                eje1, eje2
            )

            v.resultadoMediaMATLabel.setText(
                f"Forma de la media: {media.shape}"
            )
            v.resultadoDesviacionMATLabel.setText(
                f"Forma de la desviación: {desviacion.shape}"
            )

            marco = self.marcos_mat["estadisticas"]

            while marco.layout().count():
                elemento = marco.layout().takeAt(0)
                if elemento.widget():
                    elemento.widget().deleteLater()

            figura = Figure(figsize=(7, 5))
            lienzo = FigureCanvas(figura)
            ax = figura.add_subplot(111)

            ax.boxplot(
                [media.flatten(), desviacion.flatten()],
                labels=["Media", "Desviación"]
            )
            ax.set_ylabel("Amplitud (µV)")
            ax.set_title("Estadísticos de la matriz 3D")

            figura.tight_layout()
            marco.layout().addWidget(lienzo)
            self.lienzos_mat["estadisticas"] = lienzo

        except Exception as error:
            QMessageBox.warning(
                v, "Error estadístico MAT", str(error)
            )

