#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
异步树加载器
在后台线程中加载文件树，避免界面卡顿
"""

import os
import threading
import time
from typing import List, Optional
from collections import deque

from PySide6.QtCore import QObject, Signal

from models.file_node import TreeNode, NodeType

class AsyncTreeLoader(QObject):
    """
    异步树加载器
    使用生产者-消费者模式在后台加载文件树
    """
    
    # 信号定义
    batch_ready = Signal(list)           # 一批节点数据就绪
    progress_changed = Signal(int, int)  # 进度更新（当前，总数）
    loading_finished = Signal()          # 加载完成
    loading_failed = Signal(str)         # 加载失败
    
    def __init__(self):
        super().__init__()
        self.is_running = False
        self.should_stop = False
        
        # 配置参数
        self.batch_size = 500
        self.max_depth = 10
        self.skip_hidden = True
        
        # 工作线程
        self.worker_thread = None
        
        # 统计信息
        self.total_nodes = 0
        self.loaded_nodes = 0
        self.start_time = 0
    
    def start_loading(self, root_path: str):
        """开始异步加载"""
        if self.is_running:
            self.stop_loading()
        
        self.is_running = True
        self.should_stop = False
        self.total_nodes = 0
        self.loaded_nodes = 0
        self.start_time = time.time()
        
        # 启动工作线程
        self.worker_thread = threading.Thread(
            target=self._load_tree_worker,
            args=(root_path,),
            daemon=True
        )
        self.worker_thread.start()
    
    def stop_loading(self):
        """停止加载"""
        self.should_stop = True
        
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=2.0)
        
        self.is_running = False
    
    def _load_tree_worker(self, root_path: str):
        """工作线程：加载树结构"""
        try:
            if not os.path.isdir(root_path):
                self.loading_failed.emit(f"路径不是目录: {root_path}")
                return
            
            # 第一阶段：快速扫描，统计节点数量
            print("开始扫描目录结构...")
            self._count_nodes(root_path)
            
            if self.total_nodes == 0:
                self.loading_finished.emit()
                return
            
            print(f"发现 {self.total_nodes} 个节点，开始加载...")
            
            # 第二阶段：分批加载节点
            self._load_nodes_batch(root_path)
            
            # 第三阶段：加载完成
            elapsed = time.time() - self.start_time
            print(f"加载完成，耗时: {elapsed:.2f}秒")
            self.loading_finished.emit()
            
        except Exception as e:
            error_msg = f"加载失败: {str(e)}"
            print(error_msg)
            self.loading_failed.emit(error_msg)
        
        finally:
            self.is_running = False
    
    def _count_nodes(self, root_path: str):
        """统计节点数量"""
        try:
            dir_queue = deque([(root_path, 0)])  # (path, depth)
            
            while dir_queue and not self.should_stop:
                current_path, depth = dir_queue.popleft()
                
                try:
                    with os.scandir(current_path) as entries:
                        for entry in entries:
                            if self.should_stop:
                                return
                            
                            # 跳过隐藏文件
                            if self.skip_hidden and entry.name.startswith('.'):
                                continue
                            
                            self.total_nodes += 1
                            
                            # 如果是目录且未超过最大深度，加入队列
                            if entry.is_dir() and depth < self.max_depth:
                                dir_queue.append((entry.path, depth + 1))
                            
                            # 每统计1000个节点报告一次进度
                            if self.total_nodes % 1000 == 0:
                                self.progress_changed.emit(0, self.total_nodes)
                                
                except PermissionError:
                    continue
                except OSError as e:
                    print(f"扫描目录失败 {current_path}: {e}")
                    continue
            
        except Exception as e:
            print(f"统计节点失败: {e}")
    
    def _load_nodes_batch(self, root_path: str):
        """分批加载节点"""
        try:
            dir_queue = deque([(root_path, 0)])  # (path, depth)
            current_batch = []
            
            while dir_queue and not self.should_stop:
                current_path, depth = dir_queue.popleft()
                
                try:
                    with os.scandir(current_path) as entries:
                        for entry in entries:
                            if self.should_stop:
                                return
                            
                            # 跳过隐藏文件
                            if self.skip_hidden and entry.name.startswith('.'):
                                continue
                            
                            # 创建节点
                            node = self._create_node(entry, depth)
                            if node:
                                current_batch.append(node)
                                self.loaded_nodes += 1
                            
                            # 如果是目录且未超过最大深度，加入队列
                            if entry.is_dir() and depth < self.max_depth:
                                dir_queue.append((entry.path, depth + 1))
                            
                            # 批量发送
                            if len(current_batch) >= self.batch_size:
                                self.batch_ready.emit(current_batch)
                                self.progress_changed.emit(self.loaded_nodes, self.total_nodes)
                                current_batch = []
                                time.sleep(0.01)  # 短暂休眠，避免UI卡顿
                
                except PermissionError:
                    continue
                except OSError as e:
                    print(f"加载目录失败 {current_path}: {e}")
                    continue
            
            # 发送最后一批
            if current_batch and not self.should_stop:
                self.batch_ready.emit(current_batch)
                self.progress_changed.emit(self.loaded_nodes, self.total_nodes)
            
        except Exception as e:
            print(f"加载节点失败: {e}")
    
    def _create_node(self, entry, depth: int) -> Optional[TreeNode]:
        """创建节点对象"""
        try:
            # 确定节点类型
            if entry.is_dir():
                # 检查是否锁定（只读）
                is_locked = not os.access(entry.path, os.W_OK)
                node_type = NodeType.LOCKED_FOLDER if is_locked else NodeType.FOLDER
            else:
                is_locked = not os.access(entry.path, os.W_OK)
                node_type = NodeType.LOCKED_FILE if is_locked else NodeType.FILE
            
            # 创建节点
            node = TreeNode(
                path=entry.path,
                name=entry.name,
                node_type=node_type,
                parent_path=os.path.dirname(entry.path),
                depth=depth,
                extension=os.path.splitext(entry.name)[1].lower() if entry.is_file() else ""
            )
            
            # 更新文件属性
            stat_info = entry.stat()
            node.size = stat_info.st_size
            node.modified_time = stat_info.st_mtime
            node.created_time = stat_info.st_ctime
            node.is_readonly = is_locked
            
            # 如果是目录，统计子节点数量
            if node.is_dir:
                try:
                    node.child_count = len(os.listdir(entry.path))
                    node.has_children = node.child_count > 0
                except (PermissionError, OSError):
                    node.child_count = 0
                    node.has_children = False
            
            return node
            
        except Exception as e:
            print(f"创建节点失败 {entry.path}: {e}")
            return None
    
    def is_loading(self) -> bool:
        """检查是否正在加载"""
        return self.is_running
    
    def get_progress(self) -> tuple[int, int]:
        """获取当前进度"""
        return self.loaded_nodes, self.total_nodes