from pathlib import Path
import cv2
import numpy as np
import pandas as pd
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QTableWidgetItem, QInputDialog, QVBoxLayout, QApplication, QDial
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import Qt
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from Vista.Vista import VentanaMenu, VentanaDatos, VentanaProcesamiento, VentanaCSV, VentanaMAT
from Modelo.Modelo import SerieDicom, ArchivoCSV, ArchivoMAT, DatosTabulares, exportarTabla, suma, resta, multiplicacion
from BaseDatos.BaseDatos import BaseDatos

TIPOS_BINARIZACION = [cv2.THRESH_BINARY, cv2.THRESH_BINARY_INV, cv2.THRESH_TOZERO, cv2.THRESH_TOZERO_INV, cv2.THRESH_TRUNC]
OPERACIONES_MAT = ['Suma', 'Resta', 'Multiplicación']


class ControladorVentanas:
    def __init__(self, ventana_bienvenida, ventana_login):
        self.bienvenida = ventana_bienvenida
        self.login = ventana_login
        self.menu = VentanaMenu()
        self.db = BaseDatos(str(Path(__file__).resolve().parents[1] / 'BaseDatos' / 'bioapp.sqlite'))
        self.usuario = None
        self.serie = self.csv = self.mat = self.tabla = None
        self.plano = 'transversal'
        self.conectar(self.bienvenida.comenzarButton.clicked, self.abrir_login)
        self.conectar(self.login.loginButton.clicked, self.ingresar)
        m = self.menu
        for boton, metodo in [(m.btnVolver,self.salir),(m.btnCerrar,self.cerrar),(m.cargarDicomButton,self.cargarImagen),(m.btnDatosDICOM,self.datos),(m.btnProcesamiento,self.procesar),(m.btnReconstruccion3D,self.reconstruccion),(m.cargarArchivoButton,self.cargarSenal),(m.infoCSVButton,self.info),(m.describeCSVButton,self.describe),(m.analizarGraficasCSVButton,self.graficasCSV),(m.abrirAnalisisMATButton,self.graficasMAT)]:
            self.conectar(boton.clicked, metodo)
        for boton, plano in [(m.btnAxial,'transversal'),(m.btnCoronal,'coronal'),(m.btnSagital,'sagital')]:
            self.conectar(boton.clicked, lambda p=plano:self.cambiarPlano(p))
        self.conectar(m.scrollCortes.valueChanged,self.mostrarCorte)
        # Las acciones del menú de tablas se toman de Designer si existen (actionImportarTabla, ...); si no, se crean aquí.
        for nombre, texto, metodo in [('actionImportarTabla','Importar tabla',self.importarTabla),('actionExportarTabla','Exportar tabla',self.exportar),('actionGuardarTablaSQL','Guardar tabla SQL',self.guardarTabla),('actionRecuperarTablaSQL','Recuperar tabla SQL',self.recuperarTabla)]:
            accion = getattr(m, nombre, None)
            if accion is None:
                accion = m.menuBar().addAction(texto)
            self.conectar(accion.triggered, metodo)

    # Los errores de entrada se comunican al usuario sin cerrar el programa.
    def conectar(self, senal, metodo):
        def ejecutar(*args):
            try: metodo()
            except Exception as e:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(self.menu if self.menu.isVisible() else self.login, 'BioApp', str(e))
        senal.connect(ejecutar)

    def texto(self, label, contenido):
        """Pone el texto y ajusta el ancho: en el diseño estas etiquetas miden 55 px y cortaban el contenido."""
        label.setText(contenido); label.adjustSize()

    def abrir_login(self):
        self.bienvenida.hide(); self.login.show()

    def ingresar(self):
        self.usuario = self.db.ingresar(self.login.identificationInput.text().strip(), self.login.passwordInput.text())
        i,n,r,f = self.usuario
        self.texto(self.menu.usuarioTextoLabel, 'Usuario: {} (ID {})'.format(n,i))
        self.texto(self.menu.rolTextoLabel, 'Rol: '+r)
        self.texto(self.menu.ingresoTextoLabel, 'Ingreso: '+f)
        self.menu.menuStackedWidget.setCurrentIndex(0 if r=='imagenes' else 1)
        self.login.passwordInput.clear(); self.login.hide(); self.menu.show()

    def salir(self):
        self.serie = self.csv = self.mat = self.tabla = None
        self.menu.tablaResultadosCSV.clear(); self.menu.tablaResultadosCSV.setRowCount(0)
        for l in (self.menu.vistaAxialLabel,self.menu.vistaCoronalLabel,self.menu.vistaSagitalLabel): l.clear()
        self.menu.indiceCorteLabel.setText('')
        self.menu.archivoSeleccionadoLabel.setText('Ningún archivo seleccionado')
        self.menu.hide(); self.login.show()

    def cerrar(self):
        self.menu.close(); QApplication.instance().quit()

    def nombreUsuario(self):
        return 'Usuario: {} (ID {})'.format(self.usuario[1], self.usuario[0]) if self.usuario else 'Usuario:'

    # ---------------- imágenes ----------------
    def cargarImagen(self):
        tipo,ok=QInputDialog.getItem(self.menu,'Carga','Formato',['Carpeta DICOM','NIFTI / JPG / PNG'],0,False)
        if not ok:return
        ruta=QFileDialog.getExistingDirectory(self.menu) if tipo=='Carpeta DICOM' else QFileDialog.getOpenFileName(self.menu,'Imagen','','Imágenes (*.nii *.nii.gz *.jpg *.jpeg *.png)')[0]
        if not ruta:return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            serie=SerieDicom(Path(ruta).name,ruta)
            registro,nuevo=self.db.guardarImagen(self.usuario[0],dict(serie.verInformacion(),Nombre=serie.verNombre()),serie.verMatriz())
        finally:
            QApplication.restoreOverrideCursor()
        self.serie=serie
        self.menu.btnAxial.setChecked(True); self.cambiarPlano('transversal')
        self.menu.statusBar().showMessage('Serie {} cargada. {} en la base de datos (registro {}).'.format(serie.verNombre(),'Guardada' if nuevo else 'Ya estaba',registro),8000)
        if serie.verAvisos(): QMessageBox.information(self.menu,'Avisos','\n'.join(serie.verAvisos()))

    def exigir(self,obj):
        if obj is None: raise ValueError('Primero cargue un archivo compatible')
        return obj

    def cambiarPlano(self,plano):
        self.exigir(self.serie); self.plano=plano
        self.menu.scrollCortes.setRange(0,self.serie.verNumeroCortes(plano)-1)
        self.menu.scrollCortes.setValue(0); self.mostrarCorte()

    def imagen(self,label,corte,aspect=1):
        a=np.ascontiguousarray(corte,dtype=np.uint8); h,w=a.shape
        q=QImage(a.data,w,h,a.strides[0],QImage.Format_Grayscale8).copy()
        pix=QPixmap.fromImage(q).scaled(w,max(1,round(h*aspect)),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
        label.setAlignment(Qt.AlignCenter)
        label.setPixmap(pix.scaled(label.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

    def mostrarCorte(self):
        if self.serie is None:return
        for plano,label in zip(self.serie.ORIENTACIONES,[self.menu.vistaAxialLabel,self.menu.vistaCoronalLabel,self.menu.vistaSagitalLabel]):
            i=self.menu.scrollCortes.value() if plano==self.plano else self.serie.verNumeroCortes(plano)//2
            self.imagen(label,*self.serie.verCorte(plano,i))
        self.menu.indiceCorteLabel.setText('{}/{}'.format(self.menu.scrollCortes.value()+1,self.serie.verNumeroCortes(self.plano)))

    def llenar(self,widget,tabla):
        widget.clear(); widget.setRowCount(len(tabla)); widget.setColumnCount(len(tabla.columns)); widget.setHorizontalHeaderLabels(list(map(str,tabla.columns)))
        for i,fila in enumerate(tabla.itertuples(index=False,name=None)):
            for j,v in enumerate(fila):widget.setItem(i,j,QTableWidgetItem(str(v)))

    def datos(self):
        import pandas as pd
        d=VentanaDatos(); meta=self.exigir(self.serie).verInformacion(); self.texto(d.lblInfoUsuario,self.nombreUsuario())
        for objeto,clave in [('txtNombre','Paciente'),('txtSexo','PatientSex'),('txtIdentificacion','PatientID'),('txtFechaNacimiento','PatientBirthDate'),('txtFechaEstudio','StudyDate'),('txtModalidad','Modalidad'),('txtDescripcionEstudio','StudyDescription'),('txtInstitucion','InstitutionName')]:getattr(d,objeto).setText(str(meta.get(clave,'No disponible')))
        self.llenar(d.tablaParametrosDICOM,pd.DataFrame(list(meta.items()),columns=['Parámetro','Valor']))
        d.tablaParametrosDICOM.resizeColumnsToContents()
        d.btnVolver.clicked.connect(d.close); d.btnCerrar.clicked.connect(d.close); d.exec_()

    def procesar(self):
        s=self.exigir(self.serie); d=VentanaProcesamiento(); resultado=[None]
        self.texto(d.lblInfoUsuario,self.nombreUsuario())
        kernel=getattr(d,'dialKernel',None) or d.spinKernel
        esDial=isinstance(kernel,QDial)
        etiquetaKernel=getattr(d,'valorKernel',None)
        kernel.setRange(1,31); kernel.setValue(3); d.dialUmbral.setRange(0,255); d.dialAngulo.setRange(-180,180)
        def plano():return s.ORIENTACIONES[d.cmbPlanoEcualizacion.currentIndex()]
        def kernelImpar():
            k=kernel.value(); return k if k%2 else k+1
        def actualizar():
            a,aspect=s.verCorte(plano(),d.spinBoxcorte.value()); self.imagen(d.lblVistaOriginal,a,aspect)
            op=d.cmbOperacion.currentIndex(); k=kernelImpar()
            d.valorAnguloLabel.setText(str(d.dialAngulo.value())+'°'); d.valorUmbral.setText(str(d.dialUmbral.value()))
            if esDial:
                if etiquetaKernel is not None: etiquetaKernel.setText(str(k))
                else: d.lblkernel.setText('Kernel: {}'.format(k))
            if op==1:a,aspect=s.verCorte(plano(),d.spinBoxcorte.value(),d.dialAngulo.value())
            elif op==2:a=s.segmentarCorte(a,d.dialUmbral.value(),k,TIPOS_BINARIZACION[d.cmbMetodoBinarizacion.currentIndex()])
            elif op==3:a=cv2.GaussianBlur(a,(k,k),0)
            elif op==4:a=cv2.Canny(a,50,150)
            elif op==5:a=s.ecualizarCorte(a)
            resultado[0]=a; self.imagen(d.lblVistaProcesada,a,aspect)
        def cambiar():
            d.spinBoxcorte.setRange(0,s.verNumeroCortes(plano())-1); actualizar()
        def guardar():
            if resultado[0] is None: raise ValueError('No hay imagen procesada para guardar')
            ruta=QFileDialog.getSaveFileName(d,'Guardar','','PNG (*.png)')[0]
            if ruta and not cv2.imwrite(ruta if ruta.endswith('.png') else ruta+'.png',resultado[0]):raise ValueError('No se pudo guardar')
        def reset():
            d.dialAngulo.setValue(0); d.dialUmbral.setValue(0); kernel.setValue(3); d.cmbMetodoBinarizacion.setCurrentIndex(0); d.cmbOperacion.setCurrentIndex(0); actualizar()
        CONTROLES = {1: [d.dialAngulo], 2: [d.dialUmbral, d.cmbMetodoBinarizacion, kernel], 3: [kernel]}
        def habilitar():
            op = d.cmbOperacion.currentIndex()
            for lista in CONTROLES.values():
                for w in lista: w.setEnabled(False)
            for w in CONTROLES.get(op, []): w.setEnabled(True)
        self.conectar(d.cmbOperacion.currentIndexChanged, habilitar)
        for sig in (d.dialAngulo.valueChanged, d.dialUmbral.valueChanged, d.cmbMetodoBinarizacion.currentIndexChanged, kernel.valueChanged):
            self.conectar(sig, actualizar)
        for sig in (d.spinBoxcorte.valueChanged,d.cmbOperacion.currentIndexChanged,d.btnAplicar.clicked):self.conectar(sig,actualizar)
        self.conectar(d.cmbPlanoEcualizacion.currentIndexChanged,cambiar); self.conectar(d.btnGuardar.clicked,guardar); self.conectar(d.btnRestablecer.clicked,reset)
        d.btnVolver.clicked.connect(d.close); d.btnCerrar.clicked.connect(d.close); habilitar(); cambiar(); d.exec_()

    def reconstruccion(self):
        from Vista.Vista import Ventana3D
        serie = self.exigir(self.serie)
        d = Ventana3D()
        self.texto(d.lblInfoUsuario,self.nombreUsuario())
        try:
            try:
                d.prepararRender(serie.verVolumen(), serie.verVoxelEscalado(), serie.verMatriz().shape)
            except ImportError:
                raise ValueError('El render 3D necesita pyvista, pyvistaqt y vtk. Instálelos con: python -m pip install -r requirements-render.txt\n'
                                 'Mientras tanto, los tres planos siguen disponibles en el visor principal.')
            self.conectar(d.btnGenerar3D.clicked, d.generarRender)
            self.conectar(d.sldOpacidad.valueChanged, d.cambiarOpacidad)
            self.conectar(d.btnRestablecer3D.clicked, d.renderizado.restablecer)
            def guardar():
                if d.renderizado.actor is None:
                    raise ValueError('Primero genere la reconstruccion')
                ext = '.vtp' if d.renderizado.superficie is not None else '.vti'
                ruta, _ = QFileDialog.getSaveFileName(d, 'Guardar modelo', '', 'Modelo (*' + ext + ')')
                if ruta:
                    if not ruta.lower().endswith(ext):
                        ruta += ext
                    d.renderizado.guardar(ruta)
            self.conectar(d.btnGuardar3D.clicked, guardar)
            d.btnVolver.clicked.connect(d.reject)
            d.pushButton.clicked.connect(d.reject)
            d.exec_()
        finally:
            d.cerrarRender()

    # ---------------- señales ----------------
    def cargarSenal(self):
        ruta=QFileDialog.getOpenFileName(self.menu,'Señales','','Señales (*.csv *.mat *.xlsx)')[0]
        if not ruta:return
        if ruta.lower().endswith('.mat'):
            self.mat=ArchivoMAT(ruta); self.csv=None; self.menu.senalesTabwidget.setCurrentIndex(2)
        else:
            self.csv=ArchivoCSV(ruta); self.mat=None; self.tabla=self.csv.verTabla().reset_index(); self.menu.senalesTabwidget.setCurrentIndex(1)
        self.menu.archivoSeleccionadoLabel.setText(Path(ruta).name); self.menu.archivoMATLabel.setText(Path(ruta).name); self.menu.estadoCargaLabel.setText('Archivo cargado')

    def info(self):
        t=self.exigir(self.csv).verTabla()
        filas=[('Filas',len(t),''),('Tiempo (ms)','{:.1f} a {:.1f}'.format(t.index.min(),t.index.max()),''),('Memoria','{:.1f} KB'.format(t.memory_usage().sum()/1024),'')]
        filas+=[(str(col),int(t[col].notna().sum()),str(t[col].dtype)) for col in t.columns]
        self.llenar(self.menu.tablaResultadosCSV,pd.DataFrame(filas,columns=['Campo','Valor / No nulos','Tipo']))
    def describe(self):
        c=self.exigir(self.csv)
        self.llenar(self.menu.tablaResultadosCSV,c.verTabla()[c.verCanales()].describe().round(4).reset_index().rename(columns={'index':'Estadístico'}))

    def figura(self,label):
        """Dibuja en el marco completo de Designer (el QLabel solo es un texto marcador de 35 px de alto)."""
        marco=label.parentWidget() or label
        anterior=getattr(marco,'_canvas',None)
        if anterior is not None:marco.layout().removeWidget(anterior); anterior.deleteLater()
        label.hide()
        if marco.layout() is None:
            lay=QVBoxLayout(marco); lay.setContentsMargins(6,6,6,6)
        fig=Figure(figsize=(6,4),layout='constrained'); canvas=FigureCanvasQTAgg(fig); marco.layout().addWidget(canvas); marco._canvas=canvas
        return fig,canvas

    def graficasCSV(self):
        c=self.exigir(self.csv); d=VentanaCSV(); self.texto(d.usuarioCSVLabel,self.nombreUsuario())
        combos=[d.canalStemComboBox,d.canalHistogramaComboBox,d.columnaXScatterComboBox,d.columnaYScatterComboBox,d.canalIzquierdoComboBox,d.canalDerechoComboBox]
        canales=c.verCanales()
        for combo in combos:combo.addItems(canales)
        if len(canales)>1:   # por defecto dos canales distintos para scatter y diferencia
            d.columnaYScatterComboBox.setCurrentIndex(1); d.canalDerechoComboBox.setCurrentIndex(1)
        unidad='s' if float(np.abs(c.verTabla().index.values).max())<=5 else 'ms'   # el tiempo del archivo puede venir en s o en ms
        def graficar(tipo):
            labels=[d.mensajeGraficaStemLabel,d.mensajeGraficaHistogramaLabel,d.mensajeGraficaScatterLabel,d.mensajeGraficaDiferenciaLabel]; fig,canvas=self.figura(labels[tipo])
            conds=c.verCondiciones(); sel=[x.currentText() for x in combos]
            if tipo==3:
                c.diferenciaInterhemisferica(sel[4],sel[5],'Diferencia'); self.tabla=c.verTabla().reset_index()
            if tipo==0:
                # Un stem por condición, todos con la misma escala y la línea vertical en t = 0
                ejes=np.atleast_1d(fig.subplots(len(conds),1,sharex=True,sharey=True))
                for ax,cond in zip(ejes,conds):
                    t=c.filtrarCondicion(cond); st=ax.stem(t.index,t[sel[0]],basefmt=' ')
                    st.markerline.set_markersize(2.5); st.stemlines.set_linewidth(.6)
                    ax.axvline(0,color='red',linestyle='--',label='t = 0 {}'.format(unidad)); ax.set_title('Condición {}'.format(cond),fontsize=8,pad=2)
                    ax.tick_params(labelsize=7); ax.legend(loc='upper right',fontsize=6)
                ejes[-1].set_xlabel('Tiempo ({})'.format(unidad),fontsize=8); fig.supylabel('Amplitud (µV)',fontsize=8); fig.suptitle('Stem del canal {} por condición'.format(sel[0]),fontsize=10)
            else:
                ax=fig.add_subplot(111)
                for cond in conds:
                    t=c.filtrarCondicion(cond); nombre='Condición {}'.format(cond)
                    if tipo==1:ax.hist(t[sel[1]],bins=30,alpha=.5,label=nombre)
                    elif tipo==2:ax.scatter(t[sel[2]],t[sel[3]],s=5,label=nombre)
                    else:ax.plot(t.index,t['Diferencia'],label=nombre)
                if tipo==1:ax.set_title('Histograma del canal {} por condición'.format(sel[1])); ax.set_xlabel('Amplitud (µV)'); ax.set_ylabel('Frecuencia')
                elif tipo==2:ax.set_title('Scatter {} vs {}'.format(sel[2],sel[3])); ax.set_xlabel('{} (µV)'.format(sel[2])); ax.set_ylabel('{} (µV)'.format(sel[3]))
                else:ax.set_title('Diferencia interhemisférica {} - {}'.format(sel[4],sel[5])); ax.set_xlabel('Tiempo ({})'.format(unidad)); ax.set_ylabel('Amplitud (µV)')
                ax.legend(fontsize=8)
            canvas.draw()
        for i,b in enumerate([d.generarStemButton,d.generarHistogramaButton,d.generarScatterButton,d.calcularDiferenciaButton]):self.conectar(b.clicked,lambda i=i:graficar(i))
        d.exec_()

    def graficasMAT(self):
        m=self.exigir(self.mat); d=VentanaMAT(); self.texto(d.usuarioMATLabel,self.nombreUsuario())
        combos=[d.canal1MATComboBox,d.canal2MATComboBox,d.canal3MATComboBox,d.canal4MATComboBox]; maximo=getattr(d,'rangoMaximoMATSpinBox',None) or d.spinBox_2
        d.claveMATComboBox.addItems(m.verLlaves())
        checks=[getattr(d,n,None) for n in ('checkSumaMAT','checkRestaMAT','checkMultiplicacionMAT')]
        usaChecks=all(c is not None for c in checks)
        if usaChecks:
            checks[0].setChecked(True)
            def exclusivo(actual):
                def f(marcado):
                    if marcado:
                        for otro in checks:
                            if otro is not actual: otro.setChecked(False)
                    elif not any(o.isChecked() for o in checks): actual.setChecked(True)
                return f
            for chk in checks: chk.toggled.connect(exclusivo(chk))
        else:d.operacionMATComboBox.addItems(OPERACIONES_MAT)
        for combo in (d.eje1MATComboBox,d.eje2MATComboBox):combo.addItems(['0','1','2'])
        d.eje2MATComboBox.setCurrentIndex(1)
        def llave():
            for combo in combos:combo.clear()
            m.cargarLlave(d.claveMATComboBox.currentText()); a=m.convertir2D()
            for i,combo in enumerate(combos):combo.addItems([str(j) for j in range(a.shape[0])]); combo.setCurrentIndex(min(i,a.shape[0]-1))
            for spin in (d.rangoMinimoMATSpinBox,maximo):spin.setRange(0,a.shape[1]-1)
            maximo.setValue(min(249,a.shape[1]-1))
        def operaciones():
            if usaChecks:op=[i for i,b in enumerate(checks) if b.isChecked()][0]
            else:op=d.operacionMATComboBox.currentIndex()
            nombre=OPERACIONES_MAT[op]
            m.cargarLlave(d.claveMATComboBox.currentText()); canales=[int(c.currentText()) for c in combos]; t,a,r=m.operarCanales([suma,resta,multiplicacion][op],canales,d.rangoMinimoMATSpinBox.value(),maximo.value()); fig,canvas=self.figura(d.mensajeGraficasMATLabel)
            ax1,ax2=fig.subplots(2,1,sharex=True,gridspec_kw={'height_ratios':[3,2]})
            sep=1.2*max(float(np.ptp(x)) for x in a) or 1.0   # separación vertical para que los 4 canales no se tapen
            for i in range(4):ax1.plot(t,a[i]-i*sep,linewidth=.8,label='Canal '+str(canales[i]))
            ax1.set_yticks([-i*sep for i in range(4)]); ax1.set_yticklabels(['Canal '+str(c) for c in canales],fontsize=6)
            ax1.set_ylabel('Amplitud (µV)',fontsize=7); ax1.set_title('Canales seleccionados (separados)',fontsize=8,pad=2); ax1.legend(loc='upper right',fontsize=6,ncol=4)
            ax2.plot(t,r,color='tab:red',linewidth=.8,label=nombre); ax2.set_title('Resultado: {} de los canales {}'.format(nombre.lower(),canales),fontsize=8,pad=2)
            ax2.set_xlabel('Tiempo (s)',fontsize=7); ax2.set_ylabel('Amplitud (µV⁴)' if op==2 else 'Amplitud (µV)',fontsize=7); ax2.legend(loc='upper right',fontsize=6)
            for ax in (ax1,ax2):ax.tick_params(labelsize=6)
            canvas.draw()
        def estadistica():
            e1,e2=int(d.eje1MATComboBox.currentText()),int(d.eje2MATComboBox.currentText())
            m.cargarLlave(d.claveMATComboBox.currentText()); a,b=m.estadisticos3D(e1,e2)
            self.texto(d.resultadoMediaMATLabel,'Media: forma {}'.format(a.shape)); self.texto(d.resultadoDesviacionMATLabel,'Desviación: forma {}'.format(b.shape))
            QMessageBox.information(d,'Forma del resultado','Promedio y desviación sobre los ejes {} y {}.\nForma del vector resultante: {}'.format(e1,e2,a.shape))
            fig,canvas=self.figura(d.mensajeGraficasEstadisticaMATLabel); ax=fig.add_subplot(111); ax.boxplot([a,b]); ax.set_xticks([1,2]); ax.set_xticklabels(['Promedio','Desviación estándar'])
            ax.set_ylabel('Amplitud (µV)',fontsize=8); ax.tick_params(labelsize=8); ax.set_title('Promedio y desviación estándar a lo largo de los ejes {} y {}'.format(e1,e2),fontsize=9); canvas.draw()
        self.conectar(d.claveMATComboBox.activated,llave); self.conectar(d.generarOperacionesMATButton.clicked,operaciones); self.conectar(d.calcularEstadisticaMATButton.clicked,estadistica)
        if d.claveMATComboBox.count():
            try:llave()
            except ValueError:pass
        d.exec_()

    # ---------------- tablas ----------------
    def importarTabla(self):
        ruta=QFileDialog.getOpenFileName(self.menu,'Tabla','','Tablas (*.csv *.xlsx)')[0]
        if ruta:self.tabla=DatosTabulares(ruta).verTabla(); QMessageBox.information(self.menu,'Tabla',str(self.tabla.head()))
    def exportar(self):
        tabla=self.exigir(self.tabla); ruta=QFileDialog.getSaveFileName(self.menu,'Exportar','','CSV (*.csv);;Excel (*.xlsx)')[0]
        if ruta:exportarTabla(tabla,ruta)
    def guardarTabla(self):
        i=self.db.guardarTabla(self.usuario[0],self.exigir(self.tabla)); QMessageBox.information(self.menu,'SQL','Registro '+str(i))
    def recuperarTabla(self):
        ids=self.db.verTablas(self.usuario[0])
        if not ids:raise ValueError('Todavía no hay tablas guardadas en la base de datos')
        i,ok=QInputDialog.getItem(self.menu,'SQL','Registro',list(map(str,ids)),0,False)
        if ok and i:self.tabla=self.db.recuperarTabla(self.usuario[0],int(i)); QMessageBox.information(self.menu,'SQL',str(self.tabla.head()))