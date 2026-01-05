#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件树视图
显示文件树，处理用户交互
"""

import os
from typing import Optional, List

from PySide6.QtWidgets import (
    QTreeWidget, QTreeWidgetItem, QMenu, QInputDialog, 
    QMessageBox, QApplication, QWidget, QStyle, QHeaderView,
    QAbstractItemView, QLabel
)
from PySide6.QtCore import (
    Qt, Signal, QPoint, QTimer, QMimeData, QByteArray, 
    QDataStream, QIODevice, QEvent, QUrl
)
from PySide6.QtGui import (
    QIcon, QColor, QBrush, QAction, QDrag, QPixmap, 
    QPalette, QCursor, QKeySequence, QPainter, QPen, QFont
)

from models.file_node import TreeNode, NodeType, NodeStatus
from controllers.main_controller import MainController
from views.dialogs.new_file_dialog import NewFileDialog
from views.dialogs.properties_dialog import PropertiesDialog
from views.dialogs.confirmation_dialog import ConfirmationDialog


class FileTreeView(QTreeWidget):
    """
    文件树视图组件
    显示文件和文件夹的树状结构
    """
    
    # 信号定义
    node_selected = Signal(TreeNode)
    node_double_clicked = Signal(TreeNode)
    match_info_updated = Signal(int, int)  # 匹配信息更新（当前索引，总数）
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.controller = None
        self.current_selected_path = None
        self.current_selected_node = None
        self.lazy_load_timer = QTimer(self)
        self.lazy_load_timer.setSingleShot(True)
        self.lazy_load_timer.timeout.connect(self._lazy_load_expanded)
        
        # 搜索相关
        self.matched_items = []
        self.current_match_index = 0
        
        # 拖拽相关
        self.is_dragging = False
        self.drag_start_position = None
        self.drag_source_item = None
        
        # 初始化UI
        self._setup_ui()
        self._init_icons()
    
    def _setup_ui(self):
        """初始化UI"""
        self.setHeaderHidden(True)  # 隐藏标题栏
        self.setAnimated(False)
        
        # 恢复水平滚动条，保持垂直滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # 强制启用滚动条
        self.setAutoScroll(True)
        self.setUniformRowHeights(True)
        
        # 设置拖拽支持
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        
        # 连接信号
        self.itemClicked.connect(self._on_item_clicked)
        self.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.itemExpanded.connect(self._on_item_expanded)
        self.itemCollapsed.connect(self._on_item_collapsed)
        
        # 设置选择模式（支持多选）
        self.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.setSelectionBehavior(QTreeWidget.SelectionBehavior.SelectRows)
        
        # 设置上下文菜单策略
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        
        # 确保水平滚动条能在内容过长时正常显示
        self.setItemsExpandable(True)
        self.setRootIsDecorated(True)
        
        # 设置列宽调整模式
        self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        
        # 设置样式，确保与功能条无缝连接
        self.setStyleSheet("""
            QTreeWidget {
                border: none;
            }
        """)
    
    def _init_icons(self):
        """初始化图标"""
        # 使用emoji图标替代SVG图标
        self.folder_icon = "📁"
        self.folder_open_icon = "📂"
        self.file_icon = "📄"
        self.locked_icon = "🔒"
        
        # 自定义图标映射
        self.extension_icons = {
            '.txt': "📝",
            '.md': "📝",
            '.py': "🐍",
            '.js': "📜",
            '.html': "🌐",
            '.css': "🎨",
            '.json': "📊",
            '.xml': "📋",
            '.csv': "📈",
            '.pdf': "📕",
            '.doc': "📘",
            '.docx': "📘",
            '.xls': "📗",
            '.xlsx': "📗",
            '.ppt': "📙",
            '.pptx': "📙",
            '.zip': "📦",
            '.rar': "📦",
            '.7z': "📦",
            '.jpg': "🖼️",
            '.jpeg': "🖼️",
            '.png': "🖼️",
            '.gif': "🖼️",
            '.mp3': "🎵",
            '.mp4': "🎬",
            '.avi': "🎬",
        }
    
    def set_controller(self, controller: MainController):
        """设置控制器"""
        self.controller = controller
        
        # 连接控制器信号
        self.controller.tree_loaded.connect(self._on_tree_loaded)
        self.controller.operation_started.connect(self._on_operation_started)
        self.controller.operation_finished.connect(self._on_operation_finished)
        self.controller.error_occurred.connect(self._show_error_message)
        
        # 连接剪贴板状态变化信号
        if hasattr(controller, 'clipboard_state_changed'):
            controller.clipboard_state_changed.connect(self._on_clipboard_state_changed)
        
        # 连接模型信号
        if self.controller.tree_model:
            self.controller.tree_model.nodes_loaded.connect(self._on_nodes_loaded)
            self.controller.tree_model.node_added.connect(self._on_node_added)
            self.controller.tree_model.node_updated.connect(self._on_node_updated)
            self.controller.tree_model.node_removed.connect(self._on_node_removed)
            self.controller.tree_model.node_moved.connect(self._on_node_moved)
            self.controller.tree_model.loading_progress.connect(self._on_loading_progress)
            self.controller.tree_model.filter_changed.connect(self._on_filter_changed)
    
    def load_root_node(self, root_node: TreeNode):
        """加载根节点"""
        if not root_node:
            return
        
        self.clear()
        
        # 创建根项
        root_item = self._create_tree_item(root_node)
        self.addTopLevelItem(root_item)
        root_item.setExpanded(True)
        
        # 加载子节点
        self._load_children(root_node.path, root_item)
        
    def load_filtered_tree(self, root_node: TreeNode):
        """加载过滤后的树"""
        if not root_node or not self.controller or not self.controller.tree_model:
            return
        
        self.clear()
        
        # 检查根节点是否应该显示
        if not self.controller.tree_model.is_node_visible(root_node.path):
            # 检查是否有任何节点可见
            any_visible = False
            def check_visibility_recursive(node):
                nonlocal any_visible
                if self.controller.tree_model.is_node_visible(node.path):
                    any_visible = True
                    return
                # 检查子节点
                children = self.controller.get_children(node.path)
                for child in children:
                    check_visibility_recursive(child)
            
            check_visibility_recursive(root_node)
            
            if not any_visible:
                return  # 不在这里显示提示，让_on_filter_changed处理
        
        # 创建根项
        root_item = self._create_tree_item(root_node)
        self.addTopLevelItem(root_item)
        root_item.setExpanded(True)
        
        # 加载过滤后的子节点
        self._load_children_filtered(root_node.path, root_item)
    
    def _create_tree_item(self, node: TreeNode) -> QTreeWidgetItem:
        """创建树项"""
        # 获取图标
        icon = self._get_icon_for_node(node)
        
        # 创建带有图标的项
        item = QTreeWidgetItem([f"{icon} {node.name}" if icon else node.name])
        
        # 设置数据
        item.setData(0, Qt.ItemDataRole.UserRole, node.path)
        item.setData(0, Qt.ItemDataRole.UserRole + 1, node)
        
        # 设置状态
        if node.is_locked:
            item.setForeground(0, QColor(128, 128, 128))
            item.setToolTip(0, f"{node.name} (已锁定)")
        elif node.status == NodeStatus.CUT:
            item.setForeground(0, QColor(255, 0, 0))
        else:
            item.setForeground(0, QColor(0, 0, 0))
        
        # 设置展开状态
        item.setExpanded(node.is_expanded)
        
        # 如果是文件夹，设置子项指示器
        if node.is_dir:
            item.setChildIndicatorPolicy(
                QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator if node.has_children
                else QTreeWidgetItem.ChildIndicatorPolicy.DontShowIndicator
            )
        
        return item
    
    def _get_icon_for_node(self, node: TreeNode) -> str:
        """获取节点图标"""
        if node.is_locked:
            return self.locked_icon
        elif node.is_dir:
            # 根据文件夹状态返回不同的图标
            if node.is_expanded:
                return self.folder_open_icon
            else:
                return self.folder_icon
        else:
            # 根据文件扩展名返回不同的图标
            icon = self.extension_icons.get(node.extension.lower())
            if icon:
                return icon
            else:
                # 返回默认文件图标
                return self.file_icon
    
    def _load_children(self, parent_path: str, parent_item: QTreeWidgetItem):
        """加载子节点"""
        if not self.controller:
            return
        
        # 获取子节点
        children = self.controller.get_children(parent_path)
        
        # 清空现有子项
        parent_item.takeChildren()
        
        # 添加子项
        for child in children:
            child_item = self._create_tree_item(child)
            parent_item.addChild(child_item)
            
            # 如果子节点是展开的，递归加载
            if child.is_expanded and child.is_dir:
                self._load_children(child.path, child_item)
        
        # 更新父项的指示器
        parent_item.setChildIndicatorPolicy(
            QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator if children
            else QTreeWidgetItem.ChildIndicatorPolicy.DontShowIndicator
        )
    
    def _load_children_filtered(self, parent_path: str, parent_item: QTreeWidgetItem):
        """加载过滤后的子节点"""
        if not self.controller:
            return
        
        # 获取子节点
        children = self.controller.get_children(parent_path)
        
        # 清空现有子项
        parent_item.takeChildren()
        
        # 添加子项（考虑过滤状态）
        visible_children = []
        if self.controller.tree_model and self.controller.tree_model.is_filtered:
            for child in children:
                # 检查子节点是否应该显示
                if self.controller.tree_model.is_node_visible(child.path):
                    visible_children.append(child)
                    
                    # 创建子项
                    child_item = self._create_tree_item(child)
                    parent_item.addChild(child_item)
                    
                    # 如果子节点是文件夹，递归加载其子节点（即使未展开也要加载以确保搜索完整性）
                    if child.is_dir:
                        self._load_children_filtered(child.path, child_item)
        else:
            # 非过滤状态，显示所有子节点
            visible_children = children
            for child in children:
                # 创建子项
                child_item = self._create_tree_item(child)
                parent_item.addChild(child_item)
                
                # 如果子节点是文件夹且应该展开，递归加载其子节点
                if child.is_dir and child.is_expanded:
                    self._load_children_filtered(child.path, child_item)
        
        # 更新父项的指示器
        parent_item.setChildIndicatorPolicy(
            QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator if visible_children
            else QTreeWidgetItem.ChildIndicatorPolicy.DontShowIndicator
        )
    
    def _on_tree_loaded(self, root_node: TreeNode):
        """处理树加载完成"""
        self.load_root_node(root_node)
    
    def _on_nodes_loaded(self, nodes: List[TreeNode]):
        """处理一批节点加载"""
        # 批量更新树
        for node in nodes:
            self._update_tree_for_node(node)
    
    def _on_node_added(self, node: TreeNode):
        """处理节点添加"""
        self._update_tree_for_node(node)
    
    def _on_filter_changed(self, filtered: bool):
        """处理过滤状态变化"""
        # 重新加载当前显示的树以反映过滤状态
        if self.controller and self.controller.tree_model.root_node:
            if filtered:
                self.load_filtered_tree(self.controller.tree_model.root_node)
                
                # 检查是否有可见节点，如果没有则显示提示
                if self.topLevelItemCount() == 0:
                    no_match_item = QTreeWidgetItem(["没有找到匹配的节点"])
                    no_match_item.setFlags(Qt.ItemFlag.NoItemFlags)
                    no_match_item.setForeground(0, QColor(128, 128, 128))
                    self.addTopLevelItem(no_match_item)
                    # 通知搜索栏更新匹配信息
                    if hasattr(self, 'match_info_updated'):
                        self.match_info_updated.emit(0, 0)
                else:
                    # 展开所有节点并聚焦第一个匹配项
                    self.expandAll()
                    self._focus_first_visible_item()
                    # 通知搜索栏更新匹配信息
                    self._update_match_info()
            else:
                # 重置为完整树
                self.load_root_node(self.controller.tree_model.root_node)
                # 通知搜索栏更新匹配信息
                if hasattr(self, 'match_info_updated'):
                    self.match_info_updated.emit(0, 0)
    
    def _on_node_updated(self, node: TreeNode):
        """处理节点更新"""
        self._update_tree_for_node(node)
    
    def _on_node_removed(self, path: str):
        """处理节点移除"""
        item = self._find_item_by_path(path)
        if item:
            parent = item.parent()
            if parent:
                parent.removeChild(item)
            else:
                self.takeTopLevelItem(self.indexOfTopLevelItem(item))
    
    def _on_node_moved(self, old_path: str, new_path: str):
        """处理节点移动"""
        # 移除旧项
        old_item = self._find_item_by_path(old_path)
        if old_item:
            parent = old_item.parent()
            if parent:
                parent.removeChild(old_item)
            else:
                self.takeTopLevelItem(self.indexOfTopLevelItem(old_item))
        
        # 添加新项
        node = self.controller.tree_model.get_node(new_path) if self.controller else None
        if node:
            self._update_tree_for_node(node)
    
    def _update_tree_for_node(self, node: TreeNode):
        """更新树中的节点"""
        # 检查节点是否应该显示（在过滤状态下）
        if self.controller and self.controller.tree_model and self.controller.tree_model.is_filtered and not self.controller.tree_model.is_node_visible(node.path):
            # 如果节点不应该显示，移除它（如果存在）
            item_to_remove = self._find_item_by_path(node.path)
            if item_to_remove:
                parent = item_to_remove.parent()
                if parent:
                    parent.removeChild(item_to_remove)
                else:
                    self.takeTopLevelItem(self.indexOfTopLevelItem(item_to_remove))
            return
        # 查找父项
        parent_item = self._find_item_by_path(node.parent_path)
        
        if parent_item:
            # 查找是否已存在
            existing_item = None
            for i in range(parent_item.childCount()):
                child = parent_item.child(i)
                if child.data(0, Qt.ItemDataRole.UserRole) == node.path:
                    existing_item = child
                    break
            
            if existing_item:
                # 更新现有项
                icon = self._get_icon_for_node(node)
                existing_item.setText(0, f"{icon} {node.name}" if icon else node.name)
                existing_item.setData(0, Qt.ItemDataRole.UserRole + 1, node)
                
                # 更新状态
                if node.is_locked:
                    existing_item.setForeground(0, QColor(128, 128, 128))
                elif node.status == NodeStatus.CUT:
                    existing_item.setForeground(0, QColor(255, 0, 0))
                else:
                    existing_item.setForeground(0, QColor(0, 0, 0))
            else:
                # 添加新项
                new_item = self._create_tree_item(node)
                parent_item.addChild(new_item)
                
                # 排序
                parent_item.sortChildren(0, Qt.SortOrder.AscendingOrder)
                
                # 更新父项指示器
                if not parent_item.childIndicatorPolicy() == QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator:
                    parent_item.setChildIndicatorPolicy(
                        QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator
                    )
        else:
            # 可能是根节点
            if node.parent_path == "":
                root_item = self._find_item_by_path(node.path)
                if not root_item and self.topLevelItemCount() == 0:
                    root_item = self._create_tree_item(node)
                    self.addTopLevelItem(root_item)
    
    def _find_item_by_path(self, path: str) -> Optional[QTreeWidgetItem]:
        """根据路径查找树项"""
        def find_item_recursive(item: QTreeWidgetItem, target_path: str) -> Optional[QTreeWidgetItem]:
            if item.data(0, Qt.ItemDataRole.UserRole) == target_path:
                return item
            
            for i in range(item.childCount()):
                found = find_item_recursive(item.child(i), target_path)
                if found:
                    return found
            
            return None
        
        # 搜索顶层项
        for i in range(self.topLevelItemCount()):
            item = self.topLevelItem(i)
            found = find_item_recursive(item, path)
            if found:
                return found
        
        return None
    
    def _focus_first_visible_item(self):
        """聚焦第一个可见项"""
        def find_first_visible_item_recursive(item: QTreeWidgetItem) -> Optional[QTreeWidgetItem]:
            # 检查当前项是否可见
            if item.isHidden() == False and item.flags() & Qt.ItemFlag.ItemIsSelectable:
                return item
            
            # 递归检查子项
            for i in range(item.childCount()):
                found = find_first_visible_item_recursive(item.child(i))
                if found:
                    return found
            
            return None
        
        # 查找第一个可见项
        for i in range(self.topLevelItemCount()):
            item = self.topLevelItem(i)
            first_visible = find_first_visible_item_recursive(item)
            if first_visible:
                self.setCurrentItem(first_visible)
                self.scrollToItem(first_visible, QAbstractItemView.ScrollHint.PositionAtCenter)
                break
                
    def _update_match_info(self):
        """更新匹配信息"""
        # 收集所有可见的匹配项
        self.matched_items = []
        self._collect_visible_items_recursive(self.invisibleRootItem())
        self.current_match_index = 0
        
        # 通知搜索栏更新匹配信息
        self.match_info_updated.emit(self.current_match_index + 1, len(self.matched_items))
        
    def _collect_visible_items_recursive(self, item: QTreeWidgetItem):
        """递归收集可见项"""
        # 检查项是否真正匹配搜索条件
        node = item.data(0, Qt.ItemDataRole.UserRole + 1)
        if node and hasattr(node, 'is_matched') and node.is_matched:
            # 如果项可见且可选择，添加到匹配项列表
            if not item.isHidden() and item.flags() & Qt.ItemFlag.ItemIsSelectable:
                self.matched_items.append(item)
        
        # 递归处理子项
        for i in range(item.childCount()):
            self._collect_visible_items_recursive(item.child(i))
    
    def get_selected_node(self) -> Optional[TreeNode]:
        """获取当前选中的节点"""
        return self.current_selected_node
    
    def _find_item_by_path(self, path: str) -> Optional[QTreeWidgetItem]:
        """根据路径查找树项"""
        def find_item_recursive(item: QTreeWidgetItem, target_path: str) -> Optional[QTreeWidgetItem]:
            if item.data(0, Qt.ItemDataRole.UserRole) == target_path:
                return item
            
            for i in range(item.childCount()):
                found = find_item_recursive(item.child(i), target_path)
                if found:
                    return found
            
            return None
        
        # 搜索顶层项
        for i in range(self.topLevelItemCount()):
            item = self.topLevelItem(i)
            found = find_item_recursive(item, path)
            if found:
                return found
        
        return None
    
    def _on_item_clicked(self, item: QTreeWidgetItem, column: int):
        """处理项点击"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and self.controller:
            self.controller.select_node(path)
            self.current_selected_path = path
            
            # 发送信号
            node = item.data(0, Qt.ItemDataRole.UserRole + 1)
            if node:
                self.current_selected_node = node
                self.node_selected.emit(node)
    
    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        """处理项双击"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and self.controller:
            node = self.controller.tree_model.get_node(path)
            if node and node.is_file:
                # 打开文件
                self._open_file(path)
            elif node and node.is_dir:
                # 切换展开状态
                item.setExpanded(not item.isExpanded())
            
            # 发送信号
            if node:
                self.current_selected_node = node
                self.node_double_clicked.emit(node)
    
    def _on_item_expanded(self, item: QTreeWidgetItem):
        """处理项展开"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and self.controller:
            node = self.controller.tree_model.get_node(path)
            if node:
                node.is_expanded = True
                self.controller.tree_model.cache_manager.save_node(node)
                
                # 更新文本以反映展开状态
                icon = self.folder_open_icon
                item.setText(0, f"{icon} {node.name}" if icon else node.name)
            
            # 懒加载子项（如果尚未加载）
            if item.childCount() == 0:
                self.lazy_load_timer.start(100)  # 延迟100ms加载
    
    def _on_item_collapsed(self, item: QTreeWidgetItem):
        """处理项收起"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and self.controller:
            node = self.controller.tree_model.get_node(path)
            if node:
                node.is_expanded = False
                self.controller.tree_model.cache_manager.save_node(node)
                
                # 更新文本以反映收起状态
                icon = self.folder_icon
                item.setText(0, f"{icon} {node.name}" if icon else node.name)
    
    def _lazy_load_expanded(self):
        """懒加载展开的项"""
        for i in range(self.topLevelItemCount()):
            self._lazy_load_item(self.topLevelItem(i))
    
    def _lazy_load_item(self, item: QTreeWidgetItem):
        """懒加载单个项的子项"""
        if item.isExpanded() and item.childCount() == 0:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            if path and self.controller:
                self._load_children(path, item)
        
        # 递归处理子项
        for i in range(item.childCount()):
            self._lazy_load_item(item.child(i))
    
    def _show_context_menu(self, position: QPoint):
        """显示上下文菜单"""
        # 获取选中的项
        item = self.itemAt(position)
        if not item:
            return
        
        # 获取节点数据
        node = item.data(0, Qt.ItemDataRole.UserRole + 1)
        if not node:
            return
        
        # 创建菜单
        menu = QMenu(self)
        
        # 打开
        open_action = QAction("📂 打开", self)
        open_action.triggered.connect(lambda: self._open_node(node))
        menu.addAction(open_action)
        
        menu.addSeparator()
        
        # 新建
        new_menu = menu.addMenu("🆕 新建")
        
        new_file_action = QAction("📄 文件", self)
        new_file_action.setEnabled(node.is_dir and not node.is_locked)
        new_file_action.triggered.connect(lambda: self._create_new_file(node))
        new_menu.addAction(new_file_action)
        
        new_folder_action = QAction("📁 文件夹", self)
        new_folder_action.setEnabled(node.is_dir and not node.is_locked)
        new_folder_action.triggered.connect(lambda: self._create_new_folder(node))
        new_menu.addAction(new_folder_action)
        
        menu.addSeparator()
        
        # 重命名
        rename_action = QAction("✏️ 重命名", self)
        rename_action.setEnabled(not node.is_locked)
        rename_action.triggered.connect(lambda: self._rename_node(node))
        menu.addAction(rename_action)
        
        # 锁定/解锁
        if node.is_locked:
            unlock_action = QAction("🔓 解锁", self)
            unlock_action.triggered.connect(lambda: self._unlock_node(node))
            menu.addAction(unlock_action)
        else:
            lock_action = QAction("🔒 锁定", self)
            lock_action.setEnabled(node.is_dir or node.is_file)
            lock_action.triggered.connect(lambda: self._lock_node(node))
            menu.addAction(lock_action)
        
        menu.addSeparator()
        
        # 复制
        copy_action = QAction("📋 复制", self)
        copy_action.setEnabled(not node.is_locked)
        copy_action.triggered.connect(lambda: self._copy_node(node))
        menu.addAction(copy_action)
        
        # 剪切
        cut_action = QAction("✂️ 剪切", self)
        cut_action.setEnabled(not node.is_locked)
        cut_action.triggered.connect(lambda: self._cut_node(node))
        menu.addAction(cut_action)
        
        # 粘贴
        can_paste = False
        if self.controller and hasattr(self.controller, 'clipboard_service'):
            can_paste = self.controller.clipboard_service.can_paste_to(node.path)
        
        paste_action = QAction("📥 粘贴", self)
        paste_action.setEnabled(can_paste)
        paste_action.triggered.connect(lambda: self._paste_to_node(node))
        menu.addAction(paste_action)
        
        menu.addSeparator()
        
        # 删除
        delete_action = QAction("🗑️ 删除", self)
        delete_action.setEnabled(not node.is_locked)
        delete_action.triggered.connect(lambda: self._delete_node(node))
        menu.addAction(delete_action)
        
        menu.addSeparator()
        
        # 展开全部
        expand_action = QAction("🔽 展开全部", self)
        expand_action.setEnabled(node.is_dir)
        expand_action.triggered.connect(lambda: self._expand_all(node))
        menu.addAction(expand_action)
        
        # 收起全部
        collapse_action = QAction("🔼 收起全部", self)
        collapse_action.setEnabled(node.is_dir)
        collapse_action.triggered.connect(lambda: self._collapse_all(node))
        menu.addAction(collapse_action)
        
        menu.addSeparator()
        
        # 刷新
        refresh_action = QAction("🔄 刷新", self)
        refresh_action.triggered.connect(lambda: self._refresh_node(node))
        menu.addAction(refresh_action)
        
        # 属性
        properties_action = QAction("ℹ️ 属性", self)
        properties_action.triggered.connect(lambda: self._show_properties(node))
        menu.addAction(properties_action)
        
        # 显示菜单
        menu.exec(self.mapToGlobal(position))
    
    def _open_node(self, node: TreeNode):
        """打开节点"""
        if node.is_file:
            self._open_file(node.path)
        elif node.is_dir:
            self._open_folder(node.path)
    
    def _open_file(self, path: str):
        """打开文件"""
        try:
            import platform
            import subprocess
            
            system = platform.system()
            
            if system == "Windows":
                os.startfile(path)
            elif system == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
                
        except Exception as e:
            self._show_error_message(f"打开文件失败: {str(e)}")
    
    def _open_folder(self, path: str):
        """打开文件夹"""
        try:
            import platform
            import subprocess
            
            system = platform.system()
            
            if system == "Windows":
                os.startfile(path)
            elif system == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
                
        except Exception as e:
            self._show_error_message(f"打开文件夹失败: {str(e)}")
    
    def _create_new_file(self, parent_node: TreeNode):
        """创建新文件"""
        if not self.controller or not parent_node.is_dir or parent_node.is_locked:
            return
        
        dialog = NewFileDialog(self)
        if dialog.exec():
            name, extension = dialog.get_result()
            if name and extension:
                self.controller.create_file(parent_node.path, name, extension)
    
    def _create_new_folder(self, parent_node: TreeNode):
        """创建新文件夹"""
        if not self.controller or not parent_node.is_dir or parent_node.is_locked:
            return
        
        name, ok = QInputDialog.getText(
            self, "新建文件夹", "输入文件夹名:", text="新建文件夹"
        )
        
        if ok and name:
            self.controller.create_folder(parent_node.path, name)
    
    def _lock_node(self, node: TreeNode):
        """锁定节点"""
        if self.controller:
            self.controller.lock_node(node.path)
    
    def _unlock_node(self, node: TreeNode):
        """解锁节点"""
        if self.controller:
            self.controller.unlock_node(node.path)
    
    def _rename_node(self, node: TreeNode):
        """重命名节点"""
        if not self.controller or node.is_locked:
            return
        
        new_name, ok = QInputDialog.getText(
            self, "重命名", "输入新名称:", text=node.name
        )
        
        if ok and new_name and new_name != node.name:
            self.controller.rename_node(node.path, new_name)
    
    def _copy_node(self, node: TreeNode):
        """复制节点"""
        if self.controller:
            self.controller.set_clipboard_copy(node.path)
    
    def _on_clipboard_state_changed(self, operation: str, path: str):
        """剪贴板状态变化时更新UI"""
        print(f"视图收到剪贴板状态变化: {operation} - {path}")  # 调试用
        
        # 更新视图显示
        self.viewport().update()
    
    def navigate_to_previous_match(self):
        """导航到上一个匹配项"""
        if not self.matched_items:
            return
            
        # 更新当前索引
        self.current_match_index = (self.current_match_index - 1) % len(self.matched_items)
        
        # 聚焦到该项
        item = self.matched_items[self.current_match_index]
        self.setCurrentItem(item)
        self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
        
        # 更新匹配信息
        self.match_info_updated.emit(self.current_match_index + 1, len(self.matched_items))
        
    def navigate_to_next_match(self):
        """导航到下一个匹配项"""
        if not self.matched_items:
            return
            
        # 更新当前索引
        self.current_match_index = (self.current_match_index + 1) % len(self.matched_items)
        
        # 聚焦到该项
        item = self.matched_items[self.current_match_index]
        self.setCurrentItem(item)
        self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
        
        # 更新匹配信息
        self.match_info_updated.emit(self.current_match_index + 1, len(self.matched_items))
    
    def _cut_node(self, node: TreeNode):
        """剪切节点"""
        if self.controller:
            self.controller.set_clipboard_cut(node.path)
    
    def _paste_to_node(self, target_node: TreeNode):
        """粘贴到节点"""
        if self.controller and target_node.is_dir and not target_node.is_locked:
            self.controller.paste_from_clipboard(target_node.path)
    
    def _delete_node(self, node: TreeNode):
        """删除节点"""
        if not self.controller or node.is_locked:
            return
        
        # 确认对话框
        dialog = ConfirmationDialog(
            self,
            "确认删除",
            f"确定要删除 '{node.name}' 吗？\n此操作将把文件移动到回收站。",
            show_permanent_delete=True
        )
        
        result = dialog.exec()
        if result == QMessageBox.StandardButton.Yes:
            # 移动到回收站
            self.controller.delete_node(node.path, to_trash=True)
        elif result == QMessageBox.StandardButton.No:
            # 永久删除
            self.controller.delete_node(node.path, to_trash=False)
    
    def _expand_all(self, node: TreeNode):
        """展开全部"""
        if not node.is_dir:
            return
        
        item = self._find_item_by_path(node.path)
        if item:
            self._expand_item_recursive(item, expand=True)
    
    def _collapse_all(self, node: TreeNode):
        """收起全部"""
        if not node.is_dir:
            return
        
        item = self._find_item_by_path(node.path)
        if item:
            self._expand_item_recursive(item, expand=False)
    
    def _expand_item_recursive(self, item: QTreeWidgetItem, expand: bool):
        """递归展开/收起项"""
        item.setExpanded(expand)
        
        # 更新当前项的图标
        node = item.data(0, Qt.ItemDataRole.UserRole + 1)
        if node and node.is_dir:
            icon = self.folder_open_icon if expand else self.folder_icon
            item.setText(0, f"{icon} {node.name}")
            # 更新节点状态
            if self.controller and self.controller.tree_model:
                node.is_expanded = expand
                self.controller.tree_model.cache_manager.save_node(node)
        
        # 加载子项（如果是展开操作且子项尚未加载）
        if expand and item.childCount() == 0:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            if path and self.controller:
                self._load_children(path, item)
                # 给一点时间加载子项
                QApplication.processEvents()
        
        # 递归处理子项
        for i in range(item.childCount()):
            child = item.child(i)
            # 如果是文件夹节点，则递归处理
            child_node = child.data(0, Qt.ItemDataRole.UserRole + 1)
            if child_node and child_node.is_dir:
                self._expand_item_recursive(child, expand)
    
    def _refresh_node(self, node: TreeNode):
        """刷新节点"""
        if self.controller:
            self.controller.refresh_node(node.path)
    
    def _show_properties(self, node: TreeNode):
        """显示属性"""
        if not self.controller:
            return
        
        properties = self.controller.get_node_properties(node.path)
        dialog = PropertiesDialog(self, node.name, properties)
        dialog.exec()
    
    def _on_scroll(self, value: int):
        """处理滚动事件（虚拟滚动）"""
        # 计算可见区域
        viewport = self.viewport()
        visible_height = viewport.height()
        
        start_y = value
        end_y = start_y + visible_height
        
        start_row = max(0, start_y // self.row_height - self.buffer_size)
        end_row = min(
            self.total_rows - 1,
            end_y // self.row_height + self.buffer_size
        )
        
        # 更新可见区域
        if (start_row, end_row) != self.visible_range:
            self.visible_range = (start_row, end_row)
            self._render_visible_rows()
    
    def _render_visible_rows(self):
        """渲染可见行"""
        # 简化实现：Qt的树控件已经处理了虚拟滚动
        # 这里可以添加自定义的优化逻辑
        pass
    
    def _on_loading_progress(self, current: int, total: int):
        """处理加载进度"""
        # 可以显示进度条或状态信息
        pass
    
    def _on_operation_started(self, operation: str):
        """处理操作开始"""
        # 可以显示加载提示
        pass
    
    def _on_operation_finished(self, operation: str, success: bool):
        """处理操作完成"""
        # 可以隐藏加载提示
        pass
    
    def _show_error_message(self, message: str):
        """显示错误消息"""
        QMessageBox.critical(self, "错误", message)
    
    def navigate_to_previous_match(self):
        """导航到上一个匹配项"""
        if not self.matched_items:
            return
            
        # 更新当前索引
        self.current_match_index = (self.current_match_index - 1) % len(self.matched_items)
        
        # 聚焦到该项
        item = self.matched_items[self.current_match_index]
        self.setCurrentItem(item)
        self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
        
        # 更新匹配信息
        self.match_info_updated.emit(self.current_match_index + 1, len(self.matched_items))
        
    def navigate_to_next_match(self):
        """导航到下一个匹配项"""
        if not self.matched_items:
            return
            
        # 更新当前索引
        self.current_match_index = (self.current_match_index + 1) % len(self.matched_items)
        
        # 聚焦到该项
        item = self.matched_items[self.current_match_index]
        self.setCurrentItem(item)
        self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
        
        # 更新匹配信息
        self.match_info_updated.emit(self.current_match_index + 1, len(self.matched_items))
    
    # 拖拽支持
    def startDrag(self, supportedActions):
        """重写startDrag方法以支持自定义拖拽行为"""
        # 获取当前选中的项目
        selected_items = self.selectedItems()
        if not selected_items:
            return
        
        # 获取节点数据（支持多选）
        source_items = []
        source_paths = []
        source_nodes = []
        
        for item in selected_items:
            source_path = item.data(0, Qt.ItemDataRole.UserRole)
            source_node = item.data(0, Qt.ItemDataRole.UserRole + 1)
            
            if source_node and not source_node.is_locked:
                source_items.append(item)
                source_paths.append(source_path)
                source_nodes.append(source_node)
        
        if not source_nodes:
            return
        
        # 通知控制器开始拖拽
        if self.controller and source_paths:
            # 对于多选，我们只使用第一个节点作为代表进行拖拽
            self.controller.drag_drop_service.start_drag(source_paths[0])
        
        # 创建拖拽对象
        drag = QDrag(self)
        mime_data = QMimeData()
        
        # 设置MIME数据
        urls = [QUrl.fromLocalFile(path) for path in source_paths]
        mime_data.setUrls(urls)
        
        # 设置文本数据（用于内部拖拽）
        data = QByteArray()
        stream = QDataStream(data, QIODevice.OpenModeFlag.WriteOnly)
        # 对于多选，我们存储所有路径
        stream.writeInt32(len(source_paths))
        for path in source_paths:
            stream.writeQString(path)
        mime_data.setData("application/x-open-assistant-treeitem", data)
        
        drag.setMimeData(mime_data)
        
        # 设置拖拽图标
        # 根据按键状态设置不同的图标
        modifiers = QApplication.keyboardModifiers()
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            # Ctrl键按下，复制操作
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setPen(QPen(Qt.GlobalColor.blue, 2))
            painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "+")
            painter.end()
        elif modifiers & Qt.KeyboardModifier.ShiftModifier:
            # Shift键按下，移动操作
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setPen(QPen(Qt.GlobalColor.red, 2))
            painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "→")
            painter.end()
        else:
            # 默认图标（使用第一个选中项的图标）
            icon_str = self._get_icon_for_node(source_nodes[0])
            # 创建纯文本 pixmap
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setPen(QPen(Qt.GlobalColor.black))
            painter.setFont(QFont("Segoe UI Emoji", 16))
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, icon_str)
            painter.end()
        
        drag.setPixmap(pixmap)
        drag.setHotSpot(pixmap.rect().center())
        
        # 开始拖拽
        self.is_dragging = True
        # 根据按键状态设置默认操作
        default_actions = Qt.DropAction.CopyAction | Qt.DropAction.MoveAction
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            default_actions = Qt.DropAction.CopyAction
        elif modifiers & Qt.KeyboardModifier.ShiftModifier:
            default_actions = Qt.DropAction.MoveAction
            
        result = drag.exec(default_actions)
        self.is_dragging = False
        
        # 结束拖拽
        if self.controller:
            self.controller.drag_drop_service.end_drag(result != Qt.DropAction.IgnoreAction)
        
        # 恢复项颜色
        for item in source_items:
            node = item.data(0, Qt.ItemDataRole.UserRole + 1)
            if node and node.status == NodeStatus.CUT:
                # 如果剪切操作被取消，恢复颜色
                item.setForeground(0, QColor(0, 0, 0))
                if self.controller:
                    self.controller.tree_model.clipboard_node = None
                    self.controller.tree_model.clipboard_operation = None
    
    def mousePressEvent(self, event):
        """处理鼠标按下事件（开始拖拽）"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start_position = event.pos()
            self.drag_source_item = self.itemAt(event.pos())
        
        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        """处理鼠标移动事件（处理拖拽）"""
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        
        if not self.drag_source_item:
            return
        
        # 检查是否满足拖拽距离
        if (event.pos() - self.drag_start_position).manhattanLength() < QApplication.startDragDistance():
            return
        
        # 直接调用startDrag方法
        self.startDrag(Qt.DropAction.CopyAction | Qt.DropAction.MoveAction)
        
        # 清除拖拽源项引用
        self.drag_source_item = None

    def dragEnterEvent(self, event):
        """处理拖拽进入事件"""
        if event.mimeData().hasUrls() or event.mimeData().hasFormat("application/x-open-assistant-treeitem"):
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def dragMoveEvent(self, event):
        """处理拖拽移动事件"""
        # 检查是否可以放置
        item = self.itemAt(event.pos())
        
        if item:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            node = item.data(0, Qt.ItemDataRole.UserRole + 1) if item else None
            
            # 检查目标是否有效
            can_drop = False
            if node and node.is_dir and not node.is_locked:
                # 检查拖拽服务是否允许放置
                if self.controller and hasattr(self.controller, 'drag_drop_service'):
                    if self.controller.drag_drop_service.drag_source:
                        can_drop = self.controller.drag_drop_service.can_drop_on(path)
                    else:
                        # 对于外部拖拽，总是允许放置到文件夹
                        can_drop = True
                else:
                    can_drop = True
                    
            if can_drop:
                # 根据按键状态设置拖拽操作
                modifiers = QApplication.keyboardModifiers()
                if modifiers & Qt.KeyboardModifier.ControlModifier:
                    event.setDropAction(Qt.DropAction.CopyAction)
                elif modifiers & Qt.KeyboardModifier.ShiftModifier:
                    event.setDropAction(Qt.DropAction.MoveAction)
                else:
                    # 默认行为
                    event.setDropAction(Qt.DropAction.CopyAction)
                    
                event.accept()
                return
        
        event.ignore()

    def dropEvent(self, event):
        """处理放置事件"""
        item = self.itemAt(event.pos())
        if not item:
            event.ignore()
            return
        
        target_path = item.data(0, Qt.ItemDataRole.UserRole)
        target_node = item.data(0, Qt.ItemDataRole.UserRole + 1)
        
        if not target_node or not target_node.is_dir or target_node.is_locked:
            event.ignore()
            return
        
        # 检查MIME数据
        mime_data = event.mimeData()
        
        if mime_data.hasFormat("application/x-open-assistant-treeitem"):
            # 内部拖拽
            data = mime_data.data("application/x-open-assistant-treeitem")
            stream = QDataStream(data, QIODevice.OpenModeFlag.ReadOnly)
            # 读取路径数量
            path_count = stream.readInt32()
            source_paths = []
            for _ in range(path_count):
                source_path = stream.readQString()
                source_paths.append(source_path)
            
            # 对每个源路径执行操作
            modifiers = QApplication.keyboardModifiers()
            if modifiers & Qt.KeyboardModifier.ControlModifier:
                # Ctrl键按下，执行复制操作
                for source_path in source_paths:
                    if self.controller:
                        self.controller.tree_model.copy_node(source_path, target_path)
            elif modifiers & Qt.KeyboardModifier.ShiftModifier:
                # Shift键按下，执行剪切操作
                # 直接移动文件而不是复制后删除
                if source_paths and self.controller:
                    for source_path in source_paths:
                        self.controller.tree_model.move_node(source_path, target_path)
            else:
                # 显示复制/剪切选择对话框
                if source_paths:
                    # 修改这里，支持多文件操作
                    self._show_multi_copy_cut_dialog(source_paths, target_path, event)
                
        elif mime_data.hasUrls():
            # 外部拖拽（从文件管理器）
            urls = mime_data.urls()
            
            source_paths = []
            for url in urls:
                source_path = url.toLocalFile()
                if os.path.exists(source_path):
                    source_paths.append(source_path)
            
            # 使用拖拽服务处理外部拖拽
            if source_paths and self.controller:
                # 检查修饰键来决定是复制还是移动
                modifiers = QApplication.keyboardModifiers()
                is_move = modifiers & Qt.KeyboardModifier.ShiftModifier
                
                for source_path in source_paths:
                    self.controller.drag_drop_service.drop_external(source_path, target_path, copy=not is_move)
        
        event.acceptProposedAction()

    def _show_copy_cut_dialog(self, source_path: str, target_path: str, event):
        """显示复制/剪切选择对话框"""
        # 检查修饰键状态以确定默认操作
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            # Ctrl键按下，执行复制操作
            if self.controller:
                self.controller.tree_model.copy_node(source_path, target_path)
        elif modifiers & Qt.KeyboardModifier.ShiftModifier:
            # Shift键按下，执行剪切操作
            if self.controller:
                self.controller.tree_model.move_node(source_path, target_path)
        else:
            # 创建对话框
            dialog = QMessageBox(self)
            dialog.setWindowTitle("操作选择")
            dialog.setText("请选择操作类型：")
            dialog.setIcon(QMessageBox.Icon.Question)
            
            # 添加按钮
            copy_button = dialog.addButton("复制 (Ctrl+C)", QMessageBox.ButtonRole.YesRole)
            cut_button = dialog.addButton("剪切 (Ctrl+X)", QMessageBox.ButtonRole.NoRole)
            cancel_button = dialog.addButton("取消", QMessageBox.ButtonRole.RejectRole)
            
            # 设置默认按钮
            dialog.setDefaultButton(copy_button)
            
            # 显示对话框
            result = dialog.exec()
            
            # 处理用户选择
            if dialog.clickedButton() == copy_button:
                # 复制操作
                if self.controller:
                    self.controller.tree_model.copy_node(source_path, target_path)
            elif dialog.clickedButton() == cut_button:
                # 剪切操作
                if self.controller:
                    self.controller.tree_model.move_node(source_path, target_path)
            # 如果点击取消，则不执行任何操作

    def _show_multi_copy_cut_dialog(self, source_paths: list, target_path: str, event):
        """显示多文件复制/剪切选择对话框"""
        # 检查修饰键状态以确定默认操作
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            # Ctrl键按下，执行复制操作
            if self.controller:
                for source_path in source_paths:
                    self.controller.tree_model.copy_node(source_path, target_path)
        elif modifiers & Qt.KeyboardModifier.ShiftModifier:
            # Shift键按下，执行剪切操作
            if self.controller:
                # 对于多选拖拽剪切操作，我们使用move_node方法直接移动文件
                for source_path in source_paths:
                    self.controller.tree_model.move_node(source_path, target_path)
        else:
            # 创建对话框
            dialog = QMessageBox(self)
            dialog.setWindowTitle("操作选择")
            # 显示文件数量
            dialog.setText(f"您选择了 {len(source_paths)} 个项目，请选择操作类型：")
            dialog.setIcon(QMessageBox.Icon.Question)
            
            # 添加按钮
            copy_button = dialog.addButton("复制 (Ctrl+C)", QMessageBox.ButtonRole.YesRole)
            cut_button = dialog.addButton("剪切 (Ctrl+X)", QMessageBox.ButtonRole.NoRole)
            cancel_button = dialog.addButton("取消", QMessageBox.ButtonRole.RejectRole)
            
            # 设置默认按钮
            dialog.setDefaultButton(copy_button)
            
            # 显示对话框
            result = dialog.exec()
            
            # 处理用户选择
            if dialog.clickedButton() == copy_button:
                # 复制操作
                if self.controller:
                    for source_path in source_paths:
                        self.controller.tree_model.copy_node(source_path, target_path)
            elif dialog.clickedButton() == cut_button:
                # 剪切操作
                if self.controller:
                    # 对于多选拖拽，我们直接移动文件而不是复制后删除
                    for source_path in source_paths:
                        self.controller.tree_model.move_node(source_path, target_path)
            # 如果点击取消，则不执行任何操作

    def keyPressEvent(self, event):
        """处理按键事件"""
        # 检查是否选择了项目并且按下了特定键
        current_item = self.currentItem()
        if current_item and not self.is_dragging:
            # Ctrl+C 复制
            if event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_C:
                node = current_item.data(0, Qt.ItemDataRole.UserRole + 1)
                if node and self.controller:
                    self.controller.set_clipboard_copy(node.path)
                return
                
            # Ctrl+X 剪切
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_X:
                node = current_item.data(0, Qt.ItemDataRole.UserRole + 1)
                if node and self.controller:
                    self.controller.set_clipboard_cut(node.path)
                return
                
            # Ctrl+V 粘贴
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_V:
                node = current_item.data(0, Qt.ItemDataRole.UserRole + 1)
                if node and node.is_dir and self.controller:
                    self.controller.paste_from_clipboard(node.path)
                return
                
            # Delete 删除
            elif event.key() == Qt.Key.Key_Delete:
                node = current_item.data(0, Qt.ItemDataRole.UserRole + 1)
                if node and self.controller:
                    self._delete_node(node)
                return
                
        super().keyPressEvent(event)
