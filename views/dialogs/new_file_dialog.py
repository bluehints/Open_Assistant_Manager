#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新建文件对话框
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QComboBox, QPushButton, QDialogButtonBox
)
from PySide6.QtCore import Qt


class NewFileDialog(QDialog):
    """新建文件对话框"""
    
    # 文件类型映射
    FILE_TYPES = [
        (".txt", "文本文档"),
        (".md", "Markdown文档"),
        (".json", "JSON文件"),
        (".xml", "XML文件"),
        (".csv", "CSV文件"),
        (".py", "Python脚本"),
        (".js", "JavaScript文件"),
        (".html", "HTML文件"),
        (".css", "CSS样式表"),
        (".sql", "SQL文件"),
    ]
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("新建文件")
        self.setMinimumWidth(300)
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 文件名输入
        name_layout = QHBoxLayout()
        name_label = QLabel("文件名:")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("新建文件")
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_edit)
        layout.addLayout(name_layout)
        
        # 文件类型选择
        type_layout = QHBoxLayout()
        type_label = QLabel("文件类型:")
        self.type_combo = QComboBox()
        
        for ext, desc in self.FILE_TYPES:
            self.type_combo.addItem(f"{desc} ({ext})", ext)
        
        type_layout.addWidget(type_label)
        type_layout.addWidget(self.type_combo)
        layout.addLayout(type_layout)
        
        # 按钮
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def get_result(self):
        """获取结果"""
        name = self.name_edit.text().strip()
        if not name:
            name = "新建文件"
        
        ext = self.type_combo.currentData()
        
        return name, ext