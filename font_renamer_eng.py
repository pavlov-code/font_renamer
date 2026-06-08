#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# font_renamer_eng.py

"""
Font Renamer Utility (TTF, OTF) based on internal metadata.

Description:
    This script recursively scans a selected folder, finds all .ttf and .otf files,
    extracts the font family name, version, and style (e.g., Regular, Bold) from each file.
    It then creates a copy of the original file with a new name following the template:
        Family_Version_Style.extension
    Spaces are replaced with underscores, and any "unsafe" characters (including ; : & $ # @ etc.)
    are replaced with '_' for full Windows 11 compatibility. If the target name already exists,
    a numeric suffix (_1, _2, ...) is added.

    New feature: choose what to do with the original file after copying:
        • NO (default) – keep the original file.
        • YES – delete the original file (permanently, not to Recycle Bin).

    The PyQt5 graphical interface allows you to:
        • Choose a folder using the "Browse" button.
        • See the number of TTF/OTF files found.
        • Select the delete mode via radio buttons.
        • Start or cancel processing in a separate thread (the interface does not freeze).
        • Monitor progress via a progress bar and a text line with estimated remaining time (ETA).
        • View detailed logs with timestamps and error messages.
        • Get statistics after completion (total, successful, errors, elapsed time, deletions).

Requirements and Installation:
    Python 3.6 or higher is required.
    Install the required libraries using pip (run in terminal / PowerShell):

        pip install PyQt5 fonttools

Running:
    Open a command prompt (cmd) or PowerShell, navigate to the script folder, and run:

        python font_renamer_eng.py

    Or double-click the file if Python is associated with .py.

Notes:
    • The script only processes files with .ttf and .otf extensions (case-insensitive).
    • It uses the fontTools library to read metadata, which supports most fonts.
    • If a font is corrupted or lacks required fields, an error is logged and processing continues.
    • File name parts are truncated to 50 characters for family, 30 for version, and 40 for style.
    • Copies are created in the same folder as the original files.
    • Deleting originals is permanent (bypasses Recycle Bin), use with caution.

Author:   Petrovich
Date:     2026
Version:  3.0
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
# Helper functions for font processing
# ----------------------------------------------------------------------

def safe_filename_part(text: str, max_len: int = 50) -> str:
    """
    Cleans a string for use in a Windows filename.
    Keeps only letters (Latin + Cyrillic), digits, . _ -
    Replaces spaces with _, all other characters -> _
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
# Worker thread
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
                self.log.emit("Operation cancelled by user.", False)
                break

            file_name = os.path.basename(src_path)
            self.log.emit(f"Processing: {file_name}", False)

            try:
                # Extract metadata
                metadata = get_font_metadata(src_path)
                ext = Path(src_path).suffix.lower()
                new_name = build_new_filename(metadata, ext)
                dst_dir = os.path.dirname(src_path)
                # Create copy with new name
                dst_path = copy_with_unique_name(src_path, dst_dir, new_name)
                self.log.emit(f"  -> created copy: {os.path.basename(dst_path)}", False)
                processed += 1

                # Delete original if option is set
                if self.delete_original:
                    try:
                        os.remove(src_path)
                        self.log.emit(f"  -> original deleted: {file_name}", False)
                        deleted += 1
                    except Exception as del_err:
                        delete_failures += 1
                        self.log.emit(f"  ERROR deleting original {file_name}: {str(del_err)}", True)

            except Exception as e:
                errors += 1
                self.log.emit(f"  ERROR processing {file_name}: {str(e)}", True)

            current = idx + 1
            self.progress.emit(current, self.total)

            elapsed = time.time() - start_time
            if current > 0:
                avg_time = elapsed / current
                remaining = (self.total - current) * avg_time
                eta_str = time.strftime("%H:%M:%S", time.gmtime(remaining))
                status_text = f"Processed {current} of {self.total}  |  Remaining ~ {eta_str}"
            else:
                status_text = f"Processed {current} of {self.total}"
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
# Main GUI Window
# ----------------------------------------------------------------------

class FontRenamerGUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Font Renamer (Copy / Delete)")
        self.setMinimumSize(700, 550)
        self.worker = None
        self.font_files = []
        self.init_ui()

    def init_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)

        # Folder selection row
        folder_layout = QtWidgets.QHBoxLayout()
        self.folder_edit = QtWidgets.QLineEdit()
        self.folder_edit.setPlaceholderText("Select folder with fonts...")
        self.browse_btn = QtWidgets.QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_folder)
        folder_layout.addWidget(self.folder_edit)
        folder_layout.addWidget(self.browse_btn)
        layout.addLayout(folder_layout)

        self.count_label = QtWidgets.QLabel("Font files (TTF/OTF): 0")
        layout.addWidget(self.count_label)

        # Radio buttons for delete option
        delete_group = QtWidgets.QGroupBox("Delete original files after copying?")
        delete_layout = QtWidgets.QHBoxLayout()
        self.radio_no = QtWidgets.QRadioButton("No (keep original)")
        self.radio_no.setChecked(True)  # default: do not delete
        self.radio_yes = QtWidgets.QRadioButton("Yes (delete original)")
        delete_layout.addWidget(self.radio_no)
        delete_layout.addWidget(self.radio_yes)
        delete_group.setLayout(delete_layout)
        layout.addWidget(delete_group)

        # Control buttons
        btn_layout = QtWidgets.QHBoxLayout()
        self.start_btn = QtWidgets.QPushButton("Start Processing")
        self.start_btn.clicked.connect(self.start_processing)
        self.start_btn.setEnabled(False)
        self.cancel_btn = QtWidgets.QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_processing)
        self.cancel_btn.setEnabled(False)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        # Progress bar
        self.progress_bar = QtWidgets.QProgressBar()
        layout.addWidget(self.progress_bar)

        # Status label (text progress)
        self.status_label = QtWidgets.QLabel("Ready.")
        layout.addWidget(self.status_label)

        # Log area
        self.log_text = QtWidgets.QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QtGui.QFont("Courier New", 9))
        layout.addWidget(self.log_text)

    def browse_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Select folder with fonts")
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
        self.count_label.setText(f"Font files (TTF/OTF): {count}")
        self.start_btn.setEnabled(count > 0)
        if count == 0:
            self.log_message("No TTF/OTF files found in the selected folder.", True)

    def start_processing(self):
        if not self.font_files:
            self.log_message("No files to process.", True)
            return

        delete_original = self.radio_yes.isChecked()

        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.browse_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_text.clear()
        self.log_message(f"Process started. Total files: {len(self.font_files)}", False)
        self.log_message(f"Delete original mode: {'YES' if delete_original else 'NO'}", False)

        self.worker = FontWorker(self.font_files, delete_original)
        self.worker.progress.connect(self.update_progress)
        self.worker.status.connect(self.status_label.setText)
        self.worker.log.connect(self.log_message)
        self.worker.finished_processing.connect(self.on_finished)
        self.worker.start()

    def cancel_processing(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.log_message("Cancelling operation...", False)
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
        self.log_message("STATISTICS:", False)
        self.log_message(f"  Total files in folder: {total}", False)
        self.log_message(f"  Successfully processed (copies created): {processed}", False)
        if delete_mode:
            self.log_message(f"  Originals deleted: {deleted}", False)
            if delete_failures > 0:
                self.log_message(f"  Delete failures: {delete_failures}", True)
        self.log_message(f"  Processing errors: {errors}", False)
        self.log_message(f"  Time elapsed: {elapsed:.2f} seconds", False)
        if interrupted:
            self.log_message("  Status: cancelled by user", False)
        else:
            self.log_message("  Status: finished successfully", False)
        self.log_message("=" * 50, False)

        self.status_label.setText(f"Ready. Processed {processed} of {total}, errors {errors}.")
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