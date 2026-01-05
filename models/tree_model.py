#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
树数据模型
实现三级缓存和节点管理
"""

import os
import json
import pickle
import threading
import stat  # 添加这行导入
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict, deque
from datetime import datetime, timedelta

from PySide6.QtCore import QObject, Signal, QTimer

from models.file_node import TreeNode, NodeType, NodeStatus
from models.cache_manager import CacheManager
from services.async_loader import AsyncTreeLoader


class TreeModel(QObject):
    """
    树数据模型
    管理所有节点数据，实现三级缓存
    """
    
    # 信号定义
    nodes_loaded = Signal(list)          # 节点加载完成
    node_updated = Signal(TreeNode)      # 节点更新
    node_added = Signal(TreeNode)        # 节点添加
    node_removed = Signal(str)          # 节点移除
    node_moved = Signal(str, str)       # 节点移动（原路径，新路径）
    loading_progress = Signal(int, int)  # 加载进度（当前，总数）
    loading_finished = Signal()          # 加载完成
    loading_failed = Signal(str)         # 加载失败
    filter_changed = Signal(bool)        # 过滤状态变化（是否过滤）
    
    def __init__(self):
        super().__init__()
        self.root_path = ""
        self.root_node = None
        
        # 节点索引
        self.path_to_node: Dict[str, TreeNode] = {}
        self.parent_to_children: Dict[str, List[str]] = defaultdict(list)
        
        # 缓存管理器
        self.cache_manager = CacheManager()
        
        # 异步加载器
        self.async_loader = AsyncTreeLoader()
        self._setup_async_loader_signals()
        
        # 加载状态
        self.is_loading = False
        self.load_queue = deque()
        
        # 剪贴板状态（现在由ClipboardService管理）
        # self.clipboard_node: Optional[TreeNode] = None
        # self.clipboard_operation: Optional[str] = None  # 'copy' or 'cut'
        self._clipboard_node = None
        self._clipboard_operation = None
        
        # 锁定节点集合
        self.locked_nodes: Set[str] = set()
        
        # 搜索过滤相关
        self.filtered_nodes: Set[str] = set()
        self.hidden_nodes: Set[str] = set()
        self.is_filtered = False
        
        # 定时清理缓存
        self.cleanup_timer = QTimer()
        self.cleanup_timer.timeout.connect(self.cleanup_cache)
        self.cleanup_timer.start(300000)  # 每5分钟清理一次
    
    def _setup_async_loader_signals(self):
        """设置异步加载器信号连接"""
        self.async_loader.batch_ready.connect(self._on_batch_ready)
        self.async_loader.progress_changed.connect(self._on_progress_changed)
        self.async_loader.loading_finished.connect(self._on_loading_finished)
        self.async_loader.loading_failed.connect(self._on_loading_failed)
    
    def set_root_path(self, path: str):
        """设置根路径并开始加载"""
        if not os.path.isdir(path):
            raise ValueError(f"路径不存在或不是目录: {path}")
        
        self.root_path = path
        self.path_to_node.clear()
        self.parent_to_children.clear()
        self.locked_nodes.clear()
        
        # 创建根节点
        self.root_node = TreeNode(
            path=path,
            name=os.path.basename(path) or path,
            node_type=NodeType.FOLDER,
            parent_path="",
            depth=0,
            has_children=True
        )
        self.root_node.update_from_file_system()
        
        self.path_to_node[path] = self.root_node
        self.parent_to_children[""] = [path]
        
        # 开始异步加载
        self.start_loading()
    
    def start_loading(self):
        """开始加载树结构"""
        if self.is_loading:
            return
        
        self.is_loading = True
        self.async_loader.start_loading(self.root_path)
    
    def _on_batch_ready(self, nodes_batch: List[TreeNode]):
        """处理一批加载的节点"""
        new_nodes = []
        
        for node in nodes_batch:
            # 添加到内存
            self.path_to_node[node.path] = node
            
            # 更新父子关系
            if node.parent_path in self.parent_to_children:
                if node.path not in self.parent_to_children[node.parent_path]:
                    self.parent_to_children[node.parent_path].append(node.path)
            else:
                self.parent_to_children[node.parent_path] = [node.path]
            
            # 更新父节点的has_children属性
            if node.parent_path in self.path_to_node:
                parent_node = self.path_to_node[node.parent_path]
                if not parent_node.has_children:
                    parent_node.has_children = True
                    self.node_updated.emit(parent_node)
            
            new_nodes.append(node)
        
        # 保存到磁盘缓存
        self.cache_manager.save_batch(new_nodes)
        
        # 通知UI更新
        self.nodes_loaded.emit(new_nodes)
    
    def _on_progress_changed(self, current: int, total: int):
        """处理加载进度更新"""
        self.loading_progress.emit(current, total)
    
    def _on_loading_finished(self):
        """处理加载完成"""
        self.is_loading = False
        self.loading_finished.emit()
        
        # 保存根节点到缓存
        if self.root_node:
            self.cache_manager.save_node(self.root_node)
    
    def _on_loading_failed(self, error_msg: str):
        """处理加载失败"""
        self.is_loading = False
        self.loading_failed.emit(error_msg)
    
    def get_node(self, path: str) -> Optional[TreeNode]:
        """获取节点（使用三级缓存）"""
        # 1. 从内存获取
        if path in self.path_to_node:
            return self.path_to_node[path]
        
        # 2. 从磁盘缓存获取
        node = self.cache_manager.get_node(path)
        if node:
            # 添加到内存缓存
            self.path_to_node[path] = node
            
            # 重建父子关系
            if node.parent_path and node.parent_path not in self.parent_to_children:
                self.parent_to_children[node.parent_path] = []
            
            if node.path not in self.parent_to_children.get(node.parent_path, []):
                self.parent_to_children[node.parent_path].append(node.path)
            
            return node
        
        # 3. 懒加载（按需从文件系统加载）
        if os.path.exists(path):
            node = self._load_single_node(path)
            if node:
                self.path_to_node[path] = node
                
                # 更新父子关系
                if node.parent_path not in self.parent_to_children:
                    self.parent_to_children[node.parent_path] = []
                
                if node.path not in self.parent_to_children[node.parent_path]:
                    self.parent_to_children[node.parent_path].append(node.path)
                
                # 保存到缓存
                self.cache_manager.save_node(node)
                
                return node
        
        return None
    
    def get_node_properties(self, path: str) -> dict:
        """获取节点属性"""
        node = self.get_node(path)
        if not node:
            return {}
        
        # 转换为属性字典
        properties = {
            'name': node.name,
            'path': node.path,
            'type': '文件夹' if node.is_dir else '文件',
            'size': self._format_size(node.size),
            'created': self._format_time(node.created_time),
            'modified': self._format_time(node.modified_time),
            'readonly': '是' if node.is_readonly else '否',
            'locked': '是' if node.is_locked else '否',
            'children': str(node.child_count) if node.is_dir else 'N/A',
            'depth': str(node.depth),
            'extension': node.extension if node.extension else 'N/A'
        }
        
        return properties
    
    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"
    
    def _format_time(self, timestamp: float) -> str:
        """格式化时间戳"""
        from datetime import datetime
        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    
    @property
    def clipboard_node(self):
        """获取剪贴板节点（只读）"""
        return self._clipboard_node
    
    @clipboard_node.setter
    def clipboard_node(self, value):
        """设置剪贴板节点"""
        self._clipboard_node = value
    
    @property
    def clipboard_operation(self):
        """获取剪贴板操作（只读）"""
        return self._clipboard_operation
    
    @clipboard_operation.setter
    def clipboard_operation(self, value):
        """设置剪贴板操作"""
        self._clipboard_operation = value
    
    def can_paste(self, target_path: str) -> bool:
        """检查是否可以粘贴到目标路径"""
        if not self._clipboard_node or not self._clipboard_operation:
            return False
        
        # 检查目标是否是文件夹
        target_node = self.get_node(target_path)
        if not target_node or not target_node.is_dir:
            return False
        
        # 检查目标是否锁定
        if target_node.is_locked:
            return False
        
        # 对于剪切操作，检查源节点是否被锁定
        if self._clipboard_operation == 'cut':
            if self._clipboard_node.is_locked:
                return False
        
        return True
    
    def _load_single_node(self, path: str) -> Optional[TreeNode]:
        """加载单个节点"""
        try:
            if not os.path.exists(path):
                return None
            
            # 确定节点类型
            is_dir = os.path.isdir(path)
            
            if is_dir:
                # 检查是否锁定
                is_locked = not os.access(path, os.W_OK)
                node_type = NodeType.LOCKED_FOLDER if is_locked else NodeType.FOLDER
            else:
                is_locked = not os.access(path, os.W_OK)
                node_type = NodeType.LOCKED_FILE if is_locked else NodeType.FILE
            
            # 创建节点
            node = TreeNode(
                path=path,
                name=os.path.basename(path),
                node_type=node_type,
                parent_path=os.path.dirname(path),
                extension=os.path.splitext(path)[1].lower() if not is_dir else ""
            )
            
            # 更新文件属性
            node.update_from_file_system()
            
            return node
            
        except (OSError, PermissionError) as e:
            print(f"加载节点失败 {path}: {e}")
            return None
    
    def get_children(self, parent_path: str) -> List[TreeNode]:
        """获取子节点列表"""
        children_paths = self.parent_to_children.get(parent_path, [])
        children = []
        
        for child_path in children_paths:
            node = self.get_node(child_path)
            if node:
                children.append(node)
        
        # 按名称排序
        children.sort(key=lambda x: (not x.is_dir, x.name.lower()))
        return children
    
    def create_file(self, parent_path: str, name: str, extension: str) -> Optional[TreeNode]:
        """创建新文件"""
        try:
            # 检查父路径是否存在
            parent_node = self.get_node(parent_path)
            if not parent_node or not parent_node.is_dir:
                return None
            
            # 检查是否锁定
            if parent_node.is_locked:
                return None
            
            # 构建完整路径
            full_path = os.path.join(parent_path, f"{name}{extension}")
            
            # 检查文件是否已存在
            if os.path.exists(full_path):
                return None
            
            # 创建文件
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write('')  # 创建空文件
            
            # 创建节点
            node = TreeNode(
                path=full_path,
                name=f"{name}{extension}",
                node_type=NodeType.FILE,
                parent_path=parent_path,
                extension=extension,
                depth=parent_node.depth + 1
            )
            node.update_from_file_system()
            
            # 添加到模型
            self.path_to_node[full_path] = node
            self.parent_to_children[parent_path].append(full_path)
            
            # 更新父节点
            if not parent_node.has_children:
                parent_node.has_children = True
                self.node_updated.emit(parent_node)
            
            # 保存到缓存
            self.cache_manager.save_node(node)
            
            # 通知UI
            self.node_added.emit(node)
            
            return node
            
        except (OSError, IOError) as e:
            print(f"创建文件失败: {e}")
            return None
    
    def create_folder(self, parent_path: str, name: str) -> Optional[TreeNode]:
        """创建新文件夹"""
        try:
            # 检查父路径是否存在
            parent_node = self.get_node(parent_path)
            if not parent_node or not parent_node.is_dir:
                return None
            
            # 检查是否锁定
            if parent_node.is_locked:
                return None
            
            # 构建完整路径
            full_path = os.path.join(parent_path, name)
            
            # 检查文件夹是否已存在
            if os.path.exists(full_path):
                return None
            
            # 创建文件夹
            os.makedirs(full_path, exist_ok=True)
            
            # 创建节点
            node = TreeNode(
                path=full_path,
                name=name,
                node_type=NodeType.FOLDER,
                parent_path=parent_path,
                depth=parent_node.depth + 1
            )
            node.update_from_file_system()
            
            # 添加到模型
            self.path_to_node[full_path] = node
            self.parent_to_children[parent_path].append(full_path)
            
            # 更新父节点
            if not parent_node.has_children:
                parent_node.has_children = True
                self.node_updated.emit(parent_node)
            
            # 保存到缓存
            self.cache_manager.save_node(node)
            
            # 通知UI
            self.node_added.emit(node)
            
            return node
            
        except (OSError, IOError) as e:
            print(f"创建文件夹失败: {e}")
            return None
    
    def rename_node(self, old_path: str, new_name: str) -> Optional[TreeNode]:
        """重命名节点"""
        try:
            # 获取节点
            node = self.get_node(old_path)
            if not node:
                return None
            
            # 检查是否锁定
            if node.is_locked:
                return None
            
            # 构建新路径
            parent_dir = os.path.dirname(old_path)
            new_path = os.path.join(parent_dir, new_name)
            
            # 检查新路径是否已存在
            if os.path.exists(new_path):
                return None
            
            # 重命名文件/文件夹
            os.rename(old_path, new_path)
            
            # 更新节点路径
            old_node_path = node.path
            node.path = new_path
            node.name = new_name
            node.update_from_file_system()
            
            # 更新索引
            self.path_to_node.pop(old_node_path, None)
            self.path_to_node[new_path] = node
            
            # 更新父子关系
            if node.parent_path in self.parent_to_children:
                children = self.parent_to_children[node.parent_path]
                if old_node_path in children:
                    children.remove(old_node_path)
                    children.append(new_path)
            
            # 如果是文件夹，需要更新子节点的路径
            if node.is_dir:
                self._update_children_paths(old_node_path, new_path)
            
            # 保存到缓存
            self.cache_manager.save_node(node)
            self.cache_manager.invalidate(old_node_path)
            
            # 通知UI
            self.node_moved.emit(old_node_path, new_path)
            
            return node
            
        except (OSError, IOError) as e:
            print(f"重命名失败: {e}")
            return None
    
    def _update_children_paths(self, old_parent_path: str, new_parent_path: str):
        """更新子节点路径（递归）"""
        children_paths = self.parent_to_children.get(old_parent_path, [])
        
        for child_path in children_paths[:]:  # 使用副本遍历
            child_node = self.get_node(child_path)
            if not child_node:
                continue
            
            # 计算新路径
            relative_path = os.path.relpath(child_path, old_parent_path)
            new_child_path = os.path.join(new_parent_path, relative_path)
            
            # 更新节点
            child_node.path = new_child_path
            child_node.parent_path = new_parent_path
            
            # 更新索引
            self.path_to_node.pop(child_path, None)
            self.path_to_node[new_child_path] = child_node
            
            # 更新父子关系
            self.parent_to_children[old_parent_path].remove(child_path)
            if new_parent_path not in self.parent_to_children:
                self.parent_to_children[new_parent_path] = []
            self.parent_to_children[new_parent_path].append(new_child_path)
            
            # 递归处理子节点
            if child_node.is_dir:
                self._update_children_paths(child_path, new_child_path)
            
            # 保存到缓存
            self.cache_manager.save_node(child_node)
            self.cache_manager.invalidate(child_path)
    
    def delete_node(self, path: str, to_trash: bool = True) -> bool:
        """删除节点"""
        try:
            # 获取节点
            node = self.get_node(path)
            if not node:
                return False
            
            # 检查是否锁定
            if node.is_locked:
                return False
            
            # 检查父路径
            parent_node = self.get_node(node.parent_path)
            if not parent_node:
                return False
            
            # 删除文件/文件夹
            if to_trash:
                # 移到回收站（平台相关）
                self._move_to_trash(path)
            else:
                # 永久删除
                if node.is_dir:
                    import shutil
                    shutil.rmtree(path)
                else:
                    os.remove(path)
            
            # 从模型中移除
            self.path_to_node.pop(path, None)
            
            # 从父子关系中移除
            if node.parent_path in self.parent_to_children:
                children = self.parent_to_children[node.parent_path]
                if path in children:
                    children.remove(path)
            
            # 如果是文件夹，递归移除子节点
            if node.is_dir:
                self._remove_children_recursive(path)
            
            # 更新父节点
            if parent_node.has_children and not self.parent_to_children.get(node.parent_path):
                parent_node.has_children = False
                self.node_updated.emit(parent_node)
            
            # 从缓存中移除
            self.cache_manager.invalidate(path)
            
            # 通知UI
            self.node_removed.emit(path)
            
            return True
            
        except (OSError, IOError, shutil.Error) as e:
            print(f"删除失败: {e}")
            return False
    
    def _remove_children_recursive(self, parent_path: str):
        """递归移除子节点"""
        children_paths = self.parent_to_children.get(parent_path, [])
        
        for child_path in children_paths:
            # 从缓存中移除
            self.cache_manager.invalidate(child_path)
            
            # 如果是文件夹，递归处理
            child_node = self.get_node(child_path)
            if child_node and child_node.is_dir:
                self._remove_children_recursive(child_path)
            
            # 从内存中移除
            self.path_to_node.pop(child_path, None)
        
        # 清除父子关系
        self.parent_to_children.pop(parent_path, None)
    
    def _move_to_trash(self, path: str):
        """移动到回收站（跨平台）"""
        import platform
        
        system = platform.system()
        
        if system == "Windows":
            # Windows: 使用winshell
            try:
                import winshell
                winshell.delete_file(path, no_confirm=True)
            except ImportError:
                # 回退到send2trash
                import send2trash
                send2trash.send2trash(path)
        elif system == "Darwin":
            # macOS: 使用AppKit
            try:
                from AppKit import NSURL, NSFileManager
                from Foundation import NSMutableDictionary
                
                file_url = NSURL.fileURLWithPath_(path)
                file_manager = NSFileManager.defaultManager()
                file_manager.trashItemAtURL_resultingItemURL_error_(
                    file_url, None, None
                )
            except ImportError:
                import send2trash
                send2trash.send2trash(path)
        else:
            # Linux/其他: 使用send2trash
            import send2trash
            send2trash.send2trash(path)
    
    def copy_node(self, source_path: str, dest_parent_path: str) -> Optional[TreeNode]:
        """复制节点"""
        try:
            # 获取源节点和目标父节点
            source_node = self.get_node(source_path)
            dest_parent_node = self.get_node(dest_parent_path)
            
            if not source_node or not dest_parent_node or not dest_parent_node.is_dir:
                return None
            
            # 检查目标父节点是否锁定
            if dest_parent_node.is_locked:
                return None
            
            # 构建目标路径
            dest_path = os.path.join(dest_parent_path, source_node.name)
            
            # 处理重名冲突
            dest_path = self._resolve_name_conflict(dest_path)
            
            # 复制文件/文件夹
            import shutil
            
            if source_node.is_dir:
                shutil.copytree(source_path, dest_path)
            else:
                shutil.copy2(source_path, dest_path)
            
            # 创建新节点
            new_node = TreeNode(
                path=dest_path,
                name=os.path.basename(dest_path),
                node_type=source_node.node_type,
                parent_path=dest_parent_path,
                depth=dest_parent_node.depth + 1,
                extension=source_node.extension
            )
            new_node.update_from_file_system()
            
            # 添加到模型
            self.path_to_node[dest_path] = new_node
            self.parent_to_children[dest_parent_path].append(dest_path)
            
            # 更新父节点
            if not dest_parent_node.has_children:
                dest_parent_node.has_children = True
                self.node_updated.emit(dest_parent_node)
            
            # 如果是文件夹，异步加载子节点
            if new_node.is_dir:
                self._async_load_children(new_node)
            
            # 保存到缓存
            self.cache_manager.save_node(new_node)
            
            # 通知UI
            self.node_added.emit(new_node)
            
            return new_node
            
        except (OSError, IOError, shutil.Error) as e:
            print(f"复制失败: {e}")
            return None
    
    def move_node(self, source_path: str, dest_parent_path: str) -> Optional[TreeNode]:
        """移动节点"""
        try:
            # 获取源节点和目标父节点
            source_node = self.get_node(source_path)
            dest_parent_node = self.get_node(dest_parent_path)
            
            if not source_node or not dest_parent_node or not dest_parent_node.is_dir:
                return None
            
            # 检查是否锁定
            if source_node.is_locked or dest_parent_node.is_locked:
                return None
            
            # 检查循环引用（不能将父文件夹移动到子文件夹）
            if self._is_ancestor(source_path, dest_parent_path):
                # 智能重命名方案
                return self._move_with_rename(source_path, dest_parent_path)
            
            # 构建目标路径
            dest_path = os.path.join(dest_parent_path, source_node.name)
            
            # 处理重名冲突
            dest_path = self._resolve_name_conflict(dest_path)
            
            # 移动文件/文件夹
            import shutil
            shutil.move(source_path, dest_path)
            
            # 记录旧路径
            old_path = source_node.path
            
            # 更新节点
            source_node.path = dest_path
            source_node.parent_path = dest_parent_path
            source_node.depth = dest_parent_node.depth + 1
            source_node.update_from_file_system()
            
            # 更新索引
            self.path_to_node.pop(old_path, None)
            self.path_to_node[dest_path] = source_node
            
            # 更新父子关系
            old_parent = os.path.dirname(old_path)
            if old_parent in self.parent_to_children:
                children = self.parent_to_children[old_parent]
                if old_path in children:
                    children.remove(old_path)
            
            if dest_parent_path not in self.parent_to_children:
                self.parent_to_children[dest_parent_path] = []
            
            if dest_path not in self.parent_to_children[dest_parent_path]:
                self.parent_to_children[dest_parent_path].append(dest_path)
            
            # 更新旧父节点
            old_parent_node = self.get_node(old_parent)
            if old_parent_node and old_parent_node.has_children:
                remaining_children = self.parent_to_children.get(old_parent, [])
                if not remaining_children:
                    old_parent_node.has_children = False
                    self.node_updated.emit(old_parent_node)
            
            # 更新新父节点
            if not dest_parent_node.has_children:
                dest_parent_node.has_children = True
                self.node_updated.emit(dest_parent_node)
            
            # 如果是文件夹，需要更新子节点的路径
            if source_node.is_dir:
                self._update_children_paths(old_path, dest_path)
            
            # 更新缓存
            self.cache_manager.save_node(source_node)
            self.cache_manager.invalidate(old_path)
            
            # 通知UI
            self.node_moved.emit(old_path, dest_path)
            
            return source_node
            
        except (OSError, IOError, shutil.Error) as e:
            print(f"移动失败: {e}")
            return None
    
    def _is_ancestor(self, ancestor_path: str, descendant_path: str) -> bool:
        """检查ancestor_path是否是descendant_path的祖先"""
        try:
            relative = os.path.relpath(descendant_path, ancestor_path)
            return not relative.startswith('..') and relative != '.'
        except ValueError:
            return False
    
    def _move_with_rename(self, source_path: str, dest_parent_path: str) -> Optional[TreeNode]:
        """移动节点并智能重命名（处理循环引用）"""
        try:
            source_node = self.get_node(source_path)
            dest_parent_node = self.get_node(dest_parent_path)
            
            if not source_node or not dest_parent_node:
                return None
            
            # 重命名源节点（添加"移动"后缀）
            new_name = f"{source_node.name}（移动）"
            dest_path = os.path.join(dest_parent_path, new_name)
            
            # 处理重名冲突
            dest_path = self._resolve_name_conflict(dest_path)
            
            # 移动文件/文件夹
            import shutil
            shutil.move(source_path, dest_path)
            
            # 更新节点（类似move_node逻辑）
            old_path = source_node.path
            source_node.path = dest_path
            source_node.parent_path = dest_parent_path
            source_node.name = os.path.basename(dest_path)
            source_node.depth = dest_parent_node.depth + 1
            source_node.update_from_file_system()
            
            # 更新索引和父子关系
            self._update_node_parent(old_path, dest_parent_path, source_node)
            
            # 通知UI
            self.node_moved.emit(old_path, dest_path)
            
            return source_node
            
        except (OSError, IOError, shutil.Error) as e:
            print(f"移动重命名失败: {e}")
            return None
    
    def _update_node_parent(self, old_path: str, new_parent_path: str, node: TreeNode):
        """更新节点的父节点关系"""
        # 从旧父节点移除
        old_parent = os.path.dirname(old_path)
        if old_parent in self.parent_to_children:
            children = self.parent_to_children[old_parent]
            if old_path in children:
                children.remove(old_path)
        
        # 添加到新父节点
        if new_parent_path not in self.parent_to_children:
            self.parent_to_children[new_parent_path] = []
        
        if node.path not in self.parent_to_children[new_parent_path]:
            self.parent_to_children[new_parent_path].append(node.path)
        
        # 更新路径索引
        self.path_to_node.pop(old_path, None)
        self.path_to_node[node.path] = node
        
        # 更新旧父节点
        old_parent_node = self.get_node(old_parent)
        if old_parent_node and old_parent_node.has_children:
            remaining_children = self.parent_to_children.get(old_parent, [])
            if not remaining_children:
                old_parent_node.has_children = False
                self.node_updated.emit(old_parent_node)
        
        # 更新新父节点
        new_parent_node = self.get_node(new_parent_path)
        if new_parent_node and not new_parent_node.has_children:
            new_parent_node.has_children = True
            self.node_updated.emit(new_parent_node)
    
    def _resolve_name_conflict(self, path: str) -> str:
        """处理名称冲突，自动重命名"""
        if not os.path.exists(path):
            return path
        
        directory = os.path.dirname(path)
        name, ext = os.path.splitext(os.path.basename(path))
        
        counter = 1
        while True:
            new_name = f"{name} ({counter}){ext}"
            new_path = os.path.join(directory, new_name)
            
            if not os.path.exists(new_path):
                return new_path
            
            counter += 1
    
    def _async_load_children(self, parent_node: TreeNode):
        """异步加载子节点"""
        if not parent_node.is_dir or parent_node.children_loaded:
            return
        
        parent_node.children_loaded = True
        # 这里可以启动一个后台任务来加载子节点
        # 简化实现：由异步加载器处理
    
    def lock_node(self, path: str) -> bool:
        """锁定节点"""
        try:
            node = self.get_node(path)
            if not node:
                return False
            
            # 设置只读属性
            os.chmod(path, stat.S_IREAD)
            
            # 更新节点类型
            if node.is_dir:
                node.node_type = NodeType.LOCKED_FOLDER
            else:
                node.node_type = NodeType.LOCKED_FILE
            
            node.is_readonly = True
            node.update_from_file_system()
            
            # 添加到锁定集合
            self.locked_nodes.add(path)
            
            # 更新缓存
            self.cache_manager.save_node(node)
            
            # 通知UI
            self.node_updated.emit(node)
            
            return True
            
        except (OSError, PermissionError) as e:
            print(f"锁定失败: {e}")
            return False
    
    def unlock_node(self, path: str) -> bool:
        """解锁节点"""
        try:
            node = self.get_node(path)
            if not node:
                return False
            
            # 取消只读属性
            os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
            
            # 更新节点类型
            if node.is_dir:
                node.node_type = NodeType.FOLDER
            else:
                node.node_type = NodeType.FILE
            
            node.is_readonly = False
            node.update_from_file_system()
            
            # 从锁定集合移除
            self.locked_nodes.discard(path)
            
            # 更新缓存
            self.cache_manager.save_node(node)
            
            # 通知UI
            self.node_updated.emit(node)
            
            return True
            
        except (OSError, PermissionError) as e:
            print(f"解锁失败: {e}")
            return False
    
    def set_clipboard(self, node: TreeNode, operation: str):
        """设置剪贴板"""
        self._clipboard_node = node
        self._clipboard_operation = operation
    
    def clear_clipboard(self):
        """清空剪贴板"""
        self._clipboard_node = None
        self._clipboard_operation = None
    
    def paste_from_clipboard(self, dest_parent_path: str) -> Optional[TreeNode]:
        """从剪贴板粘贴"""
        if not self._clipboard_node or not self._clipboard_operation:
            return None
        
        if self._clipboard_operation == 'copy':
            return self.copy_node(self._clipboard_node.path, dest_parent_path)
        elif self._clipboard_operation == 'cut':
            result = self.move_node(self._clipboard_node.path, dest_parent_path)
            if result:
                self.clear_clipboard()
            return result
        
        return None
    
    def cleanup_cache(self):
        """清理过期缓存"""
        self.cache_manager.cleanup()
    
    def get_cache_stats(self) -> dict:
        """获取缓存统计信息"""
        return self.cache_manager.get_stats()
    
    def filter_nodes(self, filter_result: dict):
        """根据搜索结果过滤节点显示"""
        show_nodes = filter_result.get('show', [])
        hide_nodes = filter_result.get('hide', [])
        
        # 更新过滤状态
        self.is_filtered = True
        self.filtered_nodes = {node.path for node in show_nodes}
        self.hidden_nodes = {node.path for node in hide_nodes}
        
        # 通知视图更新
        self.filter_changed.emit(True)
        
    def reset_filter(self):
        """重置过滤状态，显示所有节点"""
        self.is_filtered = False
        self.filtered_nodes.clear()
        self.hidden_nodes.clear()
        
        # 通知视图更新
        self.filter_changed.emit(False)
        
    def is_node_visible(self, node_path: str) -> bool:
        """检查节点是否应该显示"""
        if not self.is_filtered:
            return True
        return node_path in self.filtered_nodes
    
    def refresh_node(self, path: str):
        """刷新节点"""
        node = self.get_node(path)
        if not node:
            return
        
        # 重新加载节点属性
        node.update_from_file_system()
        
        # 如果是文件夹，重新扫描子节点
        if node.is_dir:
            self._refresh_children(path)
        
        # 通知UI
        self.node_updated.emit(node)
    
    def _refresh_children(self, parent_path: str):
        """刷新子节点"""
        try:
            # 获取现有子节点
            existing_paths = set(self.parent_to_children.get(parent_path, []))
            
            # 扫描文件系统
            actual_paths = set()
            
            for item in os.listdir(parent_path):
                item_path = os.path.join(parent_path, item)
                
                # 跳过隐藏文件
                if item.startswith('.'):
                    continue
                
                actual_paths.add(item_path)
                
                # 如果节点不存在，创建它
                if item_path not in existing_paths:
                    node = self._load_single_node(item_path)
                    if node:
                        self.path_to_node[item_path] = node
                        self.parent_to_children[parent_path].append(item_path)
                        self.cache_manager.save_node(node)
                        self.node_added.emit(node)
            
            # 移除不存在的节点
            for path in existing_paths - actual_paths:
                if path in self.path_to_node:
                    self.path_to_node.pop(path, None)
                
                if parent_path in self.parent_to_children:
                    children = self.parent_to_children[parent_path]
                    if path in children:
                        children.remove(path)
                
                self.cache_manager.invalidate(path)
                self.node_removed.emit(path)
                
        except (OSError, PermissionError) as e:
            print(f"刷新子节点失败 {parent_path}: {e}")