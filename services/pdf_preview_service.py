#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from typing import Optional, Dict, List, Tuple
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QPushButton, QSlider, QScrollArea, QFrame,
                                QToolBar, QToolButton, QSpinBox, QComboBox,
                                QSizePolicy)
from PySide6.QtCore import (Qt, Signal, QSize, QRect, QPoint)
from PySide6.QtGui import (QImage, QPixmap, QColor, QFont, QPainter)


class PDFPreviewService:
    """PDF预览服务 - 使用PyMuPDF (fitz)"""

    ZOOM_MIN = 25
    ZOOM_MAX = 400
    ZOOM_STEP = 25
    ZOOM_DEFAULT = 100

    SUPPORTED_FORMATS = ['.pdf']

    class ZoomMode:
        FIT_WIDTH = "fit_width"
        FIT_PAGE = "fit_page"
        CUSTOM = "custom"

    def __init__(self):
        self._document = None
        self._current_page = 0
        self._total_pages = 0
        self._zoom_level = self.ZOOM_DEFAULT
        self._zoom_mode = self.ZoomMode.FIT_PAGE
        self._file_path = None

    def get_service_name(self) -> str:
        """获取服务名称"""
        return "PDF预览服务 (PyMuPDF)"

    def get_supported_extensions(self) -> List[str]:
        """获取支持的扩展名"""
        return self.SUPPORTED_FORMATS

    def can_preview(self, file_path: str) -> bool:
        """检查是否可以预览"""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.SUPPORTED_FORMATS

    def load_document(self, file_path: str) -> Tuple[bool, int, str]:
        """加载PDF文档"""
        try:
            import fitz

            self._file_path = file_path
            self._current_page = 0
            self._zoom_level = self.ZOOM_DEFAULT
            self._zoom_mode = self.ZoomMode.FIT_PAGE

            self._document = fitz.open(file_path)

            if self._document.is_closed:
                self._document = None
                return False, 0, "无法打开PDF文档"

            self._total_pages = self._document.page_count
            if self._total_pages == 0:
                self._document = None
                return False, 0, "PDF文档为空"

            return True, self._total_pages, ""

        except ImportError:
            return False, 0, "PyMuPDF库不可用 (请安装: pip install PyMuPDF)"
        except Exception as e:
            return False, 0, str(e)

    def get_document(self):
        """获取PDF文档对象"""
        return self._document

    def get_current_page(self) -> int:
        """获取当前页码 (0-based)"""
        return self._current_page

    def get_total_pages(self) -> int:
        """获取总页数"""
        return self._total_pages

    def get_zoom_level(self) -> int:
        """获取缩放级别"""
        return self._zoom_level

    def get_zoom_mode(self) -> str:
        """获取缩放模式"""
        return self._zoom_mode

    def set_page(self, page: int) -> bool:
        """设置当前页 (0-based)"""
        if page < 0 or page >= self._total_pages:
            return False
        self._current_page = page
        return True

    def next_page(self) -> bool:
        """下一页"""
        return self.set_page(self._current_page + 1)

    def previous_page(self) -> bool:
        """上一页"""
        return self.set_page(self._current_page - 1)

    def first_page(self) -> bool:
        """第一页"""
        return self.set_page(0)

    def last_page(self) -> bool:
        """最后一页"""
        return self.set_page(self._total_pages - 1)

    def go_to_page(self, page: int) -> bool:
        """跳转到指定页 (1-based)"""
        return self.set_page(page - 1)

    def set_zoom_level(self, zoom: int) -> bool:
        """设置缩放级别"""
        if zoom < self.ZOOM_MIN:
            zoom = self.ZOOM_MIN
        elif zoom > self.ZOOM_MAX:
            zoom = self.ZOOM_MAX

        self._zoom_level = zoom
        self._zoom_mode = self.ZoomMode.CUSTOM
        return True

    def set_zoom_mode(self, mode: str) -> bool:
        """设置缩放模式"""
        if mode in [self.ZoomMode.FIT_WIDTH, self.ZoomMode.FIT_PAGE, self.ZoomMode.CUSTOM]:
            self._zoom_mode = mode
            return True
        return False

    def zoom_in(self) -> bool:
        """放大"""
        if self._zoom_mode != self.ZoomMode.CUSTOM:
            self._zoom_mode = self.ZoomMode.CUSTOM
        self._zoom_level += self.ZOOM_STEP
        if self._zoom_level > self.ZOOM_MAX:
            self._zoom_level = self.ZOOM_MAX
        return True

    def zoom_out(self) -> bool:
        """缩小"""
        if self._zoom_mode != self.ZoomMode.CUSTOM:
            self._zoom_mode = self.ZoomMode.CUSTOM
        self._zoom_level -= self.ZOOM_STEP
        if self._zoom_level < self.ZOOM_MIN:
            self._zoom_level = self.ZOOM_MIN
        return True

    def reset_zoom(self) -> bool:
        """重置缩放"""
        self._zoom_level = self.ZOOM_DEFAULT
        self._zoom_mode = self.ZoomMode.FIT_PAGE
        return True

    def render_page(self, page_num: int, target_size: QSize = None) -> Optional[QPixmap]:
        """渲染指定页面为Pixmap"""
        if not self._document or page_num < 0 or page_num >= self._total_pages:
            return None

        try:
            import fitz

            page = self._document.load_page(page_num)

            if target_size and target_size.width() > 0 and target_size.height() > 0:
                if self._zoom_mode == self.ZoomMode.FIT_PAGE:
                    rect = page.rect
                    scale_x = target_size.width() / rect.width
                    scale_y = target_size.height() / rect.height
                    matrix = fitz.Matrix(scale_x, scale_y)
                elif self._zoom_mode == self.ZoomMode.FIT_WIDTH:
                    rect = page.rect
                    matrix = fitz.Matrix(target_size.width() / rect.width, target_size.width() / rect.width)
                else:
                    zoom = self._zoom_level / 100.0
                    matrix = fitz.Matrix(zoom, zoom)
            else:
                zoom = self._zoom_level / 100.0
                matrix = fitz.Matrix(zoom, zoom)

            pixmap = page.get_pixmap(matrix=matrix, alpha=False)

            img_data = pixmap.tobytes("png")
            image = QImage.fromData(img_data)
            pixmap = QPixmap.fromImage(image)

            return pixmap

        except Exception as e:
            print(f"渲染PDF页面失败: {e}")
            return None

    def get_pdf_info(self) -> Dict:
        """获取PDF信息"""
        if not self._document:
            return {}

        metadata = self._document.metadata
        return {
            'page_count': self._total_pages,
            'current_page': self._current_page + 1,
            'zoom': self._zoom_level,
            'zoom_mode': self._zoom_mode,
            'file_path': self._file_path or '',
            'title': metadata.get('title', '') if metadata else '',
            'author': metadata.get('author', '') if metadata else '',
        }

    def cleanup(self):
        """清理资源"""
        if self._document:
            self._document.close()
            self._document = None
        self._file_path = None
        self._current_page = 0
        self._total_pages = 0


class PDFPreviewWidget(QWidget):
    """PDF预览控件 - 使用PyMuPDF"""

    page_changed = Signal(int)
    zoom_changed = Signal(int)
    load_finished = Signal(bool, str)
    pdf_info_updated = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._service = PDFPreviewService()
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        self.setStyleSheet("""
            QWidget {
                background-color: #1E1E1E;
            }
        """)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self._create_toolbar()
        self._create_preview_area()

    def _create_toolbar(self):
        """创建工具栏"""
        self.toolbar = QToolBar()
        self.toolbar.setStyleSheet("""
            QToolBar {
                background-color: #2D2D2D;
                border: none;
                spacing: 4px;
                padding: 4px;
            }
            QToolButton {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 6px;
                color: #CCCCCC;
                font-size: 14px;
                min-width: 36px;
            }
            QToolButton:hover {
                background-color: #3D3D3D;
                border: 1px solid #0078D4;
            }
            QToolButton:pressed {
                background-color: #0078D4;
            }
        """)
        self.main_layout.addWidget(self.toolbar)

        self.first_btn = QToolButton()
        self.first_btn.setText("⏮")
        self.first_btn.setToolTip("第一页")
        self.first_btn.clicked.connect(self.on_first_page)
        self.toolbar.addWidget(self.first_btn)

        self.prev_btn = QToolButton()
        self.prev_btn.setText("◀")
        self.prev_btn.setToolTip("上一页")
        self.prev_btn.clicked.connect(self.on_previous_page)
        self.toolbar.addWidget(self.prev_btn)

        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.setMaximum(9999)
        self.page_spin.setValue(1)
        self.page_spin.setFixedWidth(60)
        self.page_spin.setStyleSheet("""
            QSpinBox {
                background-color: #3D3D3D;
                color: #CCCCCC;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 4px;
            }
        """)
        self.page_spin.valueChanged.connect(self.on_page_changed)
        self.toolbar.addWidget(self.page_spin)

        self.page_label = QLabel("/ 0")
        self.page_label.setStyleSheet("""
            QLabel {
                color: #999999;
                font-size: 12px;
                padding-left: 4px;
                padding-right: 4px;
            }
        """)
        self.toolbar.addWidget(self.page_label)

        self.next_btn = QToolButton()
        self.next_btn.setText("▶")
        self.next_btn.setToolTip("下一页")
        self.next_btn.clicked.connect(self.on_next_page)
        self.toolbar.addWidget(self.next_btn)

        self.last_btn = QToolButton()
        self.last_btn.setText("⏭")
        self.last_btn.setToolTip("最后一页")
        self.last_btn.clicked.connect(self.on_last_page)
        self.toolbar.addWidget(self.last_btn)

        zoom_spacer = QWidget()
        zoom_spacer.setFixedWidth(20)
        self.toolbar.addWidget(zoom_spacer)

        self.zoom_out_btn = QToolButton()
        self.zoom_out_btn.setText("−")
        self.zoom_out_btn.setToolTip("缩小")
        self.zoom_out_btn.clicked.connect(self.on_zoom_out)
        self.toolbar.addWidget(self.zoom_out_btn)

        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(PDFPreviewService.ZOOM_MIN)
        self.zoom_slider.setMaximum(PDFPreviewService.ZOOM_MAX)
        self.zoom_slider.setValue(PDFPreviewService.ZOOM_DEFAULT)
        self.zoom_slider.setFixedWidth(120)
        self.zoom_slider.valueChanged.connect(self.on_zoom_slider_changed)
        self.toolbar.addWidget(self.zoom_slider)

        self.zoom_in_btn = QToolButton()
        self.zoom_in_btn.setText("+")
        self.zoom_in_btn.setToolTip("放大")
        self.zoom_in_btn.clicked.connect(self.on_zoom_in)
        self.toolbar.addWidget(self.zoom_in_btn)

        self.zoom_label = QLabel("100%")
        self.zoom_label.setFixedWidth(45)
        self.zoom_label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 12px;
                padding-left: 4px;
                padding-right: 4px;
            }
        """)
        self.toolbar.addWidget(self.zoom_label)

        self.fit_page_btn = QToolButton()
        self.fit_page_btn.setText("⊡")
        self.fit_page_btn.setToolTip("适应页面")
        self.fit_page_btn.setCheckable(True)
        self.fit_page_btn.setChecked(True)
        self.fit_page_btn.clicked.connect(self.on_fit_page_mode)
        self.toolbar.addWidget(self.fit_page_btn)

        self.fit_width_btn = QToolButton()
        self.fit_width_btn.setText("⊟")
        self.fit_width_btn.setToolTip("适应宽度")
        self.fit_width_btn.setCheckable(True)
        self.fit_width_btn.setChecked(False)
        self.fit_width_btn.clicked.connect(self.on_fit_width_mode)
        self.toolbar.addWidget(self.fit_width_btn)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.toolbar.addWidget(spacer)

    def _create_preview_area(self):
        """创建预览区域"""
        self.scroll_area = QScrollArea()
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #1E1E1E;
                border: none;
            }
            QScrollBar:vertical {
                background-color: #2D2D2D;
                width: 12px;
            }
            QScrollBar::handle:vertical {
                background-color: #555555;
                border-radius: 6px;
                min-height: 30px;
            }
            QScrollBar:horizontal {
                background-color: #2D2D2D;
                height: 12px;
            }
            QScrollBar::handle:horizontal {
                background-color: #555555;
                border-radius: 6px;
                min-width: 30px;
            }
        """)
        self.scroll_area.setWidgetResizable(True)

        self.preview_container = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_container)
        self.preview_layout.setContentsMargins(0, 0, 0, 0)
        self.preview_layout.setSpacing(0)
        self.preview_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.preview_label = QLabel()
        self.preview_label.setStyleSheet("""
            QLabel {
                background-color: #1E1E1E;
            }
        """)
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setScaledContents(False)

        self.preview_layout.addWidget(self.preview_label)
        self.scroll_area.setWidget(self.preview_container)
        self.main_layout.addWidget(self.scroll_area)

    def load_file(self, file_path: str) -> bool:
        """加载文件"""
        success, page_count, error = self._service.load_document(file_path)

        if success:
            self._update_toolbar()
            self._update_preview()
            self.load_finished.emit(True, "")
            self.pdf_info_updated.emit(self._service.get_pdf_info())
            return True
        else:
            self.preview_label.setText(f"无法加载PDF\n{error}")
            self.load_finished.emit(False, error)
            return False

    def _update_toolbar(self):
        """更新工具栏"""
        self.page_spin.blockSignals(True)
        self.page_spin.setMaximum(self._service.get_total_pages())
        self.page_spin.setValue(self._service.get_current_page() + 1)
        self.page_spin.blockSignals(False)

        self.page_label.setText(f"/ {self._service.get_total_pages()}")

        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(self._service.get_zoom_level())
        self.zoom_slider.blockSignals(False)

        self.zoom_label.setText(f"{self._service.get_zoom_level()}%")

        self.fit_page_btn.blockSignals(True)
        self.fit_page_btn.setChecked(
            self._service.get_zoom_mode() == PDFPreviewService.ZoomMode.FIT_PAGE
        )
        self.fit_page_btn.blockSignals(False)

        self.fit_width_btn.blockSignals(True)
        self.fit_width_btn.setChecked(
            self._service.get_zoom_mode() == PDFPreviewService.ZoomMode.FIT_WIDTH
        )
        self.fit_width_btn.blockSignals(False)

    def _update_preview(self):
        """更新预览"""
        if not self._service.get_document():
            return

        viewport_size = self.scroll_area.viewport().size()
        pixmap = self._service.render_page(
            self._service.get_current_page(),
            viewport_size
        )

        if pixmap and not pixmap.isNull():
            self.preview_label.setPixmap(pixmap)
            self.preview_label.setFixedSize(pixmap.size())

    def on_first_page(self):
        """第一页"""
        if self._service.first_page():
            self._update_toolbar()
            self._update_preview()
            self.page_changed.emit(self._service.get_current_page() + 1)

    def on_previous_page(self):
        """上一页"""
        if self._service.previous_page():
            self._update_toolbar()
            self._update_preview()
            self.page_changed.emit(self._service.get_current_page() + 1)

    def on_next_page(self):
        """下一页"""
        if self._service.next_page():
            self._update_toolbar()
            self._update_preview()
            self.page_changed.emit(self._service.get_current_page() + 1)

    def on_last_page(self):
        """最后一页"""
        if self._service.last_page():
            self._update_toolbar()
            self._update_preview()
            self.page_changed.emit(self._service.get_current_page() + 1)

    def on_page_changed(self, page: int):
        """页码改变"""
        if self._service.go_to_page(page):
            self._update_preview()
            self.page_changed.emit(page)

    def on_zoom_in(self):
        """放大"""
        self._service.zoom_in()
        self._update_toolbar()
        self._update_preview()
        self.zoom_changed.emit(self._service.get_zoom_level())

    def on_zoom_out(self):
        """缩小"""
        self._service.zoom_out()
        self._update_toolbar()
        self._update_preview()
        self.zoom_changed.emit(self._service.get_zoom_level())

    def on_zoom_slider_changed(self, value: int):
        """滑块缩放"""
        self._service.set_zoom_level(value)
        self._update_toolbar()
        self._update_preview()
        self.zoom_changed.emit(value)

    def on_fit_page_mode(self, checked: bool):
        """适应页面模式"""
        if checked:
            self.fit_width_btn.blockSignals(True)
            self.fit_width_btn.setChecked(False)
            self.fit_width_btn.blockSignals(False)
            self._service.set_zoom_mode(PDFPreviewService.ZoomMode.FIT_PAGE)
            self._update_preview()

    def on_fit_width_mode(self, checked: bool):
        """适应宽度模式"""
        if checked:
            self.fit_page_btn.blockSignals(True)
            self.fit_page_btn.setChecked(False)
            self.fit_page_btn.blockSignals(False)
            self._service.set_zoom_mode(PDFPreviewService.ZoomMode.FIT_WIDTH)
            self._update_preview()

    def resizeEvent(self, event):
        """大小调整事件"""
        super().resizeEvent(event)
        if self._service.get_document() and self._service.get_zoom_mode() in [
            PDFPreviewService.ZoomMode.FIT_PAGE,
            PDFPreviewService.ZoomMode.FIT_WIDTH
        ]:
            self._update_preview()

    def cleanup(self):
        """清理"""
        self._service.cleanup()

    def get_service(self) -> PDFPreviewService:
        """获取服务"""
        return self._service
