#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
剪贴板服务
管理复制、剪切、粘贴操作
"""

from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.file_node import TreeNode
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models.tree_model import TreeModel
class ClipboardService(QObject):
    """
    剪贴板服务
    管理文件/文件夹的复制、剪切、粘贴操作
    """
    
    # 信号定义
    clipboard_changed = Signal(str, str)  # 剪贴板变化（操作类型，节点路径）
    paste_completed = Signal(str, bool)   # 粘贴完成（目标路径，是否成功）
    
    def __init__(self, tree_model):
        super().__init__()
        self.tree_model = tree_model
        
        # 剪贴板状态
        self.clipboard_content: Optional[TreeNode] = None
        self.clipboard_operation: Optional[str] = None  # 'copy' 或 'cut'
        
        # 历史记录
        self.clipboard_history = []
        self.max_history_size = 10
    
    def copy(self, source_path: str) -> bool:
        """复制到剪贴板"""
        source_node = self.tree_model.get_node(source_path)
        if not source_node or source_node.is_locked:
            return False
        
        # 清除之前的剪切状态
        if self.clipboard_operation == 'cut' and self.clipboard_content:
            old_node = self.clipboard_content
            old_node.status = 'normal'
            self.tree_model.cache_manager.save_node(old_node)
        
        # 设置新的剪贴板内容
        self.clipboard_content = source_node
        self.clipboard_operation = 'copy'
        
        # 添加到历史记录
        self._add_to_history(source_node, 'copy')
        
        self.clipboard_changed.emit('copy', source_path)
        return True
    
    def cut(self, source_path: str) -> bool:
        """剪切到剪贴板"""
        source_node = self.tree_model.get_node(source_path)
        if not source_node or source_node.is_locked:
            return False
        
        # 清除之前的剪切状态
        if self.clipboard_operation == 'cut' and self.clipboard_content:
            old_node = self.clipboard_content
            old_node.status = 'normal'
            self.tree_model.cache_manager.save_node(old_node)
        
        # 设置新的剪贴板内容
        self.clipboard_content = source_node
        self.clipboard_operation = 'cut'
        
        # 标记为剪切状态
        source_node.status = 'cut'
        self.tree_model.cache_manager.save_node(source_node)
        
        # 添加到历史记录
        self._add_to_history(source_node, 'cut')
        
        self.clipboard_changed.emit('cut', source_path)
        return True
    
    def paste(self, target_path: str) -> bool:
        """从剪贴板粘贴"""
        if not self.clipboard_content or not self.clipboard_operation:
            return False
        
        target_node = self.tree_model.get_node(target_path)
        if not target_node or not target_node.is_dir or target_node.is_locked:
            return False
        
        try:
            if self.clipboard_operation == 'copy':
                # 复制操作
                result = self.tree_model.copy_node(
                    self.clipboard_content.path,
                    target_path
                )
            elif self.clipboard_operation == 'cut':
                # 剪切操作
                result = self.tree_model.move_node(
                    self.clipboard_content.path,
                    target_path
                )
                
                # 如果剪切成功，清空剪贴板
                if result:
                    self.clear()
            else:
                return False
            
            success = result is not None
            self.paste_completed.emit(target_path, success)
            
            return success
            
        except Exception as e:
            print(f"粘贴失败: {e}")
            self.paste_completed.emit(target_path, False)
            return False
    
    def can_paste_to(self, target_path: str) -> bool:
        """检查是否可以粘贴到目标"""
        if not self.clipboard_content or not self.clipboard_operation:
            return False
        
        target_node = self.tree_model.get_node(target_path)
        if not target_node or not target_node.is_dir:
            return False
        
        # 检查目标是否锁定
        if target_node.is_locked:
            return False
        
        # 对于剪切操作，检查源节点是否被锁定
        if self.clipboard_operation == 'cut' and self.clipboard_content.is_locked:
            return False
        
        # 检查循环引用（不能将父文件夹粘贴到子文件夹）
        if self._is_ancestor(self.clipboard_content.path, target_path):
            # 使用智能重命名，所以允许
            pass
        
        return True
    
    def _is_ancestor(self, ancestor_path: str, descendant_path: str) -> bool:
        """检查是否是祖先路径"""
        import os
        try:
            relative = os.path.relpath(descendant_path, ancestor_path)
            return not relative.startswith('..') and relative != '.'
        except ValueError:
            return False
    
    def clear(self):
        """清空剪贴板"""
        if self.clipboard_operation == 'cut' and self.clipboard_content:
            # 清除剪切状态
            self.clipboard_content.status = 'normal'
            self.tree_model.cache_manager.save_node(self.clipboard_content)
        
        self.clipboard_content = None
        self.clipboard_operation = None
        
        self.clipboard_changed.emit('clear', '')
    
    def get_clipboard_info(self) -> Optional[dict]:
        """获取剪贴板信息"""
        if not self.clipboard_content:
            return None
        
        return {
            'path': self.clipboard_content.path,
            'name': self.clipboard_content.name,
            'operation': self.clipboard_operation,
            'is_dir': self.clipboard_content.is_dir,
            'is_locked': self.clipboard_content.is_locked
        }
    
    def _add_to_history(self, node: TreeNode, operation: str):
        """添加到历史记录"""
        history_entry = {
            'path': node.path,
            'name': node.name,
            'operation': operation,
            'timestamp': self._get_timestamp()
        }
        
        self.clipboard_history.append(history_entry)
        
        # 保持历史记录大小
        if len(self.clipboard_history) > self.max_history_size:
            self.clipboard_history.pop(0)
    
    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")
    
    def get_history(self) -> list:
        """获取历史记录"""
        return self.clipboard_history.copy()