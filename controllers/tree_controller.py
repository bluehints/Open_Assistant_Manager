#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
树控制器
专门处理树形结构的操作和状态管理
"""

from typing import Optional, List, Dict, Any
from PySide6.QtCore import QObject, Signal

from models.tree_model import TreeModel
from models.file_node import TreeNode, NodeType, NodeStatus


class TreeController(QObject):
    """
    树控制器
    专门处理树形结构的操作，与主控制器解耦
    """
    
    # 信号定义
    node_selected = Signal(TreeNode)                # 节点选中
    node_expanded = Signal(TreeNode)                # 节点展开
    node_collapsed = Signal(TreeNode)              # 节点收起
    tree_structure_changed = Signal()              # 树结构变化
    selection_changed = Signal(list)               # 选中项变化（多选）
    
    def __init__(self, tree_model: TreeModel):
        super().__init__()
        self.tree_model = tree_model
        
        # 选择状态
        self.selected_nodes: List[TreeNode] = []
        self.current_node: Optional[TreeNode] = None
        
        # 展开状态追踪
        self.expanded_paths: List[str] = []
        
        # 拖拽状态
        self.drag_source_path: Optional[str] = None
        self.drag_target_path: Optional[str] = None
        
        # 设置模型信号连接
        self._setup_model_signals()
    
    def _setup_model_signals(self):
        """设置模型信号连接"""
        self.tree_model.node_added.connect(self._on_node_added)
        self.tree_model.node_updated.connect(self._on_node_updated)
        self.tree_model.node_removed.connect(self._on_node_removed)
        self.tree_model.node_moved.connect(self._on_node_moved)
    
    def select_node(self, path: str, multi_select: bool = False, toggle: bool = False) -> bool:
        """选中节点"""
        node = self.tree_model.get_node(path)
        if not node:
            return False
        
        if multi_select:
            # 多选模式
            if toggle:
                if node in self.selected_nodes:
                    self.selected_nodes.remove(node)
                else:
                    self.selected_nodes.append(node)
            else:
                if node not in self.selected_nodes:
                    self.selected_nodes.append(node)
        else:
            # 单选模式
            self.selected_nodes = [node]
        
        self.current_node = node
        
        # 发送信号
        self.node_selected.emit(node)
        self.selection_changed.emit(self.selected_nodes)
        
        return True
    
    def clear_selection(self):
        """清空选择"""
        self.selected_nodes = []
        self.current_node = None
        self.selection_changed.emit([])
    
    def expand_node(self, path: str, recursive: bool = False):
        """展开节点"""
        node = self.tree_model.get_node(path)
        if not node or not node.is_dir:
            return
        
        # 更新节点状态
        node.is_expanded = True
        self.tree_model.cache_manager.save_node(node)
        
        # 添加到展开路径列表
        if path not in self.expanded_paths:
            self.expanded_paths.append(path)
        
        # 递归展开
        if recursive:
            self._expand_children_recursive(path)
        
        # 发送信号
        self.node_expanded.emit(node)
    
    def collapse_node(self, path: str, recursive: bool = False):
        """收起节点"""
        node = self.tree_model.get_node(path)
        if not node or not node.is_dir:
            return
        
        # 更新节点状态
        node.is_expanded = False
        self.tree_model.cache_manager.save_node(node)
        
        # 从展开路径列表中移除
        if path in self.expanded_paths:
            self.expanded_paths.remove(path)
        
        # 递归收起
        if recursive:
            self._collapse_children_recursive(path)
        
        # 发送信号
        self.node_collapsed.emit(node)
    
    def expand_all(self, parent_path: str):
        """展开全部子节点"""
        self._expand_children_recursive(parent_path, include_self=False)
    
    def collapse_all(self, parent_path: str):
        """收起全部子节点"""
        self._collapse_children_recursive(parent_path, include_self=False)
    
    def _expand_children_recursive(self, parent_path: str, include_self: bool = True):
        """递归展开子节点"""
        if include_self:
            self.expand_node(parent_path)
        
        children = self.tree_model.get_children(parent_path)
        for child in children:
            if child.is_dir:
                self.expand_node(child.path)
                self._expand_children_recursive(child.path, include_self=False)
    
    def _collapse_children_recursive(self, parent_path: str, include_self: bool = True):
        """递归收起子节点"""
        children = self.tree_model.get_children(parent_path)
        for child in children:
            if child.is_dir:
                self._collapse_children_recursive(child.path, include_self=False)
        
        if include_self:
            self.collapse_node(parent_path)
    
    def toggle_expand(self, path: str):
        """切换节点展开状态"""
        node = self.tree_model.get_node(path)
        if not node or not node.is_dir:
            return
        
        if node.is_expanded:
            self.collapse_node(path)
        else:
            self.expand_node(path)
    
    def get_selected_paths(self) -> List[str]:
        """获取选中节点路径"""
        return [node.path for node in self.selected_nodes]
    
    def get_current_path(self) -> Optional[str]:
        """获取当前节点路径"""
        return self.current_node.path if self.current_node else None
    
    def get_expanded_paths(self) -> List[str]:
        """获取展开的路径列表"""
        return self.expanded_paths.copy()
    
    def save_expanded_state(self, path: str):
        """保存展开状态"""
        if path not in self.expanded_paths:
            self.expanded_paths.append(path)
    
    def restore_expanded_state(self):
        """恢复展开状态"""
        for path in self.expanded_paths:
            node = self.tree_model.get_node(path)
            if node and node.is_dir:
                node.is_expanded = True
                self.tree_model.cache_manager.save_node(node)
    
    def start_drag(self, source_path: str) -> bool:
        """开始拖拽"""
        source_node = self.tree_model.get_node(source_path)
        if not source_node or source_node.is_locked:
            return False
        
        self.drag_source_path = source_path
        return True
    
    def end_drag(self, target_path: Optional[str] = None, copy: bool = False) -> bool:
        """结束拖拽"""
        if not self.drag_source_path:
            return False
        
        success = False
        
        if target_path:
            # 执行移动或复制
            if copy:
                success = self.tree_model.copy_node(self.drag_source_path, target_path) is not None
            else:
                success = self.tree_model.move_node(self.drag_source_path, target_path) is not None
        
        # 重置拖拽状态
        self.drag_source_path = None
        self.drag_target_path = None
        
        return success
    
    def can_drop_on(self, target_path: str) -> bool:
        """检查是否可以放置到目标"""
        if not self.drag_source_path:
            return False
        
        source_node = self.tree_model.get_node(self.drag_source_path)
        target_node = self.tree_model.get_node(target_path)
        
        if not source_node or not target_node or not target_node.is_dir:
            return False
        
        # 检查目标是否锁定
        if target_node.is_locked:
            return False
        
        # 检查循环引用
        if self._is_ancestor(source_node.path, target_path):
            return False
        
        return True
    
    def _is_ancestor(self, ancestor_path: str, descendant_path: str) -> bool:
        """检查是否是祖先路径"""
        import os
        try:
            relative = os.path.relpath(descendant_path, ancestor_path)
            return not relative.startswith('..') and relative != '.'
        except ValueError:
            return False
    
    def get_node_display_info(self, path: str) -> Dict[str, Any]:
        """获取节点显示信息"""
        node = self.tree_model.get_node(path)
        if not node:
            return {}
        
        return {
            'name': node.name,
            'path': node.path,
            'is_dir': node.is_dir,
            'is_locked': node.is_locked,
            'is_expanded': node.is_expanded,
            'has_children': node.has_children,
            'child_count': node.child_count,
            'is_selected': node in self.selected_nodes,
            'is_current': node == self.current_node,
            'icon_type': self._get_icon_type(node),
            'display_color': self._get_display_color(node)
        }
    
    def _get_icon_type(self, node: TreeNode) -> str:
        """获取图标类型"""
        if node.is_locked:
            return 'locked'
        elif node.is_dir:
            return 'folder'
        else:
            return 'file'
    
    def _get_display_color(self, node: TreeNode) -> str:
        """获取显示颜色"""
        if node.status == NodeStatus.CUT:
            return '#FF0000'  # 红色
        elif node.is_locked:
            return '#808080'  # 灰色
        else:
            return '#000000'  # 黑色
    
    def refresh_selection(self):
        """刷新选择状态"""
        # 更新选中节点状态
        updated_selection = []
        for node in self.selected_nodes:
            updated_node = self.tree_model.get_node(node.path)
            if updated_node:
                updated_selection.append(updated_node)
        
        self.selected_nodes = updated_selection
        
        # 更新当前节点
        if self.current_node:
            self.current_node = self.tree_model.get_node(self.current_node.path)
        
        # 发送信号
        if self.selected_nodes:
            self.selection_changed.emit(self.selected_nodes)
    
    def _on_node_added(self, node: TreeNode):
        """处理节点添加"""
        # 如果添加的节点的父节点是展开的，自动展开
        parent_node = self.tree_model.get_node(node.parent_path)
        if parent_node and parent_node.is_expanded:
            # 这里可以触发UI更新
            pass
    
    def _on_node_updated(self, node: TreeNode):
        """处理节点更新"""
        # 更新选择状态中的节点
        for i, selected_node in enumerate(self.selected_nodes):
            if selected_node.path == node.path:
                self.selected_nodes[i] = node
                break
        
        # 更新当前节点
        if self.current_node and self.current_node.path == node.path:
            self.current_node = node
    
    def _on_node_removed(self, path: str):
        """处理节点移除"""
        # 从选中列表中移除
        self.selected_nodes = [n for n in self.selected_nodes if n.path != path]
        
        # 从展开列表中移除
        if path in self.expanded_paths:
            self.expanded_paths.remove(path)
        
        # 更新当前节点
        if self.current_node and self.current_node.path == path:
            self.current_node = None
        
        # 发送信号
        self.selection_changed.emit(self.selected_nodes)
    
    def _on_node_moved(self, old_path: str, new_path: str):
        """处理节点移动"""
        # 更新选中列表中的路径
        for node in self.selected_nodes:
            if node.path == old_path:
                node.path = new_path
                node.name = self.tree_model.get_node(new_path).name if self.tree_model.get_node(new_path) else node.name
        
        # 更新当前节点
        if self.current_node and self.current_node.path == old_path:
            self.current_node = self.tree_model.get_node(new_path)
        
        # 更新展开列表中的路径
        if old_path in self.expanded_paths:
            self.expanded_paths.remove(old_path)
            self.expanded_paths.append(new_path)