#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理器
管理应用程序设置和配置
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: Optional[str] = None):
        # 设置配置目录
        if config_dir is None:
            # 使用项目目录下的data文件夹
            config_dir = os.path.join(os.getcwd(), "data")
        
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # 配置文件路径
        self.config_file = self.config_dir / "config.yaml"
        self.state_file = self.config_dir / "state.json"
        
        # 默认配置
        self.default_config = {
            'application': {
                'name': 'Open资料助手',
                'version': '2.0.0',
                'company': 'Open Assistant',
            },
            'window': {
                'width': 1200,
                'height': 800,
                'maximized': False,
                'geometry': None,
            },
            'tree': {
                'auto_expand_depth': 1,
                'show_hidden_files': False,
                'sort_by': 'name',
                'sort_order': 'ascending',
                'single_click_expand': False,
            },
            'operations': {
                'confirm_delete': True,
                'use_system_trash': True,
                'auto_refresh': True,
                'recursive_delete': True,
            },
            'performance': {
                'cache_enabled': True,
                'cache_size': 10000,
                'async_loading': True,
                'virtual_scroll': True,
                'batch_size': 500,
            },
            'appearance': {
                'theme': 'system',
                'font_size': 12,
                'icon_theme': 'system',
                'show_icons': True,
            },
            'recent': {
                'projects': [],
                'max_recent': 10,
            }
        }
        
        # 加载配置
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f) or {}
                
                # 合并默认配置
                return self._merge_dicts(self.default_config, config)
                
            except Exception as e:
                print(f"加载配置失败: {e}")
        
        # 返回默认配置
        return self.default_config.copy()
    
    def save_config(self):
        """保存配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
                
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def load_state(self) -> Dict[str, Any]:
        """加载状态"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载状态失败: {e}")
        
        return {}
    
    def save_state(self, state: Dict[str, Any]):
        """保存状态"""
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"保存状态失败: {e}")
    
    def get(self, key: str, default=None) -> Any:
        """获取配置值"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """设置配置值"""
        keys = key.split('.')
        config = self.config
        
        # 导航到目标位置
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # 设置值
        config[keys[-1]] = value
        
        # 保存配置
        self.save_config()
    
    def add_recent_project(self, path: str):
        """添加最近项目"""
        recent = self.get('recent.projects', [])
        
        # 移除重复项
        if path in recent:
            recent.remove(path)
        
        # 添加到开头
        recent.insert(0, path)
        
        # 限制数量
        max_recent = self.get('recent.max_recent', 10)
        if len(recent) > max_recent:
            recent = recent[:max_recent]
        
        # 保存
        self.set('recent.projects', recent)
    
    def get_recent_projects(self) -> list:
        """获取最近项目列表"""
        recent = self.get('recent.projects', [])
        
        # 过滤不存在的路径
        return [p for p in recent if os.path.exists(p)]
    
    def _merge_dicts(self, default: Dict, custom: Dict) -> Dict:
        """递归合并字典"""
        result = default.copy()
        
        for key, value in custom.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_dicts(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def get_cache_dir(self) -> Path:
        """获取缓存目录"""
        # 使用项目目录下的cash文件夹
        cache_dir = Path(os.path.join(os.getcwd(), "cash"))
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir
    
    def get_logs_dir(self) -> Path:
        """获取日志目录"""
        logs_dir = self.config_dir / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        return logs_dir
    
    def clear_cache(self):
        """清理缓存"""
        cache_dir = self.get_cache_dir()
        
        if cache_dir.exists():
            import shutil
            try:
                shutil.rmtree(cache_dir)
                cache_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                print(f"清理缓存失败: {e}")