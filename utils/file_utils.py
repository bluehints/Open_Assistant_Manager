#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件工具类
提供文件操作相关工具函数
"""

import os
import shutil
import stat
import time
from datetime import datetime
from typing import Optional, List, Tuple


class FileUtils:
    """文件工具类"""
    
    @staticmethod
    def format_size(size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"
    
    @staticmethod
    def format_time(timestamp: float) -> str:
        """格式化时间戳"""
        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    
    @staticmethod
    def get_file_extension(filename: str) -> str:
        """获取文件扩展名"""
        return os.path.splitext(filename)[1].lower()
    
    @staticmethod
    def is_hidden_file(path: str) -> bool:
        """检查是否是隐藏文件"""
        name = os.path.basename(path)
        return name.startswith('.')
    
    @staticmethod
    def make_writable(path: str) -> bool:
        """使文件/文件夹可写"""
        try:
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            return True
        except (OSError, PermissionError):
            return False
    
    @staticmethod
    def make_readonly(path: str) -> bool:
        """使文件/文件夹只读"""
        try:
            os.chmod(path, stat.S_IREAD)
            return True
        except (OSError, PermissionError):
            return False
    
    @staticmethod
    def safe_delete(path: str, to_trash: bool = True) -> bool:
        """安全删除文件/文件夹"""
        try:
            if not os.path.exists(path):
                return True
            
            if to_trash:
                # 移动到回收站
                return FileUtils.move_to_trash(path)
            else:
                # 永久删除
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                return True
                
        except (OSError, shutil.Error) as e:
            print(f"删除失败 {path}: {e}")
            return False
    
    @staticmethod
    def move_to_trash(path: str) -> bool:
        """移动到回收站（跨平台）"""
        try:
            import platform
            import send2trash
            
            system = platform.system()
            
            # 使用send2trash跨平台处理
            send2trash.send2trash(path)
            return True
            
        except ImportError:
            print("请安装 send2trash 库以支持回收站功能")
            return False
        except Exception as e:
            print(f"移动到回收站失败: {e}")
            return False
    
    @staticmethod
    def resolve_name_conflict(path: str) -> str:
        """解决名称冲突，自动重命名"""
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
    
    @staticmethod
    def copy_with_progress(src: str, dst: str, callback=None) -> bool:
        """带进度回调的复制"""
        try:
            if os.path.isdir(src):
                # 复制文件夹
                shutil.copytree(src, dst, copy_function=FileUtils._copy_file_with_callback)
            else:
                # 复制文件
                FileUtils._copy_file_with_callback(src, dst)
            
            return True
            
        except (OSError, shutil.Error) as e:
            print(f"复制失败 {src} -> {dst}: {e}")
            return False
    
    @staticmethod
    def _copy_file_with_callback(src: str, dst: str):
        """复制文件并调用回调"""
        # 创建目标目录
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        
        # 复制文件
        shutil.copy2(src, dst)
    
    @staticmethod
    def get_file_info(path: str) -> Optional[dict]:
        """获取文件信息"""
        try:
            stat_info = os.stat(path)
            
            info = {
                'path': path,
                'name': os.path.basename(path),
                'is_dir': os.path.isdir(path),
                'size': stat_info.st_size,
                'created': stat_info.st_ctime,
                'modified': stat_info.st_mtime,
                'accessed': stat_info.st_atime,
                'mode': stat_info.st_mode,
                'is_readonly': not os.access(path, os.W_OK)
            }
            
            return info
            
        except (OSError, PermissionError):
            return None