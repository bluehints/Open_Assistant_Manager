#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
加载覆盖层
显示加载动画和进度
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer, Property
from PySide6.QtGui import QPainter, QBrush, QColor, QPalette


class LoadingOverlay(QWidget):
    """加载覆盖层"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        
        self.message = "加载中..."
        self.progress = 0
        self.maximum = 100
        self.animation_timer = None
        self.animation_step = 0
        
        self.init_ui()
        self.setup_animation()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 消息标签
        self.message_label = QLabel(self.message)
        self.message_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                font-weight: bold;
                background-color: transparent;
            }
        """)
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, self.maximum)
        self.progress_bar.setValue(self.progress)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #5A5A5A;
                border-radius: 5px;
                text-align: center;
                background-color: #2D2D2D;
                min-width: 300px;
                max-width: 300px;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
        """)
        
        # 动画区域
        self.animation_widget = QWidget()
        self.animation_widget.setFixedSize(100, 100)
        self.animation_widget.setStyleSheet("background: transparent;")
        layout.addWidget(self.animation_widget, alignment=Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(self.message_label)
        layout.addWidget(self.progress_bar)
        
        # 初始隐藏
        self.hide()
    
    def setup_animation(self):
        """设置动画"""
        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self._update_animation)
        self.animation_step = 0
    
    def showEvent(self, event):
        """显示事件"""
        super().showEvent(event)
        
        # 调整大小以覆盖父部件
        if self.parent():
            self.setGeometry(self.parent().rect())
        
        # 开始动画
        self.animation_step = 0
        if self.animation_timer:
            self.animation_timer.start(100)  # 每100ms更新一次
    
    def hideEvent(self, event):
        """隐藏事件"""
        super().hideEvent(event)
        
        # 停止动画
        if self.animation_timer:
            self.animation_timer.stop()
    
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制半透明背景
        painter.fillRect(self.rect(), QColor(0, 0, 0, 180))
        
        # 绘制加载动画
        self._draw_loading_animation(painter)
    
    def _draw_loading_animation(self, painter):
        """绘制加载动画"""
        # 只在动画区域widget上绘制
        center = self.animation_widget.rect().center()
        radius = 20
        
        # 计算旋转角度
        angle = self.animation_step * 30  # 每步30度
        
        # 绘制旋转圆点
        painter.translate(self.animation_widget.geometry().topLeft())
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(Qt.PenStyle.NoPen)
        
        import math
        for i in range(8):
            current_angle = angle + i * 45
            radian = math.radians(current_angle)
            
            x = center.x() + radius * math.cos(radian)
            y = center.y() + radius * math.sin(radian)
            
            # 设置透明度（离中心越远越透明）
            alpha = 255 - i * 32
            painter.setBrush(QBrush(QColor(255, 255, 255, alpha)))
            
            painter.drawEllipse(int(x - 4), int(y - 4), 8, 8)
    
    def _update_animation(self):
        """更新动画"""
        self.animation_step = (self.animation_step + 1) % 12
        self.update()
    
    def set_message(self, message: str):
        """设置消息"""
        self.message = message
        self.message_label.setText(message)
    
    def set_progress(self, value: int, maximum: int = 100):
        """设置进度"""
        self.progress = value
        self.maximum = maximum
        self.progress_bar.setRange(0, maximum)
        self.progress_bar.setValue(value)