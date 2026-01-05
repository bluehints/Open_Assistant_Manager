#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件节点数据模型
"""

import os
import stat
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class NodeType(Enum):
    """节点类型枚举"""
    FILE = "file"
    FOLDER = "folder"
    TEMPLATE_FOLDER = "template_folder"
    LOCKED_FILE = "locked_file"
    LOCKED_FOLDER = "locked_folder"


class NodeStatus(Enum):
    """节点状态枚举"""
    NORMAL = "normal"
    CUT = "cut"
    LOCKED = "locked"
    LOADING = "loading"


@dataclass
class TreeNode:
    """
    树节点数据类
    使用dataclass简化数据管理
    """
    # 基础属性
    path: str
    name: str
    node_type: NodeType
    parent_path: str = ""
    
    # 文件属性
    size: int = 0
    modified_time: float = 0
    created_time: float = 0
    is_readonly: bool = False
    extension: str = ""
    
    # 树结构属性
    depth: int = 0
    has_children: bool = False
    children_loaded: bool = False
    child_count: int = 0
    children: List[str] = field(default_factory=list)  # 子节点路径列表
    
    # 状态属性
    status: NodeStatus = NodeStatus.NORMAL
    is_expanded: bool = False
    is_selected: bool = False
    
    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_dir(self) -> bool:
        """判断是否是目录"""
        return self.node_type in [NodeType.FOLDER, NodeType.TEMPLATE_FOLDER, NodeType.LOCKED_FOLDER]
    
    @property
    def is_file(self) -> bool:
        """判断是否是文件"""
        return self.node_type in [NodeType.FILE, NodeType.LOCKED_FILE]
    
    @property
    def is_locked(self) -> bool:
        """判断是否锁定"""
        return self.node_type in [NodeType.LOCKED_FILE, NodeType.LOCKED_FOLDER]
    
    @property
    def is_template(self) -> bool:
        """判断是否是模板"""
        return self.node_type == NodeType.TEMPLATE_FOLDER
    
    def update_from_file_system(self):
        """从文件系统更新属性"""
        try:
            stat_info = os.stat(self.path)
            self.size = stat_info.st_size
            self.modified_time = stat_info.st_mtime
            self.created_time = stat_info.st_ctime
            self.is_readonly = not os.access(self.path, os.W_OK)
            
            if self.is_dir:
                try:
                    self.child_count = len(os.listdir(self.path))
                    self.has_children = self.child_count > 0
                except (PermissionError, OSError):
                    self.child_count = 0
                    self.has_children = False
        except (OSError, PermissionError):
            pass
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'path': self.path,
            'name': self.name,
            'node_type': self.node_type.value if hasattr(self.node_type, 'value') else str(self.node_type),
            'parent_path': self.parent_path,
            'size': self.size,
            'modified_time': self.modified_time,
            'created_time': self.created_time,
            'is_readonly': self.is_readonly,
            'depth': self.depth,
            'has_children': self.has_children,
            'children_loaded': self.children_loaded,
            'child_count': self.child_count,
            'status': self.status.value if hasattr(self.status, 'value') else str(self.status),
            'is_expanded': self.is_expanded,
            'is_selected': self.is_selected,
            'metadata': self.metadata.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TreeNode':
        """从字典创建节点"""
        # 处理枚举类型，兼容字符串形式
        node_type_value = data['node_type']
        if isinstance(node_type_value, str):
            node_type = NodeType(node_type_value)
        else:
            node_type = node_type_value
        
        status_value = data['status']
        if isinstance(status_value, str):
            status = NodeStatus(status_value)
        else:
            status = status_value
        
        node = cls(
            path=data['path'],
            name=data['name'],
            node_type=node_type,
            parent_path=data['parent_path'],
            size=data['size'],
            modified_time=data['modified_time'],
            created_time=data['created_time'],
            is_readonly=data['is_readonly'],
            depth=data['depth'],
            has_children=data['has_children'],
            children_loaded=data['children_loaded'],
            child_count=data['child_count'],
            status=status,
            is_expanded=data['is_expanded'],
            is_selected=data['is_selected'],
            metadata=data.get('metadata', {}).copy()
        )
        return node