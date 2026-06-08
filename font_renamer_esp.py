#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# font_renamer_esp.py

"""
Utilidad para renombrar archivos de fuentes (TTF, OTF) basándose en sus metadatos internos.

Descripción:
    Este script recorre recursivamente la carpeta seleccionada, encuentra todos los archivos con extensiones .ttf y .otf,
    extrae de cada archivo el nombre de la familia, la versión y el estilo (por ejemplo, Regular, Bold).
    Luego crea una copia del archivo original con un nuevo nombre siguiendo la plantilla:
        Familia_Versión_Estilo.extensión
    Los espacios se reemplazan por guiones bajos, y cualquier carácter "no seguro" (incluyendo ; : & $ # @ etc.)
    se reemplaza por '_' para total compatibilidad con Windows 11. Si el nombre ya existe,
    se añade un sufijo numérico (_1, _2, ...).

    Nueva característica: elegir la acción con el archivo original después de copiar:
        • NO (por defecto) – conservar el original.
        • SÍ – eliminar el original (permanentemente, no va a la Papelera).

    La interfaz gráfica (PyQt5) permite:
        • Seleccionar una carpeta con el botón "Elegir".
        • Ver la cantidad de archivos TTF/OTF encontrados.
        • Elegir el modo de eliminación de originales.
        • Iniciar o cancelar el procesamiento en un hilo separado (la interfaz no se congela).
        • Observar el progreso mediante una barra de progreso y una línea de texto con tiempo restante estimado (ETA).
        • Ver un registro detallado con marcas de tiempo y mensajes de error.
        • Obtener estadísticas al finalizar (total, exitosos, errores, tiempo empleado).

Requisitos e instalación:
    Se necesita Python versión 3.6 o superior.
    Instale las bibliotecas requeridas con pip (ejecute en terminal / PowerShell):

        pip install PyQt5 fonttools

Ejecución:
    Abra una línea de comandos (cmd) o PowerShell, vaya a la carpeta del script y ejecute:

        python font_renamer_esp.py

    O haga doble clic en el archivo si Python está asociado con .py.

Notas:
    • El script solo procesa archivos con extensiones .ttf y .otf (sin distinción de mayúsculas).
    • Utiliza la biblioteca fontTools para leer metadatos, compatible con la mayoría de fuentes.
    • Si una fuente está dañada o carece de campos necesarios, se registra un error y el procesamiento continúa.
    • Los nombres de archivo se recortan a 50 caracteres para la familia, 30 para la versión y 40 para el estilo.
    • Las copias se crean en la misma carpeta que los originales (junto a los archivos fuente).
    • La eliminación de archivos es permanente (no pasa por la Papelera), use esta opción con precaución.

Autor:   Petrovich
Fecha:   2026
Versión: 3.0 (Español)
"""

import sys
import os
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

from PyQt5 import QtWidgets, QtCore, QtGui
from fontTools.ttLib import TTFont


# ----------------------------------------------------------------------
# Funciones auxiliares para el procesamiento de fuentes
# ----------------------------------------------------------------------

def safe_filename_part(text: str, max_len: int = 50) -> str:
    """
    Limpia una cadena para usarla en un nombre de archivo de Windows.
    Solo mantiene letras (latín + cirílico), dígitos, . _ -
    Reemplaza espacios por _, el resto de caracteres -> _
    """
    if not text:
        return "unknown"

    allowed = set(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
        "0123456789._-"
    )
    cleaned = ''.join(ch if ch in allowed else '_' for ch in text)
    cleaned = cleaned.replace(' ', '_')
    cleaned = cleaned.strip('._')
    if not cleaned:
        cleaned = "unknown"
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len]
    return cleaned


def get_font_metadata(filepath: str) -> dict:
    font = TTFont(filepath)
    try:
        name_table = font['name']
        def get_name_id(pid, eid, name_id):
            for record in name_table.names:
                if record.platformID == pid and record.platEncID == eid and record.nameID == name_id:
                    return record.toUnicode()
            return None

        family = get_name_id(3, 1, 1) or get_name_id(1, 0, 1) or "unknown"
        subfamily = get_name_id(3, 1, 2) or get_name_id(1, 0, 2) or ""
        version_raw = get_name_id(3, 1, 5) or get_name_id(1, 0, 5) or "0.0"

        if version_raw.lower().startswith("version "):
            version_raw = version_raw[8:]
        version_raw = version_raw.strip()
        if not version_raw:
            version_raw = "0.0"

        return {"family": family, "subfamily": subfamily, "version": version_raw}
    finally:
        font.close()


def build_new_filename(metadata: dict, original_ext: str) -> str:
    family = safe_filename_part(metadata["family"], 50)
    version = safe_filename_part(metadata["version"], 30)
    subfamily = safe_filename_part(metadata["subfamily"], 40)
    if not subfamily or subfamily == "unknown":
        subfamily = "regular"
    parts = [family, version, subfamily]
    base_name = "_".join(parts)
    base_name = re.sub(r'_+', '_', base_name)
    return f"{base_name}{original_ext}"


def copy_with_unique_name(src_path: str, dst_dir: str, desired_name: str) -> str:
    stem = Path(desired_name).stem
    ext = Path(desired_name).suffix
    counter = 1
    dst_path = os.path.join(dst_dir, desired_name)
    while os.path.exists(dst_path):
        new_stem = f"{stem}_{counter}"
        dst_path = os.path.join(dst_dir, f"{new_stem}{ext}")
        counter += 1
    shutil.copy2(src_path, dst_path)
    return dst_path


# ----------------------------------------------------------------------
# Hilo de trabajo (Worker)
# ----------------------------------------------------------------------

class FontWorker(QtCore.QThread):
    progress = QtCore.pyqtSignal(int, int)
    status = QtCore.pyqtSignal(str)
    log = QtCore.pyqtSignal(str, bool)
    finished_processing = QtCore.pyqtSignal(dict)

    def __init__(self, font_files, delete_original, parent=None):
        super().__init__(parent)
        self.font_files = font_files
        self.total = len(font_files)
        self.delete_original = delete_original
        self._is_running = True

    def stop(self):
        self._is_running = False

    def run(self):
        start_time = time.time()
        processed = 0
        errors = 0
        deleted = 0
        delete_failures = 0

        for idx, src_path in enumerate(self.font_files):
            if not self._is_running:
                self.log.emit("Operación cancelada por el usuario.", False)
                break

            file_name = os.path.basename(src_path)
            self.log.emit(f"Procesando: {file_name}", False)

            try:
                # Extraer metadatos
                metadata = get_font_metadata(src_path)
                ext = Path(src_path).suffix.lower()
                new_name = build_new_filename(metadata, ext)
                dst_dir = os.path.dirname(src_path)
                # Crear copia con nuevo nombre
                dst_path = copy_with_unique_name(src_path, dst_dir, new_name)
                self.log.emit(f"  -> copia creada: {os.path.basename(dst_path)}", False)
                processed += 1

                # Eliminar original si está seleccionado
                if self.delete_original:
                    try:
                        os.remove(src_path)
                        self.log.emit(f"  -> original eliminado: {file_name}", False)
                        deleted += 1
                    except Exception as del_err:
                        delete_failures += 1
                        self.log.emit(f"  ERROR al eliminar original {file_name}: {str(del_err)}", True)

            except Exception as e:
                errors += 1
                self.log.emit(f"  ERROR al procesar {file_name}: {str(e)}", True)

            current = idx + 1
            self.progress.emit(current, self.total)

            elapsed = time.time() - start_time
            if current > 0:
                avg_time = elapsed / current
                remaining = (self.total - current) * avg_time
                eta_str = time.strftime("%H:%M:%S", time.gmtime(remaining))
                status_text = f"Procesados {current} de {self.total}  |  Restante ~ {eta_str}"
            else:
                status_text = f"Procesados {current} de {self.total}"
            self.status.emit(status_text)

        total_time = time.time() - start_time
        stats = {
            "total": self.total,
            "processed": processed,
            "errors": errors,
            "deleted": deleted,
            "delete_failures": delete_failures,
            "skipped": 0,
            "time_sec": total_time,
            "interrupted": not self._is_running,
            "delete_mode": self.delete_original
        }
        self.finished_processing.emit(stats)


# ----------------------------------------------------------------------
# Ventana principal GUI
# ----------------------------------------------------------------------

class FontRenamerGUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Renombrador de fuentes (copiar / eliminar)")
        self.setMinimumSize(700, 550)
        self.worker = None
        self.font_files = []
        self.init_ui()

    def init_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)

        # Línea para seleccionar carpeta
        folder_layout = QtWidgets.QHBoxLayout()
        self.folder_edit = QtWidgets.QLineEdit()
        self.folder_edit.setPlaceholderText("Seleccione la carpeta con fuentes...")
        self.browse_btn = QtWidgets.QPushButton("Elegir")
        self.browse_btn.clicked.connect(self.browse_folder)
        folder_layout.addWidget(self.folder_edit)
        folder_layout.addWidget(self.browse_btn)
        layout.addLayout(folder_layout)

        self.count_label = QtWidgets.QLabel("Archivos de fuentes (TTF/OTF): 0")
        layout.addWidget(self.count_label)

        # Botones de radio para elegir acción con originales
        delete_group = QtWidgets.QGroupBox("¿Eliminar archivos originales después de copiar?")
        delete_layout = QtWidgets.QHBoxLayout()
        self.radio_no = QtWidgets.QRadioButton("No (conservar original)")
        self.radio_no.setChecked(True)  # por defecto no eliminar
        self.radio_yes = QtWidgets.QRadioButton("Sí (eliminar original)")
        delete_layout.addWidget(self.radio_no)
        delete_layout.addWidget(self.radio_yes)
        delete_group.setLayout(delete_layout)
        layout.addWidget(delete_group)

        # Botones de control
        btn_layout = QtWidgets.QHBoxLayout()
        self.start_btn = QtWidgets.QPushButton("Iniciar procesamiento")
        self.start_btn.clicked.connect(self.start_processing)
        self.start_btn.setEnabled(False)
        self.cancel_btn = QtWidgets.QPushButton("Cancelar")
        self.cancel_btn.clicked.connect(self.cancel_processing)
        self.cancel_btn.setEnabled(False)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        # Barra de progreso
        self.progress_bar = QtWidgets.QProgressBar()
        layout.addWidget(self.progress_bar)

        # Etiqueta de estado (progreso textual)
        self.status_label = QtWidgets.QLabel("Listo.")
        layout.addWidget(self.status_label)

        # Área de registro (log)
        self.log_text = QtWidgets.QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QtGui.QFont("Courier New", 9))
        layout.addWidget(self.log_text)

    def browse_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Seleccione la carpeta con fuentes")
        if folder:
            self.folder_edit.setText(folder)
            self.scan_fonts(folder)

    def scan_fonts(self, folder: str):
        extensions = {'.ttf', '.otf'}
        self.font_files = []
        for root, dirs, files in os.walk(folder):
            for f in files:
                if Path(f).suffix.lower() in extensions:
                    self.font_files.append(os.path.join(root, f))
        count = len(self.font_files)
        self.count_label.setText(f"Archivos de fuentes (TTF/OTF): {count}")
        self.start_btn.setEnabled(count > 0)
        if count == 0:
            self.log_message("No se encontraron archivos TTF/OTF en la carpeta seleccionada.", True)

    def start_processing(self):
        if not self.font_files:
            self.log_message("No hay archivos para procesar.", True)
            return

        delete_original = self.radio_yes.isChecked()

        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.browse_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_text.clear()
        self.log_message(f"Procesamiento iniciado. Total de archivos: {len(self.font_files)}", False)
        self.log_message(f"Modo de eliminación de originales: {'SÍ' if delete_original else 'NO'}", False)

        self.worker = FontWorker(self.font_files, delete_original)
        self.worker.progress.connect(self.update_progress)
        self.worker.status.connect(self.status_label.setText)
        self.worker.log.connect(self.log_message)
        self.worker.finished_processing.connect(self.on_finished)
        self.worker.start()

    def cancel_processing(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.log_message("Cancelando operación...", False)
            self.cancel_btn.setEnabled(False)

    def update_progress(self, current: int, total: int):
        percent = int(current / total * 100) if total > 0 else 0
        self.progress_bar.setValue(percent)

    def log_message(self, msg: str, is_error: bool = False):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prefix = "[ERROR]" if is_error else "[INFO]"
        formatted = f"{timestamp} {prefix} {msg}"
        self.log_text.append(formatted)
        cursor = self.log_text.textCursor()
        cursor.movePosition(QtGui.QTextCursor.End)
        self.log_text.setTextCursor(cursor)

    def on_finished(self, stats: dict):
        self.cancel_btn.setEnabled(False)
        self.browse_btn.setEnabled(True)
        self.start_btn.setEnabled(True)

        total = stats["total"]
        processed = stats["processed"]
        errors = stats["errors"]
        deleted = stats.get("deleted", 0)
        delete_failures = stats.get("delete_failures", 0)
        elapsed = stats["time_sec"]
        interrupted = stats["interrupted"]
        delete_mode = stats.get("delete_mode", False)

        self.log_message("=" * 50, False)
        self.log_message("ESTADÍSTICAS:", False)
        self.log_message(f"  Total de archivos en la carpeta: {total}", False)
        self.log_message(f"  Procesados correctamente (copias creadas): {processed}", False)
        if delete_mode:
            self.log_message(f"  Originales eliminados: {deleted}", False)
            if delete_failures > 0:
                self.log_message(f"  Errores al eliminar: {delete_failures}", True)
        self.log_message(f"  Errores de procesamiento: {errors}", False)
        self.log_message(f"  Tiempo transcurrido: {elapsed:.2f} segundos", False)
        if interrupted:
            self.log_message("  Estado: cancelado por el usuario", False)
        else:
            self.log_message("  Estado: finalizado correctamente", False)
        self.log_message("=" * 50, False)

        self.status_label.setText(f"Listo. Procesados {processed} de {total}, errores {errors}.")
        if errors > 0 or delete_failures > 0:
            self.status_label.setStyleSheet("color: orange;")
        else:
            self.status_label.setStyleSheet("")
        self.worker = None


def main():
    app = QtWidgets.QApplication(sys.argv)
    win = FontRenamerGUI()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()