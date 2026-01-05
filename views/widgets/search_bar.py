#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索栏组件
在预览区域显示的悬浮搜索栏
"""

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLineEdit, QPushButton, QSizePolicy, QFrame, QLabel, QVBoxLayout
)
from PySide6.QtCore import Signal, Qt, QPoint, QPropertyAnimation, QEasingCurve, QRect
from PySide6.QtGui import QMouseEvent


class ToggleSwitch(QFrame):
    """自定义切换开关控件"""
    toggled = Signal(bool)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 24)
        self.setStyleSheet("""
            QFrame {
                background-color: #cccccc;
                border-radius: 12px;
            }
        """)
        
        # 创建滑块
        self.slider = QFrame(self)
        self.slider.setGeometry(2, 2, 20, 20)
        self.slider.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 10px;
            }
        """)
        
        # 动画
        self.animation = QPropertyAnimation(self.slider, b"geometry")
        self.animation.setDuration(150)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        # 状态
        self._is_checked = False
        
    def isChecked(self):
        return self._is_checked
        
    def setChecked(self, checked):
        if self._is_checked != checked:
            self._is_checked = checked
            self.update_style()
            self.toggled.emit(checked)
            
    def update_style(self):
        if self._is_checked:
            self.setStyleSheet("""
                QFrame {
                    background-color: #42A5F5;
                    border-radius: 12px;
                }
            """)
            # 动画移动到右侧
            self.animation.stop()
            self.animation.setStartValue(self.slider.geometry())
            self.animation.setEndValue(QRect(28, 2, 20, 20))
            self.animation.start()
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: #cccccc;
                    border-radius: 12px;
                }
            """)
            # 动画移动到左侧
            self.animation.stop()
            self.animation.setStartValue(self.slider.geometry())
            self.animation.setEndValue(QRect(2, 2, 20, 20))
            self.animation.start()
            
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._is_checked)
        super().mousePressEvent(event)


class SearchBar(QWidget):
    """
    搜索栏组件
    提供搜索输入框和搜索按钮
    """
    
    # 搜索信号
    search_requested = Signal(str)
    # 关闭信号
    close_requested = Signal()
    # 搜索模式切换信号
    search_mode_changed = Signal(bool)  # False=普通搜索, True=正则表达式搜索
    # 上一个/下一个导航信号
    previous_requested = Signal()
    next_requested = Signal()
    # 匹配项数量更新信号
    match_count_updated = Signal(int)
    
    def __init__(self, parent=None):
        """初始化搜索栏"""
        super().__init__(parent)
        self.init_ui()
        self.setup_connections()
        
        # 当前模式（False=普通搜索, True=正则表达式）
        self.is_regex_mode = False
        
        # 匹配信息
        self.match_count = 0
        self.current_match_index = 0
        
    def init_ui(self):
        """初始化UI"""
        # 设置样式
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                border: 1px solid #DDDDDD;
                border-radius: 6px;
                padding: 10px;
            }
            QLineEdit {
                border: 1px solid #DDDDDD;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
            }
            QPushButton {
                background-color: #42A5F5;
                border: none;
                border-radius: 4px;
                color: white;
                padding: 8px 16px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1E88E5;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
        """)
        
        # 创建布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # 创建搜索输入框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("普通搜索模式")
        self.search_input.setMinimumWidth(200)
        layout.addWidget(self.search_input)
        
        # 创建导航按钮容器
        self.nav_layout = QHBoxLayout()
        self.nav_layout.setSpacing(2)
        self.nav_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建上一个按钮
        self.prev_button = QPushButton("◀ 上一个")
        self.prev_button.setVisible(False)
        self.nav_layout.addWidget(self.prev_button)
        
        # 创建下一个按钮
        self.next_button = QPushButton("下一个 ▶")
        self.next_button.setVisible(False)
        self.nav_layout.addWidget(self.next_button)
        
        # 创建导航按钮容器部件
        self.nav_widget = QWidget()
        self.nav_widget.setLayout(self.nav_layout)
        self.nav_widget.setVisible(False)
        layout.addWidget(self.nav_widget)
        
        # 创建搜索模式切换滑块
        self.create_search_mode_slider(layout)
        
        # 创建搜索按钮
        self.search_button = QPushButton("搜索")
        layout.addWidget(self.search_button)
        
        # 创建匹配信息标签
        self.match_info_label = QLabel()
        self.match_info_label.setVisible(False)
        self.match_info_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 12px;
                padding: 2px 5px;
                background-color: #f0f0f0;
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.match_info_label)
        
    def setup_connections(self):
        """设置信号连接"""
        self.search_button.clicked.connect(self.on_search_clicked)
        self.search_input.returnPressed.connect(self.on_search_clicked)
        self.search_input.textChanged.connect(self.on_text_changed)
        
        # 导航按钮连接
        self.prev_button.clicked.connect(self.on_previous_clicked)
        self.next_button.clicked.connect(self.on_next_clicked)
        
    def on_text_changed(self, text):
        """处理搜索文本变化"""
        # 如果文本为空，发出空搜索请求以重置搜索
        if not text.strip():
            self.search_requested.emit("")
            self.hide_navigation_buttons()
            self.update_match_info(0, 0)
        
    def on_search_clicked(self):
        """处理搜索按钮点击"""
        search_term = self.search_input.text().strip()
        self.search_requested.emit(search_term)
        
        # 如果有搜索词，显示导航按钮
        if search_term:
            self.show_navigation_buttons()
        else:
            self.hide_navigation_buttons()
            
    def create_search_mode_slider(self, layout):
        """创建搜索模式切换滑块"""
        self.mode_slider = ToggleSwitch()
        self.mode_slider.toggled.connect(self.on_slider_toggled)
        layout.addWidget(self.mode_slider)
        
    def on_slider_toggled(self, checked):
        """处理滑块切换"""
        self.is_regex_mode = checked
        
        # 更新占位符文本
        if self.is_regex_mode:
            self.search_input.setPlaceholderText("正则表达式模式")
        else:
            self.search_input.setPlaceholderText("普通搜索模式")
        
        # 发出信号
        self.search_mode_changed.emit(self.is_regex_mode)
        
    def focus_search_input(self):
        """聚焦到搜索输入框"""
        self.search_input.setFocus()
        self.search_input.selectAll()
        
    def on_previous_clicked(self):
        """处理上一个按钮点击"""
        self.previous_requested.emit()
        
    def on_next_clicked(self):
        """处理下一个按钮点击"""
        self.next_requested.emit()
        
    def show_navigation_buttons(self):
        """显示导航按钮"""
        self.nav_widget.setVisible(True)
        self.prev_button.setVisible(True)
        self.next_button.setVisible(True)
        
    def hide_navigation_buttons(self):
        """隐藏导航按钮"""
        self.nav_widget.setVisible(False)
        self.prev_button.setVisible(False)
        self.next_button.setVisible(False)
        
    def update_match_info(self, current_index, total_count):
        """更新匹配信息"""
        self.current_match_index = current_index
        self.match_count = total_count
        
        # 更新按钮状态
        self.prev_button.setEnabled(total_count > 1)  # 至少有两个匹配项才能导航
        self.next_button.setEnabled(total_count > 1)
        
        # 更新匹配信息标签
        if total_count > 0:
            self.match_info_label.setText(f"共 {total_count} 项匹配")
            self.match_info_label.setVisible(True)
            # 确保导航按钮可见
            self.show_navigation_buttons()
        else:
            self.match_info_label.setText("")
            self.match_info_label.setVisible(False)
            # 隐藏导航按钮
            self.hide_navigation_buttons()
        
        # 发出信号
        self.match_count_updated.emit(total_count)
        
    def clear_search(self):
        """清空搜索内容"""
        self.search_input.clear()
        # 重置为普通搜索
        self.is_regex_mode = False
        self.mode_slider.setChecked(False)
        self.search_input.setPlaceholderText("普通搜索模式")
        self.hide_navigation_buttons()
        self.update_match_info(0, 0)
        
    def is_regex_enabled(self):
        """检查是否启用了正则表达式模式"""
        return self.is_regex_mode
        
    def resizeEvent(self, event):
        """处理窗口大小改变事件"""
        super().resizeEvent(event)
        self.adjust_display_for_width()
        
    def adjust_display_for_width(self):
        """根据宽度调整显示内容"""
        # 获取当前宽度
        width = self.width()
        
        # 根据宽度决定显示哪些组件
        # 完整显示需要的最小宽度估计: 输入框(200) + 滑块(50) + 按钮(80) + 间距(30) = ~360px
        if width < 300:  # 只显示输入框和搜索按钮
            self.mode_slider.hide()
            self.search_button.setText("搜")
        elif width < 360:  # 显示输入框、简化滑块和搜索按钮
            self.mode_slider.show()
            self.search_button.setText("搜索")
        else:  # 完整显示
            self.mode_slider.show()
            self.search_button.setText("搜索")