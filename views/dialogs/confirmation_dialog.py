#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
确认对话框
用于删除操作等需要确认的场景
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QCheckBox, QDialogButtonBox, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon


class ConfirmationDialog(QDialog):
    """确认对话框"""
    
    def __init__(self, parent=None, title="确认", message="", show_permanent_delete=False):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        
        self.result = QMessageBox.StandardButton.Cancel
        self.permanent_delete = False
        
        self.init_ui(title, message, show_permanent_delete)
    
    def init_ui(self, title, message, show_permanent_delete):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 消息内容
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setStyleSheet("font-size: 14px; padding: 10px;")
        layout.addWidget(message_label)
        
        # 永久删除复选框
        if show_permanent_delete:
            self.permanent_checkbox = QCheckBox("永久删除（不经过回收站）")
            self.permanent_checkbox.setStyleSheet("padding: 10px;")
            layout.addWidget(self.permanent_checkbox)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        if show_permanent_delete:
            # 三个按钮：是（到回收站）、否（永久删除）、取消
            yes_btn = QPushButton("是（移动到回收站）")
            no_btn = QPushButton("否（永久删除）")
            cancel_btn = QPushButton("取消")
            
            yes_btn.clicked.connect(lambda: self._on_button_clicked(QMessageBox.StandardButton.Yes))
            no_btn.clicked.connect(lambda: self._on_button_clicked(QMessageBox.StandardButton.No))
            cancel_btn.clicked.connect(lambda: self._on_button_clicked(QMessageBox.StandardButton.Cancel))
            
            button_layout.addWidget(yes_btn)
            button_layout.addWidget(no_btn)
            button_layout.addWidget(cancel_btn)
        else:
            # 标准确认按钮
            button_box = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Yes | 
                QDialogButtonBox.StandardButton.No
            )
            button_box.accepted.connect(lambda: self._on_button_clicked(QMessageBox.StandardButton.Yes))
            button_box.rejected.connect(lambda: self._on_button_clicked(QMessageBox.StandardButton.No))
            button_layout.addWidget(button_box)
        
        layout.addLayout(button_layout)
    
    def _on_button_clicked(self, button):
        """按钮点击处理"""
        self.result = button
        
        if hasattr(self, 'permanent_checkbox'):
            self.permanent_delete = self.permanent_checkbox.isChecked()
        
        self.accept()
    
    def exec(self):
        """执行对话框"""
        super().exec()
        return self.result