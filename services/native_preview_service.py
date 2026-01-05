#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from typing import Optional
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap


class NativePreviewWidget(QWidget):
    """原生预览控件 - 用于不支持的文件类型"""

    preview_loaded = Signal(str)
    preview_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._current_file = None

    def _setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.content = QLabel("选择文件进行预览")
        self.content.setStyleSheet("""
            QLabel {
                background-color: #2d2d2d;
                color: #CCCCCC;
                font-size: 14px;
            }
        """)
        self.content.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.layout.addWidget(self.content)

    def load_file(self, file_path: str) -> bool:
        """加载文件进行预览"""
        self._current_file = file_path
        ext = os.path.splitext(file_path)[1].lower()

        image_exts = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.ico']
        text_exts = ['.txt', '.log', '.csv', '.json', '.xml', '.md', '.markdown']

        if ext in image_exts:
            return self._load_image(file_path)
        elif ext in text_exts:
            return self._load_text(file_path)
        elif ext == '.pdf':
            return self._show_message("PDF 文档", file_path)
        else:
            return self._show_message(f"文件类型: {ext.upper()}", file_path)

    def _load_image(self, file_path: str) -> bool:
        """加载图片"""
        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            self.content.setText("无法加载图片")
            return False

        self.content.setPixmap(pixmap)
        self.content.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content.setScaledContents(True)
        return True

    def _load_text(self, file_path: str) -> bool:
        """加载文本文件"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(5000)

            if len(content) >= 5000:
                content += "\n\n... (内容已截断)"

            formatted = f"<pre style='font-family: Consolas, monospace; font-size: 12px; color: #CCCCCC;'>{content}</pre>"

            self.content.setTextFormat(Qt.TextFormat.RichText)
            self.content.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            self.content.setText(formatted)
            return True

        except Exception as e:
            self.content.setText(f"无法读取文件: {str(e)}")
            return False

    def _show_message(self, title: str, file_path: str):
        """显示消息"""
        file_name = os.path.basename(file_path)
        self.content.setText(f"📄\n\n{title}\n\n文件: {file_name}")
        return True

    def cleanup(self):
        """清理资源"""
        pass

    def close(self):
        """关闭"""
        self.cleanup()


class SimplePreviewWidget(QWidget):
    """简单预览控件 - 用于其他文件类型"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.content = QLabel()
        self.content.setStyleSheet("""
            QLabel {
                background-color: #2d2d2d;
                color: #CCCCCC;
                font-size: 14px;
            }
        """)
        self.content.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.layout.addWidget(self.content)

    def load_file(self, file_path: str) -> bool:
        """加载文件"""
        return self._show_message("文件预览", file_path)

    def _show_message(self, title: str, file_path: str):
        """显示消息"""
        file_name = os.path.basename(file_path)
        self.content.setText(f"📄\n\n{title}\n\n文件: {file_name}")
        return True

    def cleanup(self):
        """清理资源"""
        pass
