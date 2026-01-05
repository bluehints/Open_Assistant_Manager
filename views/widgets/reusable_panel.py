#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可复用面板基类和主题管理面板
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QComboBox, QCheckBox, QTextEdit, QLineEdit,
    QGroupBox, QRadioButton, QButtonGroup, QFrame,
    QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIcon


class ReusablePanel(QWidget):
    """
    可复用面板基类
    提供统一的面板框架和基础功能
    """
    
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self.title = title
        self.setup_ui()
        
    def setup_ui(self):
        """设置基础UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # 标题栏
        if self.title:
            title_label = QLabel(self.title)
            title_label.setObjectName("panelTitle")
            layout.addWidget(title_label)
            
        # 内容区域
        self.content_layout = QVBoxLayout()
        self.content_layout.setSpacing(10)
        layout.addLayout(self.content_layout)
        
        # 底部按钮区域
        self.button_layout = QHBoxLayout()
        self.button_layout.setSpacing(10)
        layout.addLayout(self.button_layout)
        
    def add_content_widget(self, widget):
        """添加内容控件"""
        self.content_layout.addWidget(widget)
        
    def add_button(self, button):
        """添加底部按钮"""
        self.button_layout.addWidget(button)


class ThemeManagerPanel(ReusablePanel):
    """
    主题管理面板
    允许用户在不同主题之间切换
    """
    
    # 主题切换信号
    theme_changed = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__("主题管理", parent)
        self.current_theme = "main"
        self.setup_theme_ui()
        
    def setup_theme_ui(self):
        """设置主题管理UI"""
        # 主题选择组
        theme_group = QGroupBox("选择主题")
        theme_layout = QVBoxLayout(theme_group)
        
        # 主题选项
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("主要主题", "main")
        self.theme_combo.addItem("深色主题", "dark")
        self.theme_combo.addItem("浅色主题", "light")
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        theme_layout.addWidget(self.theme_combo)
        
        # 主题预览
        preview_group = QGroupBox("主题预览")
        preview_layout = QVBoxLayout(preview_group)
        
        # 各种控件预览
        # 文本输入框
        preview_layout.addWidget(QLabel("文本输入框:"))
        self.preview_line_edit = QLineEdit()
        self.preview_line_edit.setPlaceholderText("请输入文本...")
        preview_layout.addWidget(self.preview_line_edit)
        
        # 复选框
        preview_layout.addWidget(QLabel("复选框:"))
        checkbox_layout = QHBoxLayout()
        self.preview_checkbox1 = QCheckBox("选项1")
        self.preview_checkbox2 = QCheckBox("选项2")
        checkbox_layout.addWidget(self.preview_checkbox1)
        checkbox_layout.addWidget(self.preview_checkbox2)
        preview_layout.addLayout(checkbox_layout)
        
        # 单选按钮
        preview_layout.addWidget(QLabel("单选按钮:"))
        radio_layout = QHBoxLayout()
        self.radio_group = QButtonGroup()
        self.preview_radio1 = QRadioButton("选项A")
        self.preview_radio2 = QRadioButton("选项B")
        self.radio_group.addButton(self.preview_radio1)
        self.radio_group.addButton(self.preview_radio2)
        radio_layout.addWidget(self.preview_radio1)
        radio_layout.addWidget(self.preview_radio2)
        preview_layout.addLayout(radio_layout)
        
        # 文本显示框
        preview_layout.addWidget(QLabel("文本显示框:"))
        self.preview_text_edit = QTextEdit()
        self.preview_text_edit.setMaximumHeight(60)
        self.preview_text_edit.setPlaceholderText("这里是文本显示区域...")
        preview_layout.addWidget(self.preview_text_edit)
        
        # 按钮预览
        preview_layout.addWidget(QLabel("按钮:"))
        button_layout = QHBoxLayout()
        self.preview_button1 = QPushButton("确定")
        self.preview_button2 = QPushButton("取消")
        button_layout.addWidget(self.preview_button1)
        button_layout.addWidget(self.preview_button2)
        preview_layout.addLayout(button_layout)
        
        # 添加到内容布局
        self.add_content_widget(theme_group)
        self.add_content_widget(preview_group)
        
        # 底部按钮
        self.apply_button = QPushButton("应用")
        self.apply_button.clicked.connect(self.apply_theme)
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.close_panel)
        
        self.add_button(self.apply_button)
        self.add_button(self.cancel_button)
        
    def on_theme_changed(self, text):
        """主题选择改变时的处理"""
        theme_key = self.theme_combo.currentData()
        if theme_key != self.current_theme:
            self.current_theme = theme_key
            self.update_preview_theme()
            
    def update_preview_theme(self):
        """更新预览控件的主题"""
        # 这里可以根据当前主题更新预览控件的样式
        # 实际应用中，这将通过样式表或调色板实现
        pass
            
    def apply_theme(self):
        """应用选定的主题"""
        theme_key = self.theme_combo.currentData()
        self.theme_changed.emit(theme_key)
        self.close_panel()
        
    def close_panel(self):
        """关闭面板"""
        self.hide()


# 示例用法
if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication, QMainWindow
    import sys
    
    app = QApplication(sys.argv)
    
    # 创建主窗口用于测试
    main_window = QMainWindow()
    main_window.setWindowTitle("面板测试")
    main_window.setGeometry(100, 100, 400, 300)
    
    # 创建主题管理面板
    theme_panel = ThemeManagerPanel()
    theme_panel.theme_changed.connect(lambda theme: print(f"切换到主题: {theme}"))
    
    # 将面板添加到主窗口
    central_widget = QWidget()
    main_window.setCentralWidget(central_widget)
    
    layout = QVBoxLayout(central_widget)
    layout.addWidget(theme_panel)
    
    main_window.show()
    
    sys.exit(app.exec())