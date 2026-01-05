#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
from typing import Optional, Dict, Any, Callable
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QPushButton, QSlider, QScrollArea, QFrame,
                                QToolBar, QToolButton, QSpinBox, QComboBox,
                                QStackedWidget, QSizePolicy, QApplication, QMessageBox)
from PySide6.QtCore import Qt, Signal, QTimer, QSize, QRect, QPoint, QMargins
from PySide6.QtGui import (QImage, QPixmap, QColor, QFont, QPainter, 
                           QPen, QBrush, QTransform, QCursor)


class NativePreviewWidget(QWidget):
    """原生预览控件 - 用于Office文件和其他不支持的文件"""

    preview_loaded = Signal(str)
    preview_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._office_app = None
        self._office_doc = None
        self._com_initialized = False
        self._hwnd = None
        self._current_file = None
        self._retry_count = 0
        self._max_retries = 2

    def _setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.content = QLabel("选择Office文件进行预览")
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

    def _initialize_com(self):
        """初始化COM环境"""
        if not self._com_initialized:
            try:
                import pythoncom
                pythoncom.CoInitialize()
                self._com_initialized = True
            except Exception as e:
                print(f"[NativePreview] COM初始化失败: {e}")

    def _cleanup_com(self):
        """清理COM环境"""
        if self._com_initialized:
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except:
                pass
            self._com_initialized = False

    def _cleanup_all_office(self):
        """清理所有Office进程和资源"""
        try:
            import win32com.client as win32
            for office_app in ['Word.Application', 'Excel.Application', 'PowerPoint.Application']:
                try:
                    app = win32.Dispatch(office_app)
                    app.Quit()
                except:
                    pass
        except:
            pass

    def _cleanup_office(self):
        """清理当前Office资源"""
        if self._office_doc:
            try:
                self._office_doc.Close(False)
            except:
                pass
            self._office_doc = None

        if self._office_app:
            try:
                self._office_app.Quit()
            except:
                pass
            self._office_app = None

        self._hwnd = None

    def _get_office_hwnd(self):
        """获取Office窗口句柄"""
        if not self._office_app:
            return None

        try:
            if hasattr(self._office_app, 'ActiveWindow') and self._office_app.ActiveWindow:
                return self._office_app.ActiveWindow.Hwnd
        except:
            pass
        
        try:
            import win32gui
            import win32con
            
            def enum_callback(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    windows.append((hwnd, title))
                return True
            
            windows = []
            win32gui.EnumWindows(enum_callback, windows)
            
            ext = os.path.splitext(self._current_file)[1].lower() if self._current_file else ''
            
            for hwnd, title in windows:
                if ext in ['.doc', '.docx']:
                    if 'Word' in title:
                        return hwnd
                elif ext in ['.xls', '.xlsx']:
                    if 'Excel' in title:
                        return hwnd
                elif ext in ['.ppt', '.pptx']:
                    if 'PowerPoint' in title:
                        return hwnd
            
            return windows[0][0] if windows else None
        except Exception as e:
            print(f"[NativePreview] 查找窗口失败: {e}")
            return None

    def _embed_office_window(self, hwnd_office: int):
        """将Office窗口嵌入到Qt控件中"""
        try:
            import win32gui
            import win32con
            
            hwnd_qt = int(self.winId())

            win32gui.SetParent(hwnd_office, hwnd_qt)

            style = win32gui.GetWindowLong(hwnd_office, win32con.GWL_STYLE)
            style = style & ~win32con.WS_CAPTION & ~win32con.WS_SYSMENU & ~win32con.WS_THICKFRAME
            style = style | win32con.WS_CHILD | win32con.WS_VISIBLE
            win32gui.SetWindowLong(hwnd_office, win32con.GWL_STYLE, style)

            rect = self.rect()
            win32gui.SetWindowPos(hwnd_office, None, 0, 0, rect.width(), rect.height(),
                                win32con.SWP_NOZORDER | win32con.SWP_FRAMECHANGED)

            self._hwnd = hwnd_office
            return True
        except Exception as e:
            print(f"[NativePreview] 嵌入窗口失败: {e}")
            return False

    def _resize_embedded_window(self):
        """调整嵌入窗口大小"""
        if self._hwnd:
            try:
                import win32gui
                import win32con
                
                rect = self.rect()
                win32gui.SetWindowPos(self._hwnd, None, 0, 0, rect.width(), rect.height(),
                                    win32con.SWP_NOZORDER | win32con.SWP_FRAMECHANGED)
            except:
                pass

    def load_file(self, file_path: str) -> bool:
        ext = os.path.splitext(file_path)[1].lower()

        office_exts = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
        if ext in office_exts:
            return self._show_office_preview_com(file_path, ext)
        elif ext == '.pdf':
            return self._show_pdf_preview(file_path)
        else:
            self.content.setText(f"不支持的文件类型: {ext}")
            return False

    def _show_office_preview_com(self, file_path: str, ext: str) -> bool:
        """使用COM接口显示Office预览"""
        self._current_file = file_path
        
        self._cleanup_office()
        self._initialize_com()

        self.content.setText(f"正在加载{self._get_office_name(ext)}...")

        QTimer.singleShot(100, lambda: self._do_office_preview(file_path, ext))
        return True

    def _do_office_preview(self, file_path: str, ext: str):
        """执行Office预览"""
        self._retry_count = 0
        self._attempt_office_preview(file_path, ext)

    def _attempt_office_preview(self, file_path: str, ext: str):
        """尝试Office预览"""
        try:
            import win32com.client as win32

            abs_path = os.path.abspath(file_path)

            if ext in ['.doc', '.docx']:
                self.content.setText("正在启动Word...")
                
                if self._retry_count > 0:
                    self._cleanup_all_office()
                    time.sleep(0.5)
                
                word = win32.Dispatch("Word.Application")
                word.Visible = True
                word.DisplayAlerts = False
                self._office_app = word

                self.content.setText("正在打开文档...")
                doc = word.Documents.Open(
                    abs_path,
                    ReadOnly=True,
                    AddToRecentFiles=False
                )
                self._office_doc = doc

            elif ext in ['.xls', '.xlsx']:
                self.content.setText("正在启动Excel...")
                
                if self._retry_count > 0:
                    self._cleanup_all_office()
                    time.sleep(0.5)
                
                excel = win32.Dispatch("Excel.Application")
                excel.Visible = True
                excel.DisplayAlerts = False
                self._office_app = excel

                self.content.setText("正在打开工作簿...")
                workbook = excel.Workbooks.Open(
                    abs_path,
                    ReadOnly=True,
                    UpdateLinks=False
                )
                self._office_doc = workbook

            elif ext in ['.ppt', '.pptx']:
                self.content.setText("正在启动PowerPoint...")
                
                if self._retry_count > 0:
                    self._cleanup_all_office()
                    time.sleep(0.5)
                
                ppt = win32.Dispatch("PowerPoint.Application")
                ppt.Visible = True
                self._office_app = ppt

                self.content.setText("正在打开演示文稿...")
                presentation = ppt.Presentations.Open(
                    abs_path,
                    ReadOnly=True,
                    Untitled=False
                )
                self._office_doc = presentation

            self.content.setText("正在获取窗口句柄...")
            time.sleep(0.3)

            hwnd_office = self._get_office_hwnd()
            
            if hwnd_office:
                self.content.setText("正在嵌入窗口...")
                if self._embed_office_window(hwnd_office):
                    self.preview_loaded.emit(file_path)
                    return

            if self._retry_count < self._max_retries:
                self._retry_count += 1
                self.content.setText(f"重试第{self._retry_count}次...")
                QTimer.singleShot(500, lambda: self._attempt_office_preview(file_path, ext))
            else:
                self._on_preview_failed("无法嵌入Office窗口")

        except Exception as e:
            error_msg = str(e)
            print(f"[NativePreview] Office预览错误: {error_msg}")
            
            if self._retry_count < self._max_retries:
                self._retry_count += 1
                self.content.setText(f"重试第{self._retry_count}次...")
                self._cleanup_office()
                QTimer.singleShot(500, lambda: self._attempt_office_preview(file_path, ext))
            else:
                self._cleanup_office()
                self._on_preview_failed(error_msg)

    def _on_preview_failed(self, error_msg: str):
        """预览失败处理"""
        self.content.setText(f"预览失败: {error_msg}")
        self.preview_error.emit(error_msg)

    def _get_office_name(self, ext: str) -> str:
        if ext in ['.doc', '.docx']:
            return "Microsoft Word"
        elif ext in ['.xls', '.xlsx']:
            return "Microsoft Excel"
        elif ext in ['.ppt', '.pptx']:
            return "Microsoft PowerPoint"
        return "Office"

    def _show_office_preview(self, file_path: str, ext: str) -> bool:
        """备用预览界面"""
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        container = QWidget()
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        container.setStyleSheet("""
            QWidget {
                background-color: #2d2d2d;
            }
        """)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        layout.addStretch()

        icon = QLabel("📄")
        icon.setStyleSheet("""
            QLabel {
                font-size: 64px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(icon)

        app_name = self._get_office_name(ext)

        title = QLabel(app_name)
        title.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 24px;
                font-weight: bold;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(title)

        file_name = os.path.basename(file_path)
        file_info = QLabel(f"文件: {file_name}")
        file_info.setStyleSheet("""
            QLabel {
                color: #999999;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(file_info)

        layout.addStretch()

        self.layout.addWidget(container)
        return True

    def _show_pdf_preview(self, file_path: str) -> bool:
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        container = QWidget()
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        container.setStyleSheet("""
            QWidget {
                background-color: #2d2d2d;
            }
        """)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        layout.addStretch()

        icon = QLabel("📕")
        icon.setStyleSheet("""
            QLabel {
                font-size: 64px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(icon)

        title = QLabel("PDF 文档")
        title.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 24px;
                font-weight: bold;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(title)

        file_name = os.path.basename(file_path)
        file_info = QLabel(f"文件: {file_name}")
        file_info.setStyleSheet("""
            QLabel {
                color: #999999;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(file_info)

        layout.addStretch()

        self.layout.addWidget(container)
        return True

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._resize_embedded_window()

    def cleanup(self):
        self._cleanup_office()
        self._cleanup_com()

    def close(self):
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
        ext = os.path.splitext(file_path)[1].lower()

        image_exts = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.ico']
        text_exts = ['.txt', '.log', '.csv', '.json', '.xml', '.md', '.markdown']

        if ext in image_exts:
            return self._load_image(file_path)
        elif ext in text_exts:
            return self._load_text(file_path)
        elif ext == '.pdf':
            return self._show_placeholder(file_path, "📕", "PDF 文档")
        else:
            return self._show_placeholder(file_path, "📄", f"文件类型: {ext.upper()}")

    def _load_image(self, file_path: str) -> bool:
        from PySide6.QtGui import QPixmap

        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            self.content.setText("无法加载图片")
            self.layout.addWidget(self.content)
            return False

        label = QLabel()
        scaled = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        label.setPixmap(scaled)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("background-color: #2d2d2d;")

        self.layout.addWidget(label)
        return True

    def _load_text(self, file_path: str) -> bool:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(5000)

            if len(content) >= 5000:
                content += "\n\n... (内容已截断)"

            formatted = f"<pre style='font-family: Consolas, monospace; font-size: 12px; color: #CCCCCC;'>{content}</pre>"

            while self.layout.count():
                item = self.layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

            label = QLabel(formatted)
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            label.setStyleSheet("background-color: #1E1E1E; padding: 10px;")
            label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

            self.layout.addWidget(label)
            return True

        except Exception as e:
            self.content.setText(f"无法读取文件: {str(e)}")
            self.layout.addWidget(self.content)
            return False

    def _show_placeholder(self, file_path: str, icon: str, title: str) -> bool:
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        container = QWidget()
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        container.setStyleSheet("background-color: #2d2d2d;")

        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(15)
        layout.addStretch()

        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 48px; qproperty-alignment: AlignCenter;")
        layout.addWidget(icon_label)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #FFFFFF; font-size: 18px; font-weight: bold; qproperty-alignment: AlignCenter;")
        layout.addWidget(title_label)

        file_name = os.path.basename(file_path)
        file_info = QLabel(f"文件: {file_name}")
        file_info.setStyleSheet("color: #999999; font-size: 12px; qproperty-alignment: AlignCenter;")
        layout.addWidget(file_info)

        layout.addStretch()

        self.layout.addWidget(container)
        return True

    def resizeEvent(self, event):
        super().resizeEvent(event)

    def cleanup(self):
        pass
