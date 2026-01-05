#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
最近项目对话框
显示最近打开的项目列表，允许用户快速选择
"""

import os
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, 
    QLabel, QFileDialog, QListWidgetItem, QFrame
)


class RecentProjectsDialog(QDialog):
    """最近项目对话框"""
    
    # 信号：当用户选择了一个项目路径时发出
    project_selected = Signal(str)
    
    def __init__(self, recent_projects: list, parent=None):
        super().__init__(parent)
        self.recent_projects = recent_projects
        self.selected_path = None
        self._setup_ui()
        self._setup_connections()
        self._populate_recent_projects()
        
    def _setup_ui(self):
        """设置界面"""
        self.setWindowTitle("打开项目")
        self.resize(500, 400)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # 标题
        title_label = QLabel("选择项目文件夹")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                padding: 10px 0;
            }
        """)
        layout.addWidget(title_label)
        
        # 最近项目列表
        self.projects_list = QListWidget()
        self.projects_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #eee;
            }
            QListWidget::item:hover {
                background-color: #f0f0f0;
            }
            QListWidget::item:selected {
                background-color: #0078d4;
                color: white;
            }
        """)
        layout.addWidget(QLabel("最近项目:"))
        layout.addWidget(self.projects_list)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 浏览按钮
        self.browse_button = QPushButton("浏览...")
        self.browse_button.setStyleSheet("""
            QPushButton {
                padding: 8px 16px;
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        
        # 打开按钮
        self.open_button = QPushButton("打开")
        self.open_button.setStyleSheet("""
            QPushButton {
                padding: 8px 16px;
                background-color: #0078d4;
                color: white;
                border: 1px solid #005a9e;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
                border: 1px solid #999999;
            }
        """)
        self.open_button.setEnabled(False)
        
        # 取消按钮
        self.cancel_button = QPushButton("取消")
        self.cancel_button.setStyleSheet("""
            QPushButton {
                padding: 8px 16px;
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        
        button_layout.addWidget(self.browse_button)
        button_layout.addStretch()
        button_layout.addWidget(self.open_button)
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
        
    def _setup_connections(self):
        """设置信号连接"""
        self.browse_button.clicked.connect(self._browse_project)
        self.open_button.clicked.connect(self._open_selected_project)
        # 连接取消按钮
        self.cancel_button.clicked.connect(self.reject)
        
        self.projects_list.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.projects_list.itemSelectionChanged.connect(self._on_selection_changed)
        
    def _populate_recent_projects(self):
        """填充最近项目列表"""
        self.projects_list.clear()
        for project_path in self.recent_projects:
            if os.path.exists(project_path):
                item = QListWidgetItem(project_path)
                item.setToolTip(project_path)
                self.projects_list.addItem(item)
                
    def _browse_project(self):
        """浏览项目文件夹"""
        folder_path = QFileDialog.getExistingDirectory(
            self, "选择项目文件夹", "", 
            QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks
        )
        
        if folder_path:
            self.selected_path = folder_path
            self.accept()
            
    def _open_selected_project(self):
        """打开选中的项目"""
        current_item = self.projects_list.currentItem()
        if current_item:
            self.selected_path = current_item.text()
            self.accept()
            
    def _on_item_double_clicked(self, item):
        """双击项目项"""
        self.selected_path = item.text()
        self.accept()
        
    def _on_selection_changed(self):
        """选择项改变"""
        has_selection = len(self.projects_list.selectedItems()) > 0
        self.open_button.setEnabled(has_selection)
        
    def get_selected_path(self):
        """获取选中的路径"""
        return self.selected_path