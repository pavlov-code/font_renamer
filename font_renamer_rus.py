#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# font_renamer_rus.py

"""
Утилита для переименования файлов шрифтов (TTF, OTF) на основе их внутренних метаданных.

Описание:
    Скрипт рекурсивно обходит выбранную папку, находит все файлы с расширениями .ttf и .otf,
    из каждого файла извлекает название семейства шрифта, его версию и стиль (например, Regular, Bold).
    Затем создаёт копию оригинального файла с новым именем по шаблону:
        Семейство_Версия_Стиль.расширение
    Все пробелы заменяются на подчёркивания, а любые «небезопасные» символы (включая ; : & $ # @ и т.п.)
    заменяются на '_' для полной совместимости с Windows 11. При совпадении имени с существующим файлом
    добавляется числовой суффикс (_1, _2, ...).

    Новая возможность: выбор действия с оригинальным файлом после создания копии:
        • НЕТ (по умолчанию) – оригинал остаётся.
        • ДА – оригинал удаляется (безвозвратно, не в корзину).

    Графический интерфейс (PyQt5) позволяет:
        • Выбрать папку с помощью кнопки «Обзор».
        • Увидеть количество найденных TTF/OTF файлов.
        • Выбрать режим удаления оригиналов.
        • Запустить или отменить обработку в отдельном потоке (интерфейс не зависает).
        • Наблюдать прогресс в виде прогресс-бара, текстовой строки с оставшимся временем (ETA).
        • Просматривать детальный лог с временными метками и сообщениями об ошибках.
        • По окончании получить статистику (всего, успешно, ошибок, затраченное время).

Требования и установка:
    Для работы необходим Python версии 3.6 или выше.
    Установите требуемые библиотеки с помощью pip (запустите в терминале / PowerShell):

        pip install PyQt5 fonttools

Запуск:
    Откройте командную строку (cmd) или PowerShell, перейдите в папку со скриптом и выполните:

        python font_renamer_rus.py

    Или запустите двойным щелчком мыши по файлу, если Python ассоциирован с .py.

Примечания:
    • Скрипт обрабатывает только файлы с расширениями .ttf и .otf (регистр не важен).
    • Для чтения метаданных используется библиотека fontTools, которая поддерживает большинство шрифтов.
    • Если шрифт повреждён или не содержит нужных полей, в лог записывается ошибка, обработка продолжается.
    • Имена файлов могут быть урезаны до 50 символов для семейства, 30 для версии и 40 для стиля.
    • Копии создаются в тех же папках, где находятся оригиналы (рядом с исходными файлами).
    • Удаление файлов необратимо (минуя корзину), используйте эту опцию с осторожностью.

Автор:  Петрович
Дата:   2026
Версия: 3.0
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
# Вспомогательные функции для работы со шрифтами
# ----------------------------------------------------------------------

def safe_filename_part(text: str, max_len: int = 50) -> str:
    """
    Очищает строку для использования в имени файла Windows.
    Оставляет только буквы (латиница + кириллица), цифры, . _ -
    Пробелы заменяет на _, остальные символы -> _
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
# Рабочий поток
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
                self.log.emit("Операция прервана пользователем.", False)
                break

            file_name = os.path.basename(src_path)
            self.log.emit(f"Обработка: {file_name}", False)

            try:
                # Извлечение метаданных
                metadata = get_font_metadata(src_path)
                ext = Path(src_path).suffix.lower()
                new_name = build_new_filename(metadata, ext)
                dst_dir = os.path.dirname(src_path)
                # Создание копии с новым именем
                dst_path = copy_with_unique_name(src_path, dst_dir, new_name)
                self.log.emit(f"  -> создана копия: {os.path.basename(dst_path)}", False)
                processed += 1

                # Удаление оригинала, если выбран соответствующий режим
                if self.delete_original:
                    try:
                        os.remove(src_path)
                        self.log.emit(f"  -> оригинал удалён: {file_name}", False)
                        deleted += 1
                    except Exception as del_err:
                        delete_failures += 1
                        self.log.emit(f"  ОШИБКА при удалении оригинала {file_name}: {str(del_err)}", True)

            except Exception as e:
                errors += 1
                self.log.emit(f"  ОШИБКА при обработке {file_name}: {str(e)}", True)

            current = idx + 1
            self.progress.emit(current, self.total)

            elapsed = time.time() - start_time
            if current > 0:
                avg_time = elapsed / current
                remaining = (self.total - current) * avg_time
                eta_str = time.strftime("%H:%M:%S", time.gmtime(remaining))
                status_text = f"Обработано {current} из {self.total}  |  Осталось ~ {eta_str}"
            else:
                status_text = f"Обработано {current} из {self.total}"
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
# Главное окно GUI
# ----------------------------------------------------------------------

class FontRenamerGUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Переименователь шрифтов (копирование / удаление)")
        self.setMinimumSize(700, 550)
        self.worker = None
        self.font_files = []
        self.init_ui()

    def init_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)

        # Строка выбора папки
        folder_layout = QtWidgets.QHBoxLayout()
        self.folder_edit = QtWidgets.QLineEdit()
        self.folder_edit.setPlaceholderText("Выберите папку со шрифтами...")
        self.browse_btn = QtWidgets.QPushButton("Обзор")
        self.browse_btn.clicked.connect(self.browse_folder)
        folder_layout.addWidget(self.folder_edit)
        folder_layout.addWidget(self.browse_btn)
        layout.addLayout(folder_layout)

        self.count_label = QtWidgets.QLabel("Файлов шрифтов (TTF/OTF): 0")
        layout.addWidget(self.count_label)

        # Радиокнопки выбора действия с оригиналом
        delete_group = QtWidgets.QGroupBox("Удалять оригинальные файлы после создания копии?")
        delete_layout = QtWidgets.QHBoxLayout()
        self.radio_no = QtWidgets.QRadioButton("Нет (оставить оригинал)")
        self.radio_no.setChecked(True)  # по умолчанию не удаляем
        self.radio_yes = QtWidgets.QRadioButton("Да (удалить оригинал)")
        delete_layout.addWidget(self.radio_no)
        delete_layout.addWidget(self.radio_yes)
        delete_group.setLayout(delete_layout)
        layout.addWidget(delete_group)

        # Кнопки управления
        btn_layout = QtWidgets.QHBoxLayout()
        self.start_btn = QtWidgets.QPushButton("Запустить обработку")
        self.start_btn.clicked.connect(self.start_processing)
        self.start_btn.setEnabled(False)
        self.cancel_btn = QtWidgets.QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.cancel_processing)
        self.cancel_btn.setEnabled(False)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        # Прогресс-бар
        self.progress_bar = QtWidgets.QProgressBar()
        layout.addWidget(self.progress_bar)

        # Статусная строка (текстовый прогресс)
        self.status_label = QtWidgets.QLabel("Готов к работе.")
        layout.addWidget(self.status_label)

        # Лог операций
        self.log_text = QtWidgets.QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QtGui.QFont("Courier New", 9))
        layout.addWidget(self.log_text)

    def browse_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Выберите папку со шрифтами")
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
        self.count_label.setText(f"Файлов шрифтов (TTF/OTF): {count}")
        self.start_btn.setEnabled(count > 0)
        if count == 0:
            self.log_message("Не найдено файлов TTF/OTF в выбранной папке.", True)

    def start_processing(self):
        if not self.font_files:
            self.log_message("Нет файлов для обработки.", True)
            return

        delete_original = self.radio_yes.isChecked()

        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.browse_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_text.clear()
        self.log_message(f"Начат процесс. Всего файлов: {len(self.font_files)}", False)
        self.log_message(f"Режим удаления оригиналов: {'ДА' if delete_original else 'НЕТ'}", False)

        self.worker = FontWorker(self.font_files, delete_original)
        self.worker.progress.connect(self.update_progress)
        self.worker.status.connect(self.status_label.setText)
        self.worker.log.connect(self.log_message)
        self.worker.finished_processing.connect(self.on_finished)
        self.worker.start()

    def cancel_processing(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.log_message("Отмена операции...", False)
            self.cancel_btn.setEnabled(False)

    def update_progress(self, current: int, total: int):
        percent = int(current / total * 100) if total > 0 else 0
        self.progress_bar.setValue(percent)

    def log_message(self, msg: str, is_error: bool = False):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prefix = "[ОШИБКА]" if is_error else "[INFO]"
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
        self.log_message("СТАТИСТИКА:", False)
        self.log_message(f"  Всего файлов в папке: {total}", False)
        self.log_message(f"  Успешно обработано (создано копий): {processed}", False)
        if delete_mode:
            self.log_message(f"  Удалено оригиналов: {deleted}", False)
            if delete_failures > 0:
                self.log_message(f"  Ошибок при удалении: {delete_failures}", True)
        self.log_message(f"  Ошибок обработки: {errors}", False)
        self.log_message(f"  Затрачено времени: {elapsed:.2f} секунд", False)
        if interrupted:
            self.log_message("  Статус: прервано пользователем", False)
        else:
            self.log_message("  Статус: завершено успешно", False)
        self.log_message("=" * 50, False)

        self.status_label.setText(f"Готов. Обработано {processed} из {total}, ошибок {errors}.")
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