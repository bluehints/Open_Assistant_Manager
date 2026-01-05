#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QSplitter, QMessageBox, QLabel, QDialog,
    QStackedWidget, QSizePolicy
)
from PySide6.QtCore import Qt, QSize
from controllers.main_controller import MainController
from views.widgets.file_tree_view import FileTreeView
from views.widgets.loading_overlay import LoadingOverlay
from views.widgets.search_bar import SearchBar


class MainWindow(QMainWindow):
    """主窗口类 - 集成式预览"""
    
    def __init__(self, controller: MainController):
        super().__init__()
        self.controller = controller
        self.file_tree_view = FileTreeView()
        self.loading_overlay = None
        self.search_bar = None
        self.preview_widget = None
        self._current_preview_path = None
        self.preview_manager = None
        
        self.init_ui()
        self.setup_connections()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("Open资料助手")
        self.setGeometry(100, 100, 1200, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.create_function_bar(main_layout)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        self.file_tree_view.set_controller(self.controller)
        
        tree_container = QWidget()
        tree_layout = QVBoxLayout(tree_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.setSpacing(0)
        
        self.search_bar = SearchBar()
        self.search_bar.hide()
        tree_layout.addWidget(self.search_bar)
        
        tree_layout.addWidget(self.file_tree_view)
        
        tree_container.setStyleSheet("""
            QWidget {
                border: none;
            }
        """)
        
        splitter.addWidget(tree_container)
        
        self.create_preview_area(splitter)
        
        splitter.setSizes([320, 880])
        
        self.loading_overlay = LoadingOverlay(central_widget)
        self.loading_overlay.hide()
        
    def create_function_bar(self, layout):
        """创建左侧功能条"""
        function_bar = QWidget()
        function_bar.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
                border-right: none;
            }
            QPushButton {
                border: none;
                background-color: transparent;
                color: #333333;
                font-size: 32px;
                padding: 12px 0px;
                border-radius: 6px;
                margin: 0 4px;
            }
            QPushButton:hover {
                background-color: #F0F9FF;
                border: 1px solid #E1F0FF;
            }
            QPushButton:pressed {
                background-color: #E3F2FD;
                border: 1px solid #BBDEFB;
            }
        """)
        function_bar.setFixedWidth(60)
        
        bar_layout = QVBoxLayout(function_bar)
        bar_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        bar_layout.setContentsMargins(0, 20, 0, 0)
        bar_layout.setSpacing(12)
        
        open_btn = QPushButton("📂")
        open_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #333333;
                font-size: 32px;
                padding: 12px 0px;
                border-radius: 6px;
                margin: 0 4px;
            }
            QPushButton:hover {
                background-color: #F0F9FF;
                border: 1px solid #E1F0FF;
            }
            QPushButton:pressed {
                background-color: #E3F2FD;
                border: 1px solid #BBDEFB;
            }
        """)
        open_btn.setToolTip("打开项目（选择文件夹加载）")
        open_btn.clicked.connect(self.open_project)
        bar_layout.addWidget(open_btn)
        
        search_btn = QPushButton("🔍")
        search_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #333333;
                font-size: 32px;
                padding: 12px 0px;
                border-radius: 6px;
                margin: 0 4px;
            }
            QPushButton:hover {
                background-color: #F0F9FF;
                border: 1px solid #E1F0FF;
            }
            QPushButton:pressed {
                background-color: #E3F2FD;
                border: 1px solid #BBDEFB;
            }
        """)
        search_btn.setToolTip("搜索")
        search_btn.clicked.connect(self.toggle_search_bar)
        bar_layout.addWidget(search_btn)

        layout.addWidget(function_bar)
        
    def create_preview_area(self, parent):
        """创建预览区域"""
        self.preview_container = QWidget()
        self.preview_container.setStyleSheet("""
            QWidget {
                border: none;
                background-color: #2d2d2d;
            }
        """)
        self.preview_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        self.preview_layout = QVBoxLayout(self.preview_container)
        self.preview_layout.setContentsMargins(0, 0, 0, 0)
        self.preview_layout.setSpacing(0)
        
        self._show_placeholder()
        
        parent.addWidget(self.preview_container)
        
    def setup_connections(self):
        """设置信号连接"""
        self.controller.operation_started.connect(self.on_operation_started)
        self.controller.operation_finished.connect(self.on_operation_finished)
        self.controller.error_occurred.connect(self.show_error_message)
        
        self.controller.tree_model.loading_progress.connect(self.on_loading_progress)
        
        self.file_tree_view.node_selected.connect(self.on_node_selected)
        
        if self.search_bar:
            self.search_bar.search_requested.connect(self.perform_search)
            self.search_bar.search_mode_changed.connect(self.on_search_mode_changed)
            self.search_bar.previous_requested.connect(self.navigate_to_previous_match)
            self.search_bar.next_requested.connect(self.navigate_to_next_match)
            self.file_tree_view.match_info_updated.connect(self.on_match_info_updated)
        
    def open_project(self):
        """打开项目文件夹"""
        if self.controller.app_initializer:
            recent_projects = self.controller.app_initializer.config_manager.get_recent_projects()
        else:
            recent_projects = []
        
        from views.widgets.recent_projects_dialog import RecentProjectsDialog
        dialog = RecentProjectsDialog(recent_projects, self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            folder_path = dialog.get_selected_path()
            if folder_path:
                self.controller.tree_model.async_loader.progress_changed.connect(
                    self.controller.tree_model._on_progress_changed
                )
                self.controller.set_root_path(folder_path)
            
    def on_operation_started(self, operation: str):
        """处理操作开始"""
        if operation == "加载项目":
            self.loading_overlay.show()
            self.loading_overlay.set_message(f"正在{operation}...")
            self.loading_overlay.set_progress(0, 100)
            
    def on_operation_finished(self, operation: str, success: bool):
        """处理操作完成"""
        if operation == "加载项目":
            self.loading_overlay.hide()
            
            if success:
                root_node = self.controller.get_root_node()
                if root_node:
                    self.file_tree_view.load_root_node(root_node)
            else:
                self.show_error_message(f"{operation}失败")
    
    def on_loading_progress(self, current: int, total: int):
        """处理加载进度更新"""
        if self.loading_overlay and self.loading_overlay.isVisible():
            self.loading_overlay.set_progress(current, total)
                
    def on_node_selected(self, node):
        """处理节点选中 - 更新预览区域"""
        if node and node.is_file:
            self._load_preview(node.path)
        else:
            self._show_placeholder()
        
    def _load_preview(self, file_path: str):
        """加载预览"""
        if self._current_preview_path == file_path and self.preview_widget:
            return
        
        self._current_preview_path = file_path
        
        while self.preview_layout.count():
            item = self.preview_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        try:
            if self.preview_manager is None:
                from services.preview_manager import PreviewManager
                self.preview_manager = PreviewManager()
            
            self.preview_widget = self.preview_manager.create_preview_widget(file_path)
            
            if self.preview_widget:
                self.preview_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
                self.preview_layout.addWidget(self.preview_widget)
                
                if hasattr(self.preview_widget, 'load_file'):
                    self.preview_widget.load_file(file_path)
            else:
                from services.native_preview_service import SimplePreviewWidget
                self.preview_widget = SimplePreviewWidget()
                self.preview_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
                self.preview_layout.addWidget(self.preview_widget)
                self.preview_widget.load_file(file_path)
                
        except Exception as e:
            self._show_error(f"无法预览文件: {str(e)}")

    def _show_error(self, message: str):
        """显示错误消息"""
        while self.preview_layout.count():
            item = self.preview_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 14px;
                padding: 20px;
                background-color: #2d2d2d;
            }
        """)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_layout.addWidget(label)

    def _show_placeholder(self):
        """显示占位符"""
        while self.preview_layout.count():
            item = self.preview_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        placeholder = QLabel("选择文件进行预览\n\n支持 Office 文档原生集成预览")
        placeholder.setStyleSheet("""
            QLabel {
                color: #999999;
                font-size: 14px;
                padding: 20px;
                background-color: #2d2d2d;
            }
        """)
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview_layout.addWidget(placeholder)
        
    def show_error_message(self, message: str):
        """显示错误消息"""
        QMessageBox.critical(self, "错误", message)
        
    def toggle_search_bar(self):
        """切换搜索栏显示状态"""
        if self.search_bar:
            if self.search_bar.isVisible():
                self.search_bar.hide()
            else:
                self.search_bar.show()
                self.search_bar.focus_search_input()
                
    def show_search_bar(self):
        """显示搜索栏"""
        if self.search_bar:
            self.search_bar.show()
            self.search_bar.focus_search_input()
            
    def hide_search_bar(self):
        """隐藏搜索栏"""
        if self.search_bar:
            self.search_bar.clear_search()
            self.search_bar.hide()
            
    def perform_search(self, search_term: str):
        """执行搜索"""
        if self.controller:
            if search_term:
                use_regex = False
                if self.search_bar:
                    use_regex = self.search_bar.is_regex_enabled()
                
                self.controller.search_nodes(search_term, use_regex)
            else:
                self.controller.reset_search()
            
    def on_search_mode_changed(self, is_regex: bool):
        """处理搜索模式切换"""
        pass
    
    def navigate_to_previous_match(self):
        """导航到上一个匹配项"""
        self.file_tree_view.navigate_to_previous_match()
        
    def navigate_to_next_match(self):
        """导航到下一个匹配项"""
        self.file_tree_view.navigate_to_next_match()
        
    def on_match_info_updated(self, current_index, total_count):
        """处理匹配信息更新"""
        if self.search_bar:
            self.search_bar.update_match_info(current_index, total_count)
