#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索服务
提供文件树节点的搜索过滤功能
"""

from typing import List, Optional
from models.file_node import TreeNode
import re


class SearchService:
    """
    搜索服务类
    负责处理文件树节点的搜索和过滤
    """
    
    def __init__(self):
        """初始化搜索服务"""
        pass
    
    def search_nodes(self, tree_model, root_node: TreeNode, search_term: str, use_regex: bool = False) -> List[TreeNode]:
        """
        在文件树中搜索匹配的节点
        
        Args:
            tree_model: 树模型
            root_node: 根节点
            search_term: 搜索词
            use_regex: 是否使用正则表达式
            
        Returns:
            匹配的节点列表
        """
        if not search_term:
            return []
            
        matched_nodes = []
        self._search_recursive(tree_model, root_node, search_term, matched_nodes, use_regex)
        return matched_nodes
    
    def _search_recursive(self, tree_model, node: TreeNode, search_term: str, matched_nodes: List[TreeNode], use_regex: bool = False):
        """
        递归搜索节点
        
        Args:
            tree_model: 树模型
            node: 当前节点
            search_term: 搜索词
            matched_nodes: 匹配节点列表
            use_regex: 是否使用正则表达式
        """
        # 检查当前节点是否匹配
        if use_regex:
            try:
                if re.search(search_term, node.name, re.IGNORECASE):
                    matched_nodes.append(node)
            except re.error:
                # 如果正则表达式无效，则回退到普通搜索
                if search_term.lower() in node.name.lower():
                    matched_nodes.append(node)
        else:
            if search_term.lower() in node.name.lower():
                matched_nodes.append(node)
        
        # 递归搜索子节点
        # 确保所有子节点都被加载
        children = tree_model.get_children(node.path)
        for child_node in children:
            if child_node:
                self._search_recursive(tree_model, child_node, search_term, matched_nodes, use_regex)
    
    def filter_tree(self, tree_model, root_node: TreeNode, search_term: str, use_regex: bool = False) -> dict:
        """
        过滤整个树，返回需要显示和隐藏的节点
        
        Args:
            tree_model: 树模型
            root_node: 根节点
            search_term: 搜索词
            use_regex: 是否使用正则表达式
            
        Returns:
            包含显示节点和隐藏节点的字典
        """
        if not search_term:
            return {'show': [], 'hide': []}
            
        matched_nodes = self.search_nodes(tree_model, root_node, search_term, use_regex)
        
        # 获取所有节点
        all_nodes = []
        self._collect_all_nodes_from_model(tree_model, root_node, all_nodes)
        
        # 为所有节点清除匹配标记
        for node in all_nodes:
            node.is_matched = False
        
        # 为真正匹配的节点添加标记
        for node in matched_nodes:
            node.is_matched = True
        
        # 确定需要显示的节点（匹配节点及其所有父节点）
        show_nodes = []
        for node in matched_nodes:
            # 添加匹配的节点
            if node not in show_nodes:
                show_nodes.append(node)
            
            # 添加所有父节点
            parent = self._get_parent_node(tree_model, node)
            while parent:
                if parent not in show_nodes:
                    show_nodes.append(parent)
                    # 确保父节点展开以显示子节点
                    parent.is_expanded = True
                parent = self._get_parent_node(tree_model, parent)
        
        # 根节点始终显示
        if root_node not in show_nodes:
            show_nodes.append(root_node)
        
        # 确定需要隐藏的节点
        hide_nodes = [node for node in all_nodes if node not in show_nodes]
        
        return {
            'show': list(show_nodes),
            'hide': hide_nodes
        }
    
    def _collect_all_nodes(self, node: TreeNode, all_nodes: List[TreeNode]):
        """
        收集所有节点
        
        Args:
            node: 当前节点
            all_nodes: 所有节点列表
        """
        if node not in all_nodes:
            all_nodes.append(node)
        
        # 注意：node.children 是路径字符串列表，不是节点对象列表
        # 在当前上下文中，我们只能收集当前节点，无法递归获取子节点
        # 子节点的获取需要在TreeModel中完成
    
    def _get_parent_node(self, tree_model, node: TreeNode) -> Optional[TreeNode]:
        """
        获取节点的父节点
        
        Args:
            tree_model: 树模型
            node: 节点
            
        Returns:
            父节点或None
        """
        if node.parent_path:
            return tree_model.get_node(node.parent_path)
        return None
    
    def _collect_all_nodes_from_model(self, tree_model, node: TreeNode, all_nodes: List[TreeNode]):
        """
        从TreeModel收集所有节点
        
        Args:
            tree_model: 树模型
            node: 当前节点
            all_nodes: 所有节点列表
        """
        if node not in all_nodes:
            all_nodes.append(node)
        else:
            # 防止循环引用
            return
        
        # 通过tree_model获取所有子节点
        if hasattr(node, 'children') and node.children:
            for child_path in node.children:
                child_node = tree_model.get_node(child_path)
                if child_node:
                    self._collect_all_nodes_from_model(tree_model, child_node, all_nodes)