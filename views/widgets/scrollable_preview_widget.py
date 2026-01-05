#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from PySide6.QtWidgets import QWidget, QScrollArea, QVBoxLayout, QLabel, QApplication, QPushButton
from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QMouseEvent, QWheelEvent, QTransform


class ScrollablePreviewWidget(QWidget):
    """
    可滚动的预览组件，支持拖拽查看和缩放功能
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.controller = None
        self.current_file_path = None
        self.image_formats = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp'}
        
        # 拖拽相关变量
        self.dragging = False
        self.drag_start_pos = QPoint()
        
        # 缩放相关变量
        self.zoom_factor = 1.0
        self.min_zoom = 0.25  # 最小缩放25%
        self.max_zoom = 3.0   # 最大缩放300%
        self.rotation_angle = 0  # 旋转角度
        
        self.setup_ui()
        self.setup_toolbar()
        
        # 连接信号
        self.setup_connections()
        
        # 隐藏工具栏直到有文件加载
        self.toolbar.setVisible(False)
        
        # 调整布局以适应工具栏
        self.layout.insertWidget(1, self.toolbar)

    def setup_ui(self):
        """
        设置用户界面
        """
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)
        
        # 创建滚动区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 创建内容部件
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setWidget(self.content_widget)
        
        # 添加到主布局
        self.layout.addWidget(self.scroll_area)

    def setup_toolbar(self):
        """
        设置工具栏
        """
        self.toolbar = QWidget()
        self.toolbar_layout = QVBoxLayout(self.toolbar)
        self.toolbar_layout.setContentsMargins(0, 0, 0, 0)
        self.toolbar_layout.setSpacing(0)
        
        # 添加工具栏按钮
        self.zoom_in_button = QPushButton("+")
        self.zoom_out_button = QPushButton("-")
        self.rotate_left_button = QPushButton("↺")
        self.rotate_right_button = QPushButton("↻")
        self.toolbar_layout.addWidget(self.zoom_in_button)
        self.toolbar_layout.addWidget(self.zoom_out_button)
        self.toolbar_layout.addWidget(self.rotate_left_button)
        self.toolbar_layout.addWidget(self.rotate_right_button)
        
    def setup_connections(self):
        """
        设置信号连接
        """
        self.zoom_in_button.clicked.connect(self.zoom_in)
        self.zoom_out_button.clicked.connect(self.zoom_out)
        self.rotate_left_button.clicked.connect(self.rotate_left)
        self.rotate_right_button.clicked.connect(self.rotate_right)
        
    def set_content_widget(self, widget):
        """
        设置内容部件
        
        Args:
            widget: 内容部件
        """
        # 清除原有内容
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        # 添加新内容
        self.content_layout.addWidget(widget)
        
    def mousePressEvent(self, event):
        """处理鼠标按下事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_start_pos = event.pos()
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event):
        """处理鼠标移动事件"""
        if self.dragging and event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.pos() - self.drag_start_pos
            self.scroll_area.horizontalScrollBar().setValue(
                self.scroll_area.horizontalScrollBar().value() - delta.x()
            )
            self.scroll_area.verticalScrollBar().setValue(
                self.scroll_area.verticalScrollBar().value() - delta.y()
            )
            self.drag_start_pos = event.pos()
        super().mouseMoveEvent(event)
        
    def mouseReleaseEvent(self, event):
        """处理鼠标释放事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
        super().mouseReleaseEvent(event)
        
    def wheelEvent(self, event):
        """处理滚轮事件"""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            # Ctrl+滚轮进行缩放
            if event.angleDelta().y() > 0:
                self.set_zoom_factor(min(self.max_zoom, self.zoom_factor + 0.1))
            else:
                self.set_zoom_factor(max(self.min_zoom, self.zoom_factor - 0.1))
            event.accept()
        else:
            super().wheelEvent(event)
            
    def zoom_in(self):
        """放大"""
        self.set_zoom_factor(min(self.zoom_factor * 1.1, self.max_zoom))
        
    def zoom_out(self):
        """缩小"""
        self.set_zoom_factor(max(self.zoom_factor * 0.9, self.min_zoom))
        
    def set_zoom_factor(self, zoom_factor):
        """
        设置缩放因子
        
        Args:
            zoom_factor: 缩放因子
        """
        self.zoom_factor = max(self.min_zoom, min(zoom_factor, self.max_zoom))
        # 发送缩放变化信号给子组件
        # 子组件需要自己处理缩放逻辑
        self._apply_zoom()
        
    def _apply_zoom(self):
        """应用缩放和旋转"""
        # 获取内容部件的所有子部件并应用缩放和旋转
        for i in range(self.content_layout.count()):
            item = self.content_layout.itemAt(i)
            widget = item.widget()
            if widget:
                # 如果是QLabel且包含图像，则缩放和旋转图像
                if isinstance(widget, QLabel) and widget.pixmap():
                    # 尝试获取原始pixmap
                    original_pixmap = widget.property("original_pixmap")
                    if not original_pixmap or original_pixmap.isNull():
                        original_pixmap = widget.pixmap()
                    
                    if original_pixmap and not original_pixmap.isNull():
                        # 创建变换对象
                        transform = QTransform()
                        
                        # 应用旋转（围绕中心点）
                        if self.rotation_angle != 0:
                            center_x = original_pixmap.width() / 2.0
                            center_y = original_pixmap.height() / 2.0
                            transform.translate(center_x, center_y)
                            transform.rotate(self.rotation_angle)
                            transform.translate(-center_x, -center_y)
                        
                        # 应用变换
                        transformed_pixmap = original_pixmap.transformed(transform, Qt.TransformationMode.SmoothTransformation)
                        
                        # 应用缩放
                        if self.zoom_factor != 1.0:
                            scaled_width = max(1, int(transformed_pixmap.width() * self.zoom_factor))  # 确保最小尺寸为1
                            scaled_height = max(1, int(transformed_pixmap.height() * self.zoom_factor))
                            transformed_pixmap = transformed_pixmap.scaled(
                                scaled_width,
                                scaled_height,
                                Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation
                            )
                        
                        # 设置新的pixmap
                        widget.setPixmap(transformed_pixmap)
                        
                        # 保存原始pixmap
                        widget.setProperty("original_pixmap", original_pixmap)
                        
                        # 强制更新界面
                        widget.update()
                        
        # 强制更新整个内容部件
        self.content_widget.adjustSize()
        self.content_widget.update()
        self.scroll_area.viewport().update()  # 强制更新滚动区域视口
        self.update()  # 强制更新自身
        
    def rotate_left(self):
        """向左旋转90度"""
        self.rotation_angle = (self.rotation_angle - 90) % 360
        self._apply_zoom()
        # 强制更新整个组件
        self.content_widget.adjustSize()
        self.content_widget.update()
        self.scroll_area.viewport().update()
        self.update()
        QApplication.processEvents()  # 处理挂起的事件
        
    def rotate_right(self):
        """向右旋转90度"""
        self.rotation_angle = (self.rotation_angle + 90) % 360
        self._apply_zoom()
        # 强制更新整个组件
        self.content_widget.adjustSize()
        self.content_widget.update()
        self.scroll_area.viewport().update()
        self.update()
        QApplication.processEvents()  # 处理挂起的事件
        
    def get_zoom_factor(self):
        """
        获取当前缩放因子
        
        Returns:
            float: 当前缩放因子
        """
        return self.zoom_factor
