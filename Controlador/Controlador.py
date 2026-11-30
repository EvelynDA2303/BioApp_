import os
import cv2
import numpy as np

from datetime import datetime
from PyQt5.QtWidgets import (
    QMessageBox, QPushButton, QFileDialog, QVBoxLayout,
    QTableWidgetItem, QApplication
)
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from Modelo.Modelo import (
    ArchivoCSV, ArchivoMAT, SerieDicom,
    suma, resta, multiplicacion
)
from PyQt5.QtWidgets import QTableWidgetItem
from Vista.Renderizado import Renderizado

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
        self.serie_dicom = None
        self.orientacion_actual = "transversal"
        self.imagen_original_procesamiento = None
        self.imagen_procesada = None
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

        self.ventana_menu.cargarDicomButton.clicked.connect(self.cargar_dicom)

        self.ventana_menu.btnAxial.clicked.connect(
            lambda: self.cambiar_orientacion("transversal")
            )
        self.ventana_menu.btnCoronal.clicked.connect(
            lambda: self.cambiar_orientacion("coronal")
        )
        self.ventana_menu.btnSagital.clicked.connect(
            lambda: self.cambiar_orientacion("sagital")
        )
        self.ventana_menu.scrollCortes.valueChanged.connect(
            self.cambiar_corte
        )

        self.ventana_mat.operacionMATComboBox.clear()
        self.ventana_mat.operacionMATComboBox.addItems([
            "Suma",
            "Resta",
            "Multiplicacion"
        ])

        self.ventana_dicom.btnVolver.clicked.connect(self.ventana_dicom.close)
        self.ventana_procesamiento.btnVolver.clicked.connect(self.ventana_procesamiento.close)
        self.ventana_3d.btnVolver.clicked.connect(self.ventana_3d.close)

        self.ventana_procesamiento.btnAplicar.clicked.connect(
        self.aplicar_procesamiento
    )

        self.ventana_procesamiento.btnRestablecer.clicked.connect(
        self.restablecer_imagen
        )

        self.ventana_procesamiento.btnGuardar.clicked.connect(
        self.guardar_imagen
        )

        #ROTACIÓN
        self.ventana_procesamiento.dialAngulo.valueChanged.connect(
        self.actualizar_control_angulo
        )

        # UMBRALIZACIÓN
        self.ventana_procesamiento.dialUmbral.valueChanged.connect(
        self.actualizar_control_umbral
        )

        # KERNEL
        self.ventana_procesamiento.spinKernel.valueChanged.connect(
        self.actualizar_procesamiento_en_vivo
        )

        # CAMBIO DE OPERACIÓN
        self.ventana_procesamiento.cmbOperacion.currentTextChanged.connect(
        self.actualizar_procesamiento_en_vivo
        )

        # MÉTODO DE BINARIZACIÓN
        self.ventana_procesamiento.cmbMetodoBinarizacion.currentTextChanged.connect(
        self.actualizar_procesamiento_en_vivo
        )

        # PLANO DE ECUALIZACIÓN
        self.ventana_procesamiento.cmbPlanoEcualizacion.currentTextChanged.connect(
        self.actualizar_procesamiento_en_vivo
        )

        # NÚMERO DE CORTE
        self.ventana_procesamiento.spinBoxcorte.valueChanged.connect(
        self.actualizar_procesamiento_en_vivo
        )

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

        self.ventana_menu.btnDatosDICOM.clicked.connect(
        self.mostrar_datos_dicom
        )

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

            self.ventana_menu.usuarioTextoLabel.setText(f"Usuario: {nombre}")
            self.ventana_menu.idUsuarioTextoLabel.setText(f"ID: {id_usuario}")
            self.ventana_menu.rolTextoLabel.setText(f"Rol: {rol}")
            self.ventana_menu.ingresoTextoLabel.setText(
                f"Ingreso: {datetime.fromisoformat(fecha).strftime('%d/%m/%Y %H:%M:%S')}"
            )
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
        if self.serie_dicom is None:
            QMessageBox.warning(
                self.ventana_menu,
                "Sin estudio",
                "Primero debe cargar una carpeta DICOM."
            )
            return

        v = self.ventana_procesamiento

        plano = self.orientacion_actual
        indice = self.ventana_menu.scrollCortes.value()
        corte, aspecto = self.serie_dicom.verCorte(plano, indice)

        self.imagen_original_procesamiento = corte.copy()
        self.imagen_procesada = None

        v.cmbPlanoEcualizacion.setCurrentIndex(
            self.serie_dicom.ORIENTACIONES.index(plano)
        )
        v.spinBoxcorte.setRange(
            0,
            self.serie_dicom.verNumeroCortes(plano) - 1
        )
        v.spinBoxcorte.setValue(indice)
        self.mostrar_corte(v.lblVistaOriginal, corte)
        v.lblVistaProcesada.clear()
        v.btnGuardar.setEnabled(False)

        CONTROLES = {
            1: [v.dialAngulo],
            2: [
                v.dialUmbral,
                v.cmbMetodoBinarizacion,
                v.spinKernel
            ],
            3: [v.spinKernel]
        }

        def habilitar():
            op = v.cmbOperacion.currentIndex()

            for lista in CONTROLES.values():
                for control in lista:
                    control.setEnabled(False)

            for control in CONTROLES.get(op, []):
                control.setEnabled(True)

        v.cmbOperacion.currentIndexChanged.connect(habilitar)
        habilitar()

        self.ventana_menu.hide()
        v.show()



    def abrir_3d(self):
        if self.serie_dicom is None:
            QMessageBox.warning(
                self.ventana_menu,
                "Reconstrucción 3D",
                "Primero debes cargar una serie DICOM."
            )
            return

        try:
            volumen = self.serie_dicom.verVolumen()
            voxel = self.serie_dicom.verVoxelEscalado()
            forma_original = self.serie_dicom.verMatriz().shape

            self.ventana_3d.lblTamanoVolumen.setText(
                f"Matriz original: {forma_original}\n"
                f"Matriz escalada: {volumen.shape}"
            )

            renderizado = Renderizado(
                self.ventana_3d.frameModelo3D,
                volumen,
                voxel
            )

            def generar():
                renderizado.generar(
                    self.ventana_3d.cmbTipoVisualizacion.currentText(),
                    self.ventana_3d.cmbCalidad.currentIndex(),
                    self.ventana_3d.sldOpacidad.value() / 100
                )

            def cambiar_opacidad(valor):
                renderizado.opacidad(valor / 100)

            def guardar():
                if renderizado.actor is None:
                    QMessageBox.warning(
                        self.ventana_3d,
                        "Guardar modelo",
                        "Primero debes generar la reconstrucción."
                    )
                    return

                extension = (
                    ".vtp" if renderizado.superficie is not None else ".vti"
                )

                ruta, _ = QFileDialog.getSaveFileName(
                    self.ventana_3d,
                    "Guardar modelo 3D",
                    "",
                    f"Modelo (*{extension})"
                )

                if ruta:
                    if not ruta.lower().endswith(extension):
                        ruta += extension

                    renderizado.guardar(ruta)

            self.ventana_3d.btnGenerar3D.clicked.connect(generar)
            self.ventana_3d.sldOpacidad.valueChanged.connect(cambiar_opacidad)
            self.ventana_3d.btnRestablecer3D.clicked.connect(
                renderizado.restablecer
            )
            self.ventana_3d.btnGuardar3D.clicked.connect(guardar)

            self.ventana_3d.exec_()

        except ImportError:
            QMessageBox.critical(
                self.ventana_menu,
                "Dependencias faltantes",
                "La reconstrucción 3D necesita pyvista, pyvistaqt y vtk.\n"
                "Instálalos con:\n"
                "python -m pip install pyvista pyvistaqt vtk"
            )

        except Exception as error:
            QMessageBox.critical(
                self.ventana_menu,
                "Error en reconstrucción 3D",
                str(error)
            )

        finally:
            if 'renderizado' in locals():

                try:
                    self.ventana_3d.btnGenerar3D.clicked.disconnect(generar)
                except (TypeError, RuntimeError):
                    pass

                try:
                    self.ventana_3d.sldOpacidad.valueChanged.disconnect(cambiar_opacidad)
                except (TypeError, RuntimeError):
                    pass

                try:
                    self.ventana_3d.btnRestablecer3D.clicked.disconnect(
                        renderizado.restablecer
                    )
                except (TypeError, RuntimeError):
                    pass

                try:
                    self.ventana_3d.btnGuardar3D.clicked.disconnect(guardar)
                except (TypeError, RuntimeError):
                    pass

                renderizado.cerrar()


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

    def cargar_dicom(self):
        ruta = QFileDialog.getExistingDirectory(
        self.ventana_menu,
        "Seleccionar carpeta DICOM"
        )

        if not ruta:
            return

        try:
            self.serie_dicom = SerieDicom("Estudio DICOM", ruta)

            corte, aspecto = self.serie_dicom.verCorte("transversal", 0)

            self.mostrar_vistas_dicom()

            QMessageBox.information(
            self.ventana_menu,
            "Carga exitosa",
            "La carpeta DICOM se cargó correctamente."
            )

        except Exception as e:
            QMessageBox.critical(
            self.ventana_menu,
            "Error al cargar",
            str(e)
        )

    def mostrar_vistas_dicom(self):
        orientaciones = {
            "transversal": self.ventana_menu.vistaAxialLabel,
            "coronal": self.ventana_menu.vistaCoronalLabel,
            "sagital": self.ventana_menu.vistaSagitalLabel
        }

        for orientacion, label in orientaciones.items():
            cantidad = self.serie_dicom.verNumeroCortes(orientacion)
            indice = cantidad // 2
            corte, aspecto = self.serie_dicom.verCorte(orientacion, indice)
            self.mostrar_corte(label, corte)

        self.orientacion_actual = "transversal"
        self.ventana_menu.btnAxial.setChecked(True)

        cantidad = self.serie_dicom.verNumeroCortes("transversal")
        self.ventana_menu.scrollCortes.setRange(0, cantidad - 1)
        self.ventana_menu.scrollCortes.setValue(cantidad // 2)
        self.cambiar_corte(cantidad // 2)

    def mostrar_corte(self, label, corte):
        corte = np.ascontiguousarray(corte, dtype=np.uint8)
        alto, ancho = corte.shape

        imagen = QImage(
            corte.data,
            ancho,
            alto,
            corte.strides[0],
            QImage.Format_Grayscale8
        ).copy()

        pixmap = QPixmap.fromImage(imagen)

        label.setAlignment(Qt.AlignCenter)
        label.setPixmap(
            pixmap.scaled(
                label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )

    def cambiar_orientacion(self, orientacion):
        if self.serie_dicom is None:
            return

        self.orientacion_actual = orientacion
        cantidad = self.serie_dicom.verNumeroCortes(orientacion)

        self.ventana_menu.scrollCortes.setRange(0, cantidad - 1)
        indice = cantidad // 2

        self.ventana_menu.scrollCortes.setValue(indice)
        self.cambiar_corte(indice)

    def cambiar_corte(self, indice):
        if self.serie_dicom is None:
            return

        etiquetas = {
            "transversal": self.ventana_menu.vistaAxialLabel,
            "coronal": self.ventana_menu.vistaCoronalLabel,
            "sagital": self.ventana_menu.vistaSagitalLabel
        }

        corte, aspecto = self.serie_dicom.verCorte(
            self.orientacion_actual,
            indice
        )

        self.mostrar_corte(etiquetas[self.orientacion_actual], corte)
        self.ventana_menu.indiceCorteLabel.setText(
            str(indice + 1)
        )

    def mostrar_datos_dicom(self):
        if self.serie_dicom is None:
            QMessageBox.warning(
                self.ventana_menu,
                "Sin estudio",
                "Primero debe cargar una carpeta DICOM."
            )
            return

        datos = self.serie_dicom.verInformacion()
        meta = datos

        ventana = self.ventana_dicom
        ventana.txtNombre.setText(str(self.serie_dicom.verPaciente()))
        ventana.txtIdentificacion.setText(str(meta.get("PatientID", "No disponible")))
        ventana.txtSexo.setText(str(meta.get("PatientSex", "No disponible")))
        ventana.txtFechaNacimiento.setText(str(meta.get("PatientBirthDate", "No disponible")))

        ventana.txtFechaEstudio.setText(str(meta.get("StudyDate", "No disponible")))
        ventana.txtModalidad.setText(str(self.serie_dicom.verModalidad()))
        ventana.txtDescripcionEstudio.setText(str(meta.get("StudyDescription", "No disponible")))
        ventana.txtInstitucion.setText(str(meta.get("InstitutionName", "No disponible")))

        parametros = [
            ("Número de filas", datos.get("Filas")),
            ("Número de columnas", datos.get("Columnas")),
            ("Espaciado de píxel", self.serie_dicom.verVoxel()[:2]),
            ("Espesor de corte", self.serie_dicom.verVoxel()[2]),
            ("Bits asignados", "No disponible"),
            ("Interpretación fotométrica", "No disponible"),
            ("Número de imágenes", datos.get("Cortes adquiridos")),
            ("Descripción de serie", datos.get("StudyDescription")),
            ("Tamaño del vóxel (alto)", self.serie_dicom.verVoxel()[0]),
            ("Tamaño del vóxel (largo)", self.serie_dicom.verVoxel()[1]),
            ("Tamaño del vóxel (ancho)", self.serie_dicom.verVoxel()[2]),
            ("Matriz original", datos.get("Matriz original")),
            ("Matriz ampliada", datos.get("Volumen escalado x2"))
        ]

        tabla = ventana.tablaParametrosDICOM

        for fila, (nombre, valor) in enumerate(parametros):
            tabla.setItem(fila, 0, QTableWidgetItem(nombre))
            tabla.setItem(
                fila, 1,
                QTableWidgetItem(
                    "No disponible" if valor is None else str(valor)
                )
            )

        ventana.show()

    def actualizar_control_angulo(self, valor):
        self.ventana_procesamiento.valorAnguloLabel.setText(
            f"{valor}°"
        )
        self.aplicar_procesamiento()

    def actualizar_control_umbral(self, valor):
        self.ventana_procesamiento.valorUmbral.setText(str(valor))
        self.aplicar_procesamiento()

    def actualizar_procesamiento_en_vivo(self, *args):
        self.aplicar_procesamiento()

    def aplicar_procesamiento(self):
        if self.serie_dicom is None:
            return

        try:
            v = self.ventana_procesamiento

            plano = self.serie_dicom.ORIENTACIONES[
                v.cmbPlanoEcualizacion.currentIndex()
            ]

            indice = v.spinBoxcorte.value()
            corte, aspecto = self.serie_dicom.verCorte(
                plano,
                indice
            )

            operacion = v.cmbOperacion.currentText()
            resultado = corte.copy()

            if operacion == "Escala de grises":
                resultado = corte.copy()

            elif operacion == "Rotación":
                resultado, aspecto = self.serie_dicom.verCorte(
                    plano,
                    indice,
                    v.dialAngulo.value()
                )

            elif operacion == "Umbralización":
                metodos = [
                    cv2.THRESH_BINARY,
                    cv2.THRESH_BINARY_INV,
                    cv2.THRESH_TOZERO,
                    cv2.THRESH_TOZERO_INV,
                    cv2.THRESH_TRUNC
                ]

                kernel = v.spinKernel.value()

                if kernel % 2 == 0:
                    kernel += 1

                resultado = self.serie_dicom.segmentarCorte(
                    corte,
                    v.dialUmbral.value(),
                    kernel,
                    metodos[v.cmbMetodoBinarizacion.currentIndex()]
                )

            elif operacion == "Filtro Gaussiano":
                kernel = v.spinKernel.value()

                if kernel % 2 == 0:
                    kernel += 1

                resultado = cv2.GaussianBlur(
                    corte,
                    (kernel, kernel),
                    0
                )

            elif operacion == "Detección de bordes":
                resultado = cv2.Canny(corte, 50, 150)

            elif operacion == "Ecualización de histograma":
                resultado = self.serie_dicom.ecualizarCorte(corte)

            self.imagen_procesada = np.ascontiguousarray(
                resultado.copy()
            )

            self.mostrar_corte(
                v.lblVistaOriginal,
                corte
            )

            self.mostrar_corte(
                v.lblVistaProcesada,
                self.imagen_procesada
            )

            v.btnGuardar.setEnabled(True)

        except Exception as error:
            QMessageBox.warning(
                self.ventana_procesamiento,
                "Error de procesamiento",
                str(error)
            )

    def restablecer_imagen(self):
        v = self.ventana_procesamiento

        v.dialAngulo.setValue(0)
        v.dialUmbral.setValue(0)
        v.spinKernel.setValue(3)
        v.cmbOperacion.setCurrentIndex(0)
        v.cmbMetodoBinarizacion.setCurrentIndex(0)

        self.imagen_procesada = None

        if self.imagen_original_procesamiento is not None:
            self.mostrar_corte(
                v.lblVistaProcesada,
                self.imagen_original_procesamiento
            )

        v.btnGuardar.setEnabled(False)


    def guardar_imagen(self):
        if self.imagen_procesada is None:
            QMessageBox.warning(
                self.ventana_procesamiento,
                "Sin imagen",
                "Primero debe aplicar un procesamiento."
            )
            return

        ruta, _ = QFileDialog.getSaveFileName(
            self.ventana_procesamiento,
            "Guardar imagen procesada",
            "",
            "Imagen PNG (*.png)"
        )

        if not ruta:
            return

        if not ruta.lower().endswith(".png"):
            ruta += ".png"

        if cv2.imwrite(ruta, self.imagen_procesada):
            QMessageBox.information(
                self.ventana_procesamiento,
                "Imagen guardada",
                "La imagen se guardó correctamente."
            )
        else:
            QMessageBox.warning(
                self.ventana_procesamiento,
                "Error",
                "No fue posible guardar la imagen."
            )
