#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
属性对话框
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QDialogButtonBox, QFrame, QScrollArea, QWidget
)
from PySide6.QtCore import Qt


class PropertiesDialog(QDialog):
    """属性对话框"""
    
    def __init__(self, parent=None, title="属性", properties=None):
        super().__init__(parent)
        self.setWindowTitle(f"{title} - 属性")
        self.setMinimumWidth(400)
        self.setMaximumHeight(500)
        
        self.properties = properties or {}
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(8)
        
        # 定义中文标签映射
        label_mapping = {
            "name": "名称",
            "path": "路径",
            "type": "类型",
            "size": "大小",
            "created": "创建时间",
            "modified": "修改时间",
            "accessed": "访问时间",
            "extension": "扩展名",
            "is_dir": "是否文件夹",
            "is_locked": "是否锁定",
            "readonly": "只读",
            "locked": "锁定",
            "children": "子项数",
            "depth": "深度"
        }
        
        # 添加属性项
        for key, value in self.properties.items():
            item_layout = QHBoxLayout()
            
            # 使用中文标签，如果找不到映射则使用原键名
            display_key = label_mapping.get(key, key)
            key_label = QLabel(f"{display_key}:")
            key_label.setStyleSheet("font-weight: bold;")
            key_label.setMinimumWidth(80)
            
            value_label = QLabel(str(value))
            value_label.setWordWrap(True)
            
            item_layout.addWidget(key_label)
            item_layout.addWidget(value_label, 1)  # 拉伸因子为1
            
            content_layout.addLayout(item_layout)
        
        # 添加分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        content_layout.addWidget(separator)
        
        # 添加占位符以填充空间
        content_layout.addStretch()
        
        scroll_area.setWidget(content_widget)
        layout.addWidget(scroll_area)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.reject)
        # 将"Close"按钮的文本改为中文
        close_button = button_box.button(QDialogButtonBox.StandardButton.Close)
        close_button.setText("关闭")
        layout.addWidget(button_box)
