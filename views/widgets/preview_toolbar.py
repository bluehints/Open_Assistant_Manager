#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QSlider, QLabel
from PySide6.QtCore import Qt, Signal


class PreviewToolbar(QWidget):
    """
    预览工具栏组件
    提供旋转和缩放功能，可被所有预览器复用
    """
    # 信号
    rotateLeftClicked = Signal()
    rotateRightClicked = Signal()
    zoomChanged = Signal(float)  # 缩放值变化信号

    def __init__(self, parent=None, show_rotation=True):
        super().__init__(parent)
        self.zoom_factor = 1.0
        self.show_rotation = show_rotation
        self._setup_ui()
        self._setup_connections()
        
        # 根据参数决定是否显示旋转按钮
        if not show_rotation:
            self.rotate_left_btn.hide()
            self.rotate_right_btn.hide()

    def _setup_ui(self):
        """设置界面"""
        # 设置固定高度
        self.setFixedHeight(40)
        
        # 设置透明背景样式
        self.setStyleSheet("""
            QWidget {
                background-color: transparent;
                border: none;
            }
        """)
        
        # 创建主布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(10)
        
        # 创建旋转按钮
        self.rotate_left_btn = QPushButton("↺")  # 逆时针旋转
        self.rotate_left_btn.setFixedSize(30, 30)
        self.rotate_left_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
        """)
        self.rotate_left_btn.setToolTip("向左旋转")
        
        self.rotate_right_btn = QPushButton("↻")  # 顺时针旋转
        self.rotate_right_btn.setFixedSize(30, 30)
        self.rotate_right_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
        """)
        self.rotate_right_btn.setToolTip("向右旋转")
        
        # 创建缩放滑块
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(25)   # 25%
        self.zoom_slider.setMaximum(300)  # 300%
        self.zoom_slider.setValue(100)    # 100% 默认值
        self.zoom_slider.setFixedWidth(150)  # 固定宽度
        self.zoom_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 4px;
                background: rgba(221, 221, 221, 0.7);
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #0078d4;
                border: 1px solid #005a9e;
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }
            QSlider::sub-page:horizontal {
                background: #0078d4;
                border-radius: 2px;
            }
        """)
        
        # 创建缩放值标签
        self.zoom_label = QLabel("100%")
        self.zoom_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #333;
                min-width: 40px;
            }
        """)
        
        # 添加控件到布局
        layout.addWidget(self.rotate_left_btn)
        layout.addWidget(self.rotate_right_btn)
        layout.addStretch()
        layout.addWidget(self.zoom_slider)
        layout.addWidget(self.zoom_label)
        
        # 根据参数决定是否显示旋转按钮
        if not self.show_rotation:
            self.rotate_left_btn.hide()
            self.rotate_right_btn.hide()

    def _setup_connections(self):
        """设置信号连接"""
        self.rotate_left_btn.clicked.connect(self._on_rotate_left)
        self.rotate_right_btn.clicked.connect(self._on_rotate_right)
        self.zoom_slider.valueChanged.connect(self._on_zoom_changed)
        
    def _on_rotate_left(self):
        """处理左旋转点击"""
        self.rotateLeftClicked.emit()
        
    def _on_rotate_right(self):
        """处理右旋转点击"""
        self.rotateRightClicked.emit()
        
    def _on_zoom_changed(self, value):
        """处理缩放变化"""
        self.zoom_factor = value / 100.0
        self.zoom_label.setText(f"{value}%")
        self.zoomChanged.emit(self.zoom_factor)
        
    def set_zoom_factor(self, zoom_factor):
        """设置缩放因子"""
        self.zoom_factor = zoom_factor
        self.zoom_slider.setValue(int(zoom_factor * 100))
        self.zoom_label.setText(f"{int(zoom_factor * 100)}%")
        
    def get_zoom_factor(self):
        """获取当前缩放因子"""
        return self.zoom_factor

    def set_rotation_visible(self, visible):
        """设置旋转按钮的可见性"""
        self.rotate_left_btn.setVisible(visible)
        self.rotate_right_btn.setVisible(visible)
        
        # 重新调整布局
        if visible:
            self.rotate_left_btn.show()
            self.rotate_right_btn.show()
        else:
            self.rotate_left_btn.hide()
            self.rotate_right_btn.hide()