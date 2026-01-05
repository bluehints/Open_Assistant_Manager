#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
缓存管理器
实现三级缓存系统
"""

import os
import pickle
import json
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from collections import OrderedDict
from pathlib import Path

from models.file_node import TreeNode


class CacheManager:
    """三级缓存管理器"""
    
    def __init__(self, cache_dir: Optional[str] = None):
        # 设置缓存目录
        if cache_dir is None:
            # 使用项目目录下的cash文件夹
            cache_dir = os.path.join(os.getcwd(), "cash")
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # L1缓存：内存缓存 (LRU)
        self.memory_cache = OrderedDict()
        self.memory_cache_size = 10000
        self.memory_hits = 0
        self.memory_misses = 0
        
        # L2缓存：磁盘缓存 (SQLite)
        self.db_path = self.cache_dir / "tree_cache.db"
        
        # L3缓存：懒加载标记
        self.lazy_cache: Set[str] = set()
        
        # 缓存清理相关
        self.last_cleanup = datetime.now()
        self.cleanup_interval = timedelta(minutes=5)
        self.cache_ttl = timedelta(hours=24)
        
        # 锁
        self.memory_lock = threading.RLock()
        self.db_lock = threading.RLock()
        
        # 初始化懒加载缓存
        self._init_lazy_cache()
        
        self._init_database()
    
    def _init_lazy_cache(self):
        """初始化懒加载缓存"""
        # 可以从数据库或其他地方加载懒加载标记
        # 目前是空实现，可以根据需要扩展
        pass
    
    def _init_database(self):
        """初始化SQLite数据库"""
        with self.db_lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建节点缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS node_cache (
                    path TEXT PRIMARY KEY,
                    node_data BLOB,
                    access_time TIMESTAMP,
                    size INTEGER,
                    depth INTEGER
                )
            ''')
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_access_time ON node_cache(access_time)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_depth ON node_cache(depth)')
            
            conn.commit()
            conn.close()
    
    def save_node(self, node: TreeNode):
        """保存节点到缓存"""
        try:
            # L1缓存：内存
            with self.memory_lock:
                if len(self.memory_cache) >= self.memory_cache_size:
                    # 移除最久未访问的项
                    self.memory_cache.popitem(last=False)
                
                self.memory_cache[node.path] = {
                    'node': node,
                    'access_time': datetime.now()
                }
            
            # L2缓存：磁盘
            self._save_to_database(node)
            
        except Exception as e:
            print(f"保存缓存失败 {node.path}: {e}")
    
    def save_batch(self, nodes: List[TreeNode]):
        """批量保存节点"""
        try:
            current_time = datetime.now()
            
            # L1缓存：内存
            with self.memory_lock:
                for node in nodes:
                    if len(self.memory_cache) >= self.memory_cache_size:
                        self.memory_cache.popitem(last=False)
                    
                    self.memory_cache[node.path] = {
                        'node': node,
                        'access_time': current_time
                    }
            
            # L2缓存：磁盘（批量插入）
            self._save_batch_to_database(nodes)
            
        except Exception as e:
            print(f"批量保存缓存失败: {e}")
    
    def _save_to_database(self, node: TreeNode):
        """保存到数据库"""
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 序列化节点数据
                node_dict = node.to_dict()
                node_data = pickle.dumps(node_dict)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO node_cache 
                    (path, node_data, access_time, size, depth)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    node.path,
                    node_data,
                    datetime.now().isoformat(),
                    node.size,
                    node.depth
                ))
                
                conn.commit()
                conn.close()
                
        except Exception as e:
            print(f"保存到数据库失败 {node.path}: {e}")
    
    def _save_batch_to_database(self, nodes: List[TreeNode]):
        """批量保存到数据库"""
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                current_time = datetime.now().isoformat()
                
                for node in nodes:
                    node_dict = node.to_dict()
                    node_data = pickle.dumps(node_dict)
                    
                    cursor.execute('''
                        INSERT OR REPLACE INTO node_cache 
                        (path, node_data, access_time, size, depth)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (
                        node.path,
                        node_data,
                        current_time,
                        node.size,
                        node.depth
                    ))
                
                conn.commit()
                conn.close()
                
        except Exception as e:
            print(f"批量保存到数据库失败: {e}")
    
    def get_node(self, path: str) -> Optional[TreeNode]:
        """从缓存获取节点"""
        # L1缓存：内存
        with self.memory_lock:
            if path in self.memory_cache:
                cache_entry = self.memory_cache[path]
                cache_entry['access_time'] = datetime.now()
                self.memory_cache.move_to_end(path)
                self.memory_hits += 1
                return cache_entry['node']
        
        # L2缓存：磁盘
        node = self._get_from_database(path)
        if node:
            # 更新到L1缓存
            with self.memory_lock:
                if len(self.memory_cache) >= self.memory_cache_size:
                    self.memory_cache.popitem(last=False)
                
                self.memory_cache[path] = {
                    'node': node,
                    'access_time': datetime.now()
                }
            
            self.memory_misses += 1
            return node
        
        # L3缓存：懒加载标记
        if path in self.lazy_cache:
            # 可以触发异步加载
            pass
        
        self.memory_misses += 1
        return None
    
    def _get_from_database(self, path: str) -> Optional[TreeNode]:
        """从数据库获取节点"""
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute(
                    'SELECT node_data FROM node_cache WHERE path = ?',
                    (path,)
                )
                
                row = cursor.fetchone()
                conn.close()
                
                if row:
                    node_data = pickle.loads(row[0])
                    return TreeNode.from_dict(node_data)
                
                return None
                
        except Exception as e:
            print(f"从数据库获取失败 {path}: {e}")
            return None
    
    def invalidate(self, path: str):
        """使缓存失效"""
        # L1缓存
        with self.memory_lock:
            self.memory_cache.pop(path, None)
        
        # L2缓存
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM node_cache WHERE path = ?', (path,))
                conn.commit()
                conn.close()
                
        except Exception as e:
            print(f"数据库删除失败 {path}: {e}")
        
        # L3缓存
        self.lazy_cache.discard(path)
    
    def invalidate_recursive(self, parent_path: str):
        """递归使缓存失效"""
        # 从数据库获取所有子路径
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute(
                    'SELECT path FROM node_cache WHERE path LIKE ?',
                    (f"{parent_path}%",)
                )
                
                paths_to_remove = [row[0] for row in cursor.fetchall()]
                conn.close()
                
                # 批量删除
                for path in paths_to_remove:
                    self.invalidate(path)
                
        except Exception as e:
            print(f"递归删除缓存失败 {parent_path}: {e}")
    
    def cleanup(self):
        """清理过期缓存"""
        try:
            current_time = datetime.now()
            
            # 检查是否需要清理
            if current_time - self.last_cleanup < self.cleanup_interval:
                return
            
            self.last_cleanup = current_time
            cutoff_time = (current_time - self.cache_ttl).isoformat()
            
            # 清理数据库
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute(
                    'DELETE FROM node_cache WHERE access_time < ?',
                    (cutoff_time,)
                )
                
                deleted_count = cursor.rowcount
                conn.commit()
                conn.close()
                
                print(f"清理了 {deleted_count} 个过期缓存项")
            
            # 清理内存缓存（可选）
            with self.memory_lock:
                # 简单策略：保留最近访问的50%
                if len(self.memory_cache) > self.memory_cache_size:
                    items_to_remove = len(self.memory_cache) - self.memory_cache_size // 2
                    for _ in range(items_to_remove):
                        self.memory_cache.popitem(last=False)
            
        except Exception as e:
            print(f"清理缓存失败: {e}")
    
    def get_stats(self) -> Dict[str, any]:
        """获取缓存统计信息"""
        with self.memory_lock:
            memory_size = len(self.memory_cache)
        
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM node_cache')
                disk_size = cursor.fetchone()[0]
                
                cursor.execute('SELECT SUM(size) FROM node_cache')
                total_size = cursor.fetchone()[0] or 0
                
                conn.close()
                
        except Exception as e:
            print(f"获取缓存统计失败: {e}")
            disk_size = 0
            total_size = 0
        
        total_requests = self.memory_hits + self.memory_misses
        hit_rate = (self.memory_hits / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'memory_cache_size': memory_size,
            'disk_cache_size': disk_size,
            'total_cache_size': total_size,
            'memory_hits': self.memory_hits,
            'memory_misses': self.memory_misses,
            'hit_rate': f"{hit_rate:.1f}%",
            'lazy_cache_size': len(self.lazy_cache)
        }
    
    def clear_all(self):
        """清空所有缓存"""
        # L1缓存
        with self.memory_lock:
            self.memory_cache.clear()
        
        # L2缓存
        try:
            with self.db_lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM node_cache')
                conn.commit()
                conn.close()
                
        except Exception as e:
            print(f"清空数据库失败: {e}")
        
        # L3缓存
        self.lazy_cache.clear()
        
        # 重置统计
        self.memory_hits = 0
        self.memory_misses = 0