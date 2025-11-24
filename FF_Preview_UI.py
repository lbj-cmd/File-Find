# This source file is a part of File Find made by Pixel-Master
#
# Copyright 2022-2025 Pixel-Master
#
# This software is licensed under the "GPLv3" License as described in the "LICENSE" file,
# which should be included with this package. The terms are also available at
# http://www.gnu.org/licenses/gpl-3.0.html

# This file contains the code for the file preview panel

import logging
import os
import codecs
import re
from PySide6.QtCore import QObject, Signal, QThread, Qt, QSize, QUrl, QDateTime
from PySide6.QtGui import QIcon, QPixmap, QFont, QSyntaxHighlighter, QTextCharFormat, QDesktopServices
from PySide6.QtWidgets import QWidget, QGridLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QTextEdit, QScrollArea, QVBoxLayout, QHBoxLayout, QApplication
import FF_Files


class PreviewWorker(QThread):
    """Worker thread for loading file content without blocking UI"""
    result_ready = Signal(dict)  # Emits dict with file content and type
    error_occurred = Signal(str)

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path

    def run(self):
        try:
            file_ext = os.path.splitext(self.file_path)[1].lower()
            result = {'path': self.file_path, 'ext': file_ext}

            if file_ext in ('.png', '.jpg', '.jpeg', '.gif', '.bmp'):
                # Image file
                result['type'] = 'image'
                result['data'] = QPixmap(self.file_path)

            elif file_ext in ('.csv', '.tsv'):
                # CSV file
                result['type'] = 'csv'
                result['data'] = self._read_csv()

            elif file_ext in ('.py', '.json', '.txt', '.md', '.rst'):
                # Text/code file
                result['type'] = 'text'
                result['data'] = self._read_text()

            else:
                # Unsupported file type
                result['type'] = 'unsupported'

            self.result_ready.emit(result)

        except Exception as e:
            logging.error(f"Error loading file {self.file_path}: {e}")
            self.error_occurred.emit(str(e))

    def _read_csv(self):
        """Read first 50 lines of CSV file"""
        data = []
        try:
            # Try different encodings
            encodings = ['utf-8', 'gbk', 'gb2312', 'cp1252']
            for enc in encodings:
                try:
                    with open(self.file_path, 'r', encoding=enc) as f:
                        lines = f.readlines()
                        # Read first 50 lines
                        data = [line.strip().split(',') for line in lines[:50]]
                    break
                except UnicodeDecodeError:
                    continue
        except Exception as e:
            logging.error(f"Error reading CSV {self.file_path}: {e}")
        return data

    def _read_text(self):
        """Read first 2KB of text file"""
        content = ''
        try:
            encodings = ['utf-8', 'gbk', 'gb2312', 'cp1252']
            for enc in encodings:
                try:
                    with open(self.file_path, 'r', encoding=enc) as f:
                        # Read first 2KB
                        content = f.read(2048)
                    break
                except UnicodeDecodeError:
                    continue
        except Exception as e:
            logging.error(f"Error reading text file {self.file_path}: {e}")
        return content


class PythonHighlighter(QSyntaxHighlighter):
    """Simple syntax highlighter for Python code"""
    def __init__(self, parent=None):
        super().__init__(parent)

        keyword_format = QTextCharFormat()
        keyword_format.setForeground(Qt.darkBlue)
        keyword_format.setFontWeight(QFont.Bold)

        python_keywords = [
            'def', 'class', 'import', 'from', 'as', 'if', 'else', 'elif', 'while', 
            'for', 'in', 'return', 'break', 'continue', 'try', 'except', 'finally'
        ]

        self.highlighting_rules = [
            (re.compile(r'\b%s\b' % keyword), keyword_format)
            for keyword in python_keywords
        ]

        # String format
        string_format = QTextCharFormat()
        string_format.setForeground(Qt.darkGreen)
        self.highlighting_rules.append(
            (re.compile(r'\"[^\"]*\"'), string_format)
        )
        self.highlighting_rules.append(
            (re.compile(r"'[^']*'"), string_format)
        )

        # Comment format
        comment_format = QTextCharFormat()
        comment_format.setForeground(Qt.gray)
        self.highlighting_rules.append(
            (re.compile(r'#.*'), comment_format)
        )

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), format)


class JSONHighlighter(QSyntaxHighlighter):
    """Simple syntax highlighter for JSON code"""
    def __init__(self, parent=None):
        super().__init__(parent)

        # Key format
        key_format = QTextCharFormat()
        key_format.setForeground(Qt.darkRed)
        self.highlighting_rules.append(
            (re.compile(r'"[^\"]*"\s*:'), key_format)
        )

        # String format
        string_format = QTextCharFormat()
        string_format.setForeground(Qt.darkGreen)
        self.highlighting_rules.append(
            (re.compile(r'\"[^\"]*\"'), string_format)
        )

        # Number format
        number_format = QTextCharFormat()
        number_format.setForeground(Qt.darkBlue)
        self.highlighting_rules.append(
            (re.compile(r'\b\d+\.?\d*\b'), number_format)
        )

        # Boolean format
        bool_format = QTextCharFormat()
        bool_format.setForeground(Qt.darkMagenta)
        bool_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append(
            (re.compile(r'\b(true|false|null)\b'), bool_format)
        )

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), format)


class PreviewPanel(QWidget):
    """File preview panel for search results"""
    def __init__(self, parent=None):
        super().__init__(parent)

        # Main layout
        self.main_layout = QGridLayout(self)
        self.main_layout.setContentsMargins(0, 10, 0, 0)
        self.main_layout.setVerticalSpacing(10)

        # Top info bar
        self.info_bar = QWidget(self)
        self.info_layout = QHBoxLayout(self.info_bar)
        self.info_layout.setContentsMargins(0, 0, 0, 0)
        self.info_layout.setSpacing(10)

        # File info label
        self.file_info_label = QLabel(self.info_bar)
        self.file_info_label.setAlignment(Qt.AlignLeft)
        self.info_layout.addWidget(self.file_info_label)

        # Spacer to push buttons to right
        self.info_layout.addStretch()

        # Copy path button
        self.copy_path_btn = QPushButton("Copy Path", self.info_bar)
        self.copy_path_btn.setToolTip("Copy file path to clipboard")
        self.copy_path_btn.setMaximumWidth(100)
        self.info_layout.addWidget(self.copy_path_btn)

        # Open file button
        self.open_file_btn = QPushButton(self.info_bar)
        self.open_file_btn.setIcon(QIcon(os.path.join(FF_Files.ASSETS_FOLDER, "Open_icon_small.png")))
        self.open_file_btn.setIconSize(QSize(20, 20))
        self.open_file_btn.setToolTip("Open file")
        self.info_layout.addWidget(self.open_file_btn)

        # Add info bar to main layout
        self.main_layout.addWidget(self.info_bar, 0, 0)

        # Content area
        self.content_area = QScrollArea(self)
        self.content_area.setWidgetResizable(True)
        self.content_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.content_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Content widget
        self.content_widget = QWidget(self.content_area)
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(10, 10, 10, 10)
        self.content_area.setWidget(self.content_widget)

        # Add content area to main layout
        self.main_layout.addWidget(self.content_area, 1, 0)

        # Current file path
        self.current_file_path = ''

        # Worker thread
        self.worker = None

        # Connect buttons
        self.copy_path_btn.clicked.connect(self.copy_path)
        self.open_file_btn.clicked.connect(self.open_file)

    def copy_path(self):
        """Copy current file path to clipboard"""
        if self.current_file_path:
            clipboard = QApplication.clipboard()
            clipboard.setText(self.current_file_path)

    def open_file(self):
        """Open current file with default application"""
        if self.current_file_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.current_file_path))

    def preview_file(self, file_path):
        """Preview the specified file"""
        if not file_path or not os.path.exists(file_path):
            return

        self.current_file_path = file_path

        # Update info bar
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        # Convert size to MB
        file_size_mb = file_size / (1024 * 1024)
        file_size_str = f"{file_size_mb:.2f} MB" if file_size_mb > 1 else f"{file_size / 1024:.2f} KB"
        file_mtime = os.path.getmtime(file_path)
        file_mtime_str = QDateTime.fromSecsSinceEpoch(int(file_mtime)).toString("yyyy-MM-dd HH:mm:ss")
        self.file_info_label.setText(f"{file_name} | {file_size_str} | {file_mtime_str}")

        # Clear previous content
        while self.content_layout.count() > 0:
            child = self.content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Start worker thread to load file content
        if self.worker:
            self.worker.terminate()
            self.worker.wait()

        self.worker = PreviewWorker(file_path)
        self.worker.result_ready.connect(self._display_content)
        self.worker.error_occurred.connect(self._display_error)
        self.worker.start()

    def _display_content(self, result):
        """Display the file content based on type"""
        file_type = result['type']
        data = result.get('data')

        if file_type == 'image':
            # Display image
            pixmap = data
            if not pixmap.isNull():
                # Resize while maintaining aspect ratio
                pixmap = pixmap.scaled(self.content_area.size() * 0.9, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                image_label = QLabel()
                image_label.setPixmap(pixmap)
                image_label.setAlignment(Qt.AlignCenter)
                # Display resolution
                resolution = f"{pixmap.width()}x{pixmap.height()}"
                resolution_label = QLabel(f"Resolution: {resolution}")
                resolution_label.setAlignment(Qt.AlignCenter)
                self.content_layout.addWidget(image_label)
                self.content_layout.addWidget(resolution_label)
        elif file_type == 'csv':
            # Display CSV
            if data:
                table = QTableWidget()
                table.setRowCount(len(data))
                table.setColumnCount(len(data[0]) if data else 0)
                # Set header if available
                if len(data) > 0:
                    table.setHorizontalHeaderLabels(data[0])
                # Populate table
                for row_idx, row in enumerate(data):
                    for col_idx, value in enumerate(row):
                        table.setItem(row_idx, col_idx, QTableWidgetItem(value))
                self.content_layout.addWidget(table)
        elif file_type == 'text':
            # Display text with syntax highlighting
            text_edit = QTextEdit()
            text_edit.setReadOnly(True)
            text_edit.setText(data)

            # Apply syntax highlighting based on file extension
            file_ext = result['ext']
            if file_ext == '.py':
                PythonHighlighter(text_edit.document())
            elif file_ext == '.json':
                JSONHighlighter(text_edit.document())

            self.content_layout.addWidget(text_edit)
        else:
            # Unsupported file type
            unsupported_label = QLabel("Unsupported file type")
            unsupported_label.setAlignment(Qt.AlignCenter)
            unsupported_label.setStyleSheet("color: gray; font-size: 14px;")
            self.content_layout.addWidget(unsupported_label)

    def _display_error(self, error_msg):
        """Display error message"""
        error_label = QLabel(f"Error loading file: {error_msg}")
        error_label.setAlignment(Qt.AlignCenter)
        error_label.setStyleSheet("color: red; font-size: 14px;")
        self.content_layout.addWidget(error_label)




# Initialize highlighting rules for JSONHighlighter
def init_json_highlighter_rules(self):
    self.highlighting_rules = []

# Call the initialization for JSONHighlighter
JSONHighlighter.__init__ = lambda self, parent=None: (super(JSONHighlighter, self).__init__(parent), init_json_highlighter_rules(self))
