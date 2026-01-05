#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
拖拽服务
处理拖拽操作的业务逻辑
"""

import os
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.file_node import TreeNode
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models.tree_model import TreeModel

class DragDropService(QObject):
    """
    拖拽服务
    处理内部和外部拖拽操作
    """
    
    # 信号定义
    drag_started = Signal(TreeNode)          # 拖拽开始
    drag_ended = Signal(bool)               # 拖拽结束（是否成功）
    external_file_dropped = Signal(str, str)  # 外部文件拖入（源路径，目标路径）
    
    def __init__(self, tree_model):
        super().__init__()
        self.tree_model = tree_model        
        # 拖拽状态
        self.drag_source: Optional[TreeNode] = None
        self.drag_target: Optional[TreeNode] = None
        self.is_dragging = False
    
    def start_drag(self, source_path: str) -> bool:
        """开始拖拽"""
        source_node = self.tree_model.get_node(source_path)
        if not source_node or source_node.is_locked:
            return False
        
        self.drag_source = source_node
        self.is_dragging = True
        
        # 标记节点为剪切状态
        source_node.status = 'cut'
        self.tree_model.cache_manager.save_node(source_node)
        
        self.drag_started.emit(source_node)
        return True
    
    def end_drag(self, success: bool):
        """结束拖拽"""
        if self.drag_source:
            # 清除剪切状态
            self.drag_source.status = 'normal'
            self.tree_model.cache_manager.save_node(self.drag_source)
        
        self.drag_source = None
        self.drag_target = None
        self.is_dragging = False
        
        self.drag_ended.emit(success)
    
    def can_drop_on(self, target_path: str) -> bool:
        """检查是否可以放置到目标"""
        if not self.drag_source:
            return False
        
        target_node = self.tree_model.get_node(target_path)
        if not target_node or not target_node.is_dir:
            return False
        
        # 检查目标是否锁定
        if target_node.is_locked:
            return False
        
        # 检查循环引用（不能将父文件夹拖到子文件夹）
        if self._is_ancestor(self.drag_source.path, target_path):
            return False
        
        return True
    
    def _is_ancestor(self, ancestor_path: str, descendant_path: str) -> bool:
        """检查是否是祖先路径"""
        try:
            relative = os.path.relpath(descendant_path, ancestor_path)
            return not relative.startswith('..') and relative != '.'
        except ValueError:
            return False
    
    def drop_internal(self, target_path: str) -> bool:
        """处理内部拖拽放置"""
        if not self.drag_source or not self.can_drop_on(target_path):
            return False
        
        # 执行移动操作
        result = self.tree_model.move_node(self.drag_source.path, target_path)
        
        self.end_drag(result is not None)
        return result is not None
    
    def drop_external(self, source_path: str, target_path: str, copy: bool = True) -> bool:
        """处理外部拖拽放置"""
        if not os.path.exists(source_path):
            return False
        
        target_node = self.tree_model.get_node(target_path)
        if not target_node or not target_node.is_dir or target_node.is_locked:
            return False
        
        try:
            if copy:
                # 复制操作
                result = self.tree_model.copy_node(source_path, target_path)
            else:
                # 移动操作
                result = self.tree_model.move_node(source_path, target_path)
            
            if result:
                self.external_file_dropped.emit(source_path, target_path)
            
            return result is not None
            
        except Exception as e:
            print(f"外部拖拽失败: {e}")
            return False
    
    def get_drag_source_info(self) -> Optional[dict]:
        """获取拖拽源信息"""
        if not self.drag_source:
            return None
        
        return {
            'path': self.drag_source.path,
            'name': self.drag_source.name,
            'is_dir': self.drag_source.is_dir,
            'is_locked': self.drag_source.is_locked
        }