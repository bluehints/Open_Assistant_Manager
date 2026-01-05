#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主控制器
协调各个模块，处理业务逻辑
"""

import os
from typing import Optional, List

from PySide6.QtCore import QObject, Signal
from typing import Optional, List

from models.tree_model import TreeModel
from models.file_node import TreeNode
from services.drag_drop_service import DragDropService
from services.clipboard_service import ClipboardService
from services.search_service import SearchService


class MainController(QObject):
    """
    主控制器
    负责协调模型和视图，处理用户操作
    """
    
    # 信号定义
    tree_loaded = Signal(TreeNode)          # 树加载完成
    node_selected = Signal(TreeNode)        # 节点选中
    operation_started = Signal(str)         # 操作开始
    operation_finished = Signal(str, bool)  # 操作完成（操作名，是否成功）
    error_occurred = Signal(str)            # 错误发生
    clipboard_state_changed = Signal(str, str)  # 剪贴板状态变化(operation, path)
    
    def __init__(self, app_initializer=None):
        super().__init__()
        
        # 应用程序初始化器引用
        self.app_initializer = app_initializer
        
        # 配置管理器引用
        if app_initializer:
            self.config_manager = app_initializer.config_manager
        else:
            from models.config_manager import ConfigManager
            self.config_manager = ConfigManager()
        
        # 初始化模型
        self.tree_model = TreeModel()
        
        # 初始化服务
        self.drag_drop_service = DragDropService(self.tree_model)
        self.clipboard_service = ClipboardService(self.tree_model)
        self.search_service = SearchService()
        
        # 连接剪贴板服务信号
        self.clipboard_service.clipboard_changed.connect(self._on_clipboard_changed)
        self.clipboard_service.paste_completed.connect(self._on_paste_completed)
        
        # 当前选中的节点
        self.selected_node: Optional[TreeNode] = None
        
        # 设置模型信号连接
        self._setup_model_signals()
    
    def _setup_model_signals(self):
        """设置模型信号连接"""
        self.tree_model.loading_finished.connect(self._on_tree_loaded)
        self.tree_model.loading_failed.connect(self.error_occurred.emit)
    
    def set_root_path(self, path: str):
        """设置根路径"""
        try:
            if not os.path.isdir(path):
                self.error_occurred.emit(f"路径不是目录: {path}")
                return
            
            # 添加到最近项目
            self.config_manager.add_recent_project(path)
            
            self.operation_started.emit("加载项目")
            self.tree_model.set_root_path(path)
            
        except Exception as e:
            self.error_occurred.emit(f"设置根路径失败: {str(e)}")
    
    def _on_tree_loaded(self):
        """处理树加载完成"""
        if self.tree_model.root_node:
            self.tree_loaded.emit(self.tree_model.root_node)
            self.operation_finished.emit("加载项目", True)
    
    def get_root_node(self) -> Optional[TreeNode]:
        """获取根节点"""
        return self.tree_model.root_node
    
    def get_children(self, parent_path: str) -> List[TreeNode]:
        """获取子节点列表"""
        return self.tree_model.get_children(parent_path)
    
    def select_node(self, path: str):
        """选中节点"""
        node = self.tree_model.get_node(path)
        if node:
            self.selected_node = node
            self.node_selected.emit(node)
    
    def create_file(self, parent_path: str, name: str, extension: str) -> Optional[TreeNode]:
        """创建新文件"""
        try:
            self.operation_started.emit("创建文件")
            node = self.tree_model.create_file(parent_path, name, extension)
            
            if node:
                self.operation_finished.emit("创建文件", True)
            else:
                self.error_occurred.emit("创建文件失败")
            
            return node
            
        except Exception as e:
            self.error_occurred.emit(f"创建文件失败: {str(e)}")
            self.operation_finished.emit("创建文件", False)
            return None
    
    def create_folder(self, parent_path: str, name: str) -> Optional[TreeNode]:
        """创建新文件夹"""
        try:
            self.operation_started.emit("创建文件夹")
            node = self.tree_model.create_folder(parent_path, name)
            
            if node:
                self.operation_finished.emit("创建文件夹", True)
            else:
                self.error_occurred.emit("创建文件夹失败")
            
            return node
            
        except Exception as e:
            self.error_occurred.emit(f"创建文件夹失败: {str(e)}")
            self.operation_finished.emit("创建文件夹", False)
            return None
    
    def rename_node(self, path: str, new_name: str) -> Optional[TreeNode]:
        """重命名节点"""
        try:
            self.operation_started.emit("重命名")
            node = self.tree_model.rename_node(path, new_name)
            
            if node:
                self.operation_finished.emit("重命名", True)
            else:
                self.error_occurred.emit("重命名失败")
            
            return node
            
        except Exception as e:
            self.error_occurred.emit(f"重命名失败: {str(e)}")
            self.operation_finished.emit("重命名", False)
            return None
    
    def delete_node(self, path: str, to_trash: bool = True) -> bool:
        """删除节点"""
        try:
            operation_name = "删除到回收站" if to_trash else "永久删除"
            self.operation_started.emit(operation_name)
            
            success = self.tree_model.delete_node(path, to_trash)
            
            if success:
                self.operation_finished.emit(operation_name, True)
            else:
                self.error_occurred.emit("删除失败")
            
            return success
            
        except Exception as e:
            self.error_occurred.emit(f"删除失败: {str(e)}")
            self.operation_finished.emit("删除", False)
            return False
    
    def copy_node(self, source_path: str, dest_parent_path: str) -> Optional[TreeNode]:
        """复制节点 - 修改为使用clipboard_service"""
        try:
            self.operation_started.emit("复制")
            
            # 先复制到剪贴板，然后粘贴
            if self.clipboard_service.copy(source_path):
                success = self.clipboard_service.paste(dest_parent_path)
                
                if success:
                    self.operation_finished.emit("复制", True)
                    return self.tree_model.get_node(dest_parent_path)
                else:
                    self.error_occurred.emit("复制失败")
            else:
                self.error_occurred.emit("无法复制到剪贴板")
            
            self.operation_finished.emit("复制", False)
            return None
            
        except Exception as e:
            self.error_occurred.emit(f"复制失败: {str(e)}")
            self.operation_finished.emit("复制", False)
            return None
    
    def move_node(self, source_path: str, dest_parent_path: str) -> Optional[TreeNode]:
        """移动节点 - 修改为使用clipboard_service"""
        try:
            self.operation_started.emit("移动")
            
            # 先剪切到剪贴板，然后粘贴
            if self.clipboard_service.cut(source_path):
                success = self.clipboard_service.paste(dest_parent_path)
                
                if success:
                    self.operation_finished.emit("移动", True)
                    return self.tree_model.get_node(dest_parent_path)
                else:
                    # 如果粘贴失败，恢复剪切状态
                    self.clipboard_service.clear()
                    self.error_occurred.emit("移动失败")
            else:
                self.error_occurred.emit("无法剪切到剪贴板")
            
            self.operation_finished.emit("移动", False)
            return None
            
        except Exception as e:
            self.error_occurred.emit(f"移动失败: {str(e)}")
            self.operation_finished.emit("移动", False)
            return None
    
    def lock_node(self, path: str) -> bool:
        """锁定节点"""
        try:
            self.operation_started.emit("锁定")
            success = self.tree_model.lock_node(path)
            
            if success:
                self.operation_finished.emit("锁定", True)
            else:
                self.error_occurred.emit("锁定失败")
            
            return success
            
        except Exception as e:
            self.error_occurred.emit(f"锁定失败: {str(e)}")
            self.operation_finished.emit("锁定", False)
            return False
    
    def unlock_node(self, path: str) -> bool:
        """解锁节点"""
        try:
            self.operation_started.emit("解锁")
            success = self.tree_model.unlock_node(path)
            
            if success:
                self.operation_finished.emit("解锁", True)
            else:
                self.error_occurred.emit("解锁失败")
            
            return success
            
        except Exception as e:
            self.error_occurred.emit(f"解锁失败: {str(e)}")
            self.operation_finished.emit("解锁", False)
            return False
    
    def set_clipboard_copy(self, path: str):
        """设置剪贴板为复制模式"""
        # 使用clipboard_service
        success = self.clipboard_service.copy(path)
        if success:
            print(f"已复制: {path}")
    
    def set_clipboard_cut(self, path: str):
        """设置剪贴板为剪切模式"""
        # 使用clipboard_service
        success = self.clipboard_service.cut(path)
        if success:
            print(f"已剪切: {path}")
    
    def paste_from_clipboard(self, dest_parent_path: str) -> Optional[TreeNode]:
        """从剪贴板粘贴"""
        try:
            operation = self.clipboard_service.clipboard_operation
            operation_name = "复制" if operation == 'copy' else "剪切" if operation == 'cut' else "粘贴"
            
            self.operation_started.emit(f"{operation_name}粘贴")
            
            # 使用clipboard_service的paste方法
            success = self.clipboard_service.paste(dest_parent_path)
            
            if success:
                self.operation_finished.emit(f"{operation_name}粘贴", True)
                
                # 获取粘贴后的节点
                return self.tree_model.get_node(dest_parent_path)
            else:
                self.error_occurred.emit("粘贴失败")
                return None
                
        except Exception as e:
            self.error_occurred.emit(f"粘贴失败: {str(e)}")
            self.operation_finished.emit("粘贴", False)
            return None
    
    def clear_clipboard(self):
        """清空剪贴板"""
        self.clipboard_service.clear()
    
    def _on_clipboard_changed(self, operation: str, path: str):
        """剪贴板变化时更新UI"""
        print(f"剪贴板状态变化: {operation} - {path}")  # 调试用
        # 转发信号给视图
        self.clipboard_state_changed.emit(operation, path)
        
        # 同时更新tree_model中的状态以保持兼容
        if operation == 'clear':
            self.tree_model.clipboard_node = None
            self.tree_model.clipboard_operation = None
        else:
            node = self.tree_model.get_node(path)
            if node:
                self.tree_model.clipboard_node = node
                self.tree_model.clipboard_operation = operation
    
    def _on_paste_completed(self, target_path: str, success: bool):
        """粘贴完成处理"""
        if success:
            self.operation_finished.emit("粘贴", True)
        else:
            self.error_occurred.emit("粘贴失败")
    
    # 可选：添加获取剪贴板信息的方法
    def get_clipboard_info(self):
        """获取剪贴板信息"""
        return self.clipboard_service.get_clipboard_info()
    
    def refresh_node(self, path: str):
        """刷新节点"""
        try:
            self.operation_started.emit("刷新")
            self.tree_model.refresh_node(path)
            self.operation_finished.emit("刷新", True)
            
        except Exception as e:
            self.error_occurred.emit(f"刷新失败: {str(e)}")
            self.operation_finished.emit("刷新", False)
    
    def get_node_properties(self, path: str) -> dict:
        """获取节点属性"""
        node = self.tree_model.get_node(path)
        if not node:
            return {}
        
        # 转换为属性字典
        properties = self.tree_model.get_node_properties(path)
        
        return properties
    
    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        # Moved to tree_model
        return self.tree_model._format_size(size)
    
    def _format_time(self, timestamp: float) -> str:
        """格式化时间戳"""
        # Moved to tree_model
        return self.tree_model._format_time(timestamp)
    
    def can_paste(self, target_path: str) -> bool:
        """检查是否可以粘贴到目标路径"""
        # Moved to tree_model
        return self.tree_model.can_paste(target_path)
    
    def get_cache_stats(self) -> dict:
        """获取缓存统计信息"""
        return self.tree_model.cache_manager.get_stats()
    
    def search_nodes(self, search_term: str, use_regex: bool = False):
        """搜索节点"""
        if self.tree_model.root_node:
            if search_term:
                # 使用搜索服务过滤节点
                result = self.search_service.filter_tree(self.tree_model, self.tree_model.root_node, search_term, use_regex)
                # 通知视图更新
                self.tree_model.filter_nodes(result)
            else:
                # 重置搜索
                self.reset_search()
    
    def reset_search(self):
        """重置搜索"""
        if self.tree_model.root_node:
            # 显示所有节点
            self.tree_model.reset_filter()