#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from typing import Optional, Dict, List, Tuple
from ctypes import windll, byref, wintypes
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QPushButton, QSlider, QScrollArea, QFrame,
                                QToolBar, QToolButton, QSpinBox, QComboBox,
                                QSizePolicy)
from PySide6.QtCore import (Qt, Signal, QTimer, QSize, QRect, QPoint)
from PySide6.QtGui import (QImage, QPixmap, QColor, QFont, QPainter, 
                           QPen, QBrush, QTransform, QCursor)


class ImagePreviewService:
    """图片预览服务 - 完整功能实现"""

    ZOOM_MIN = 10
    ZOOM_MAX = 400
    ZOOM_STEP = 10
    ZOOM_DEFAULT = 100

    ROTATION_STEP = 90

    SUPPORTED_FORMATS = [
        '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.ico',
        '.tiff', '.tif', '.bmp', '.dib', '.pbm', '.pgm', '.ppm',
        '.xbm', '.xpm'
    ]

    def __init__(self):
        self._current_pixmap: Optional[QPixmap] = None
        self._current_image: Optional[QImage] = None
        self._original_pixmap: Optional[QPixmap] = None
        self._zoom_level: int = self.ZOOM_DEFAULT
        self._rotation_angle: int = 0
        self._fit_mode: bool = True
        self._file_path: Optional[str] = None

    def get_service_name(self) -> str:
        """获取服务名称"""
        return "图片预览服务"

    def get_supported_extensions(self) -> List[str]:
        """获取支持的扩展名"""
        return self.SUPPORTED_FORMATS

    def can_preview(self, file_path: str) -> bool:
        """检查是否可以预览"""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.SUPPORTED_FORMATS

    def load_image(self, file_path: str) -> Tuple[bool, Optional[QPixmap], str]:
        """加载图片"""
        try:
            self._file_path = file_path
            self._zoom_level = self.ZOOM_DEFAULT
            self._rotation_angle = 0
            self._fit_mode = True

            image = QImage(file_path)
            if image.isNull():
                return False, None, "无法加载图片"

            self._current_image = image
            self._original_pixmap = QPixmap.fromImage(image)
            self._current_pixmap = self._original_pixmap.copy()

            return True, self._current_pixmap, ""

        except Exception as e:
            return False, None, str(e)

    def get_current_pixmap(self) -> Optional[QPixmap]:
        """获取当前显示的图片"""
        return self._current_pixmap

    def get_original_pixmap(self) -> Optional[QPixmap]:
        """获取原始图片"""
        return self._original_pixmap

    def get_zoom_level(self) -> int:
        """获取缩放级别"""
        return self._zoom_level

    def get_rotation_angle(self) -> int:
        """获取旋转角度"""
        return self._rotation_angle

    def is_fit_mode(self) -> bool:
        """是否适应窗口模式"""
        return self._fit_mode

    def set_zoom_level(self, zoom: int) -> QPixmap:
        """设置缩放级别"""
        if zoom < self.ZOOM_MIN:
            zoom = self.ZOOM_MIN
        elif zoom > self.ZOOM_MAX:
            zoom = self.ZOOM_MAX

        self._zoom_level = zoom
        self._fit_mode = False
        return self._update_display()

    def set_fit_mode(self, fit: bool) -> QPixmap:
        """设置适应窗口模式"""
        self._fit_mode = fit
        return self._update_display()

    def zoom_in(self) -> QPixmap:
        """放大"""
        if self._fit_mode:
            self._fit_mode = False
            self._zoom_level = self.ZOOM_DEFAULT
        else:
            self._zoom_level += self.ZOOM_STEP
            if self._zoom_level > self.ZOOM_MAX:
                self._zoom_level = self.ZOOM_MAX
        return self._update_display()

    def zoom_out(self) -> QPixmap:
        """缩小"""
        if self._fit_mode:
            self._fit_mode = False
            self._zoom_level = self.ZOOM_DEFAULT
        else:
            self._zoom_level -= self.ZOOM_STEP
            if self._zoom_level < self.ZOOM_MIN:
                self._zoom_level = self.ZOOM_MIN
        return self._update_display()

    def zoom_to(self, zoom: int) -> QPixmap:
        """缩放到指定级别"""
        return self.set_zoom_level(zoom)

    def reset_zoom(self) -> QPixmap:
        """重置缩放"""
        self._zoom_level = self.ZOOM_DEFAULT
        self._fit_mode = True
        return self._update_display()

    def rotate_left(self) -> QPixmap:
        """左旋90度"""
        self._rotation_angle -= self.ROTATION_STEP
        if self._rotation_angle < 0:
            self._rotation_angle += 360
        return self._update_display()

    def rotate_right(self) -> QPixmap:
        """右旋90度"""
        self._rotation_angle += self.ROTATION_STEP
        if self._rotation_angle >= 360:
            self._rotation_angle -= 360
        return self._update_display()

    def rotate_to(self, angle: int) -> QPixmap:
        """旋转到指定角度"""
        self._rotation_angle = angle % 360
        return self._update_display()

    def flip_horizontal(self) -> QPixmap:
        """水平翻转"""
        if self._original_pixmap:
            self._original_pixmap = self._original_pixmap.transformed(
                QTransform().scale(-1, 1),
                Qt.TransformationMode.SmoothTransformation
            )
            return self._update_display()
        return None

    def flip_vertical(self) -> QPixmap:
        """垂直翻转"""
        if self._original_pixmap:
            self._original_pixmap = self._original_pixmap.transformed(
                QTransform().scale(1, -1),
                Qt.TransformationMode.SmoothTransformation
            )
            return self._update_display()
        return None

    def _update_display(self) -> Optional[QPixmap]:
        """更新显示图片"""
        if not self._original_pixmap:
            return None

        try:
            transform = QTransform()

            if self._rotation_angle != 0:
                transform.rotate(self._rotation_angle)

            transformed = self._original_pixmap.transformed(
                transform, 
                Qt.TransformationMode.SmoothTransformation
            )

            if self._fit_mode:
                self._current_pixmap = transformed
            else:
                scale_factor = self._zoom_level / 100.0
                if scale_factor != 1.0:
                    scaled_size = QSize(
                        int(transformed.width() * scale_factor),
                        int(transformed.height() * scale_factor)
                    )
                    if scaled_size.width() > 0 and scaled_size.height() > 0:
                        self._current_pixmap = transformed.scaled(
                            scaled_size,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation
                        )
                    else:
                        self._current_pixmap = transformed
                else:
                    self._current_pixmap = transformed

            return self._current_pixmap

        except Exception as e:
            print(f"更新显示失败: {e}")
            return self._original_pixmap

    def get_image_info(self) -> Dict:
        """获取图片信息"""
        if not self._current_image:
            return {}

        return {
            'width': self._current_image.width(),
            'height': self._current_image.height(),
            'format': self._current_image.format(),
            'depth': self._current_image.depth(),
            'bytes_per_line': self._current_image.bytesPerLine(),
            'size_bytes': self._current_image.sizeInBytes() if hasattr(self._current_image, 'sizeInBytes') else 0,
            'file_path': self._file_path or '',
            'zoom': self._zoom_level,
            'rotation': self._rotation_angle,
            'fit_mode': self._fit_mode
        }

    def cleanup(self):
        """清理资源"""
        if self._current_pixmap:
            self._current_pixmap = None
        if self._original_pixmap:
            self._original_pixmap = None
        if self._current_image:
            self._current_image = None
        self._file_path = None


class ImagePreviewWidget(QWidget):
    """图片预览控件 - 完整功能"""

    zoom_changed = Signal(int)
    rotation_changed = Signal(int)
    load_finished = Signal(bool, str)
    image_info_updated = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._service = ImagePreviewService()
        self._setup_ui()
        self._setup_connections()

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

        self.zoom_out_btn = QToolButton()
        self.zoom_out_btn.setText("−")
        self.zoom_out_btn.setToolTip("缩小")
        self.zoom_out_btn.clicked.connect(self.on_zoom_out)
        self.toolbar.addWidget(self.zoom_out_btn)

        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(ImagePreviewService.ZOOM_MIN)
        self.zoom_slider.setMaximum(ImagePreviewService.ZOOM_MAX)
        self.zoom_slider.setValue(ImagePreviewService.ZOOM_DEFAULT)
        self.zoom_slider.setFixedWidth(150)
        self.zoom_slider.valueChanged.connect(self.on_zoom_slider_changed)
        self.toolbar.addWidget(self.zoom_slider)

        self.zoom_in_btn = QToolButton()
        self.zoom_in_btn.setText("+")
        self.zoom_in_btn.setToolTip("放大")
        self.zoom_in_btn.clicked.connect(self.on_zoom_in)
        self.toolbar.addWidget(self.zoom_in_btn)

        self.zoom_label = QLabel("100%")
        self.zoom_label.setFixedWidth(50)
        self.zoom_label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 12px;
            }
        """)
        self.toolbar.addWidget(self.zoom_label)

        self.fit_check = QToolButton()
        self.fit_check.setText("⊡")
        self.fit_check.setToolTip("适应窗口")
        self.fit_check.setCheckable(True)
        self.fit_check.setChecked(True)
        self.fit_check.clicked.connect(self.on_fit_mode_changed)
        self.toolbar.addWidget(self.fit_check)

        self.rotate_left_btn = QToolButton()
        self.rotate_left_btn.setText("↺")
        self.rotate_left_btn.setToolTip("左旋90度")
        self.rotate_left_btn.clicked.connect(self.on_rotate_left)
        self.toolbar.addWidget(self.rotate_left_btn)

        self.rotate_right_btn = QToolButton()
        self.rotate_right_btn.setText("↻")
        self.rotate_right_btn.setToolTip("右旋90度")
        self.rotate_right_btn.clicked.connect(self.on_rotate_right)
        self.toolbar.addWidget(self.rotate_right_btn)

        self.flip_h_btn = QToolButton()
        self.flip_h_btn.setText("↔")
        self.flip_h_btn.setToolTip("水平翻转")
        self.flip_h_btn.clicked.connect(self.on_flip_horizontal)
        self.toolbar.addWidget(self.flip_h_btn)

        self.flip_v_btn = QToolButton()
        self.flip_v_btn.setText("↕")
        self.flip_v_btn.setToolTip("垂直翻转")
        self.flip_v_btn.clicked.connect(self.on_flip_vertical)
        self.toolbar.addWidget(self.flip_v_btn)

        self.info_label = QLabel()
        self.info_label.setStyleSheet("""
            QLabel {
                color: #999999;
                font-size: 12px;
                padding-left: 16px;
                padding-right: 8px;
            }
        """)
        self.toolbar.addWidget(self.info_label)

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
            QScrollBar::handle:vertical:hover {
                background-color: #666666;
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
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("""
            QLabel {
                background-color: #1E1E1E;
            }
        """)

        self.scroll_area.setWidget(self.preview_label)
        self.main_layout.addWidget(self.scroll_area)

    def _setup_connections(self):
        """设置连接"""
        pass

    def load_file(self, file_path: str) -> bool:
        """加载文件"""
        success, pixmap, error = self._service.load_image(file_path)

        if success and pixmap:
            self._update_preview(pixmap)
            self._update_toolbar()
            self.load_finished.emit(True, "")
            self.image_info_updated.emit(self._service.get_image_info())
            return True
        else:
            self.preview_label.setText(f"无法加载图片\n{error}")
            self.preview_label.setStyleSheet("""
                QLabel {
                    color: #FF5555;
                    font-size: 14px;
                    qproperty-alignment: AlignCenter;
                }
            """)
            self.load_finished.emit(False, error)
            return False

    def _update_preview(self, pixmap: QPixmap):
        """更新预览"""
        self.preview_label.setPixmap(pixmap)
        self.preview_label.setFixedSize(pixmap.size())

    def _update_toolbar(self):
        """更新工具栏"""
        info = self._service.get_image_info()
        if info:
            self.info_label.setText(f"{info['width']} × {info['height']}")

        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(self._service.get_zoom_level())
        self.zoom_slider.blockSignals(False)

        self.zoom_label.setText(f"{self._service.get_zoom_level()}%")

        self.fit_check.blockSignals(True)
        self.fit_check.setChecked(self._service.is_fit_mode())
        self.fit_check.blockSignals(False)

    def on_zoom_in(self):
        """放大"""
        pixmap = self._service.zoom_in()
        if pixmap:
            self._update_preview(pixmap)
            self._update_toolbar()
            self.zoom_changed.emit(self._service.get_zoom_level())

    def on_zoom_out(self):
        """缩小"""
        pixmap = self._service.zoom_out()
        if pixmap:
            self._update_preview(pixmap)
            self._update_toolbar()
            self.zoom_changed.emit(self._service.get_zoom_level())

    def on_zoom_slider_changed(self, value: int):
        """滑块缩放"""
        pixmap = self._service.set_zoom_level(value)
        if pixmap:
            self._update_preview(pixmap)
            self._update_toolbar()
            self.zoom_changed.emit(value)

    def on_fit_mode_changed(self, checked: bool):
        """适应窗口模式"""
        pixmap = self._service.set_fit_mode(checked)
        if pixmap:
            self._update_preview(pixmap)
            self._update_toolbar()

    def on_rotate_left(self):
        """左旋"""
        pixmap = self._service.rotate_left()
        if pixmap:
            self._update_preview(pixmap)
            self.rotation_changed.emit(self._service.get_rotation_angle())

    def on_rotate_right(self):
        """右旋"""
        pixmap = self._service.rotate_right()
        if pixmap:
            self._update_preview(pixmap)
            self.rotation_changed.emit(self._service.get_rotation_angle())

    def on_flip_horizontal(self):
        """水平翻转"""
        pixmap = self._service.flip_horizontal()
        if pixmap:
            self._update_preview(pixmap)

    def on_flip_vertical(self):
        """垂直翻转"""
        pixmap = self._service.flip_vertical()
        if pixmap:
            self._update_preview(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._service.is_fit_mode():
            pixmap = self._service.set_fit_mode(True)
            if pixmap:
                self._update_preview(pixmap)

    def cleanup(self):
        """清理"""
        self._service.cleanup()

    def get_service(self) -> ImagePreviewService:
        """获取服务"""
        return self._service
