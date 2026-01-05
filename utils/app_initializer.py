#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用程序初始化器
负责应用程序的初始化和设置
"""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtGui import QFont, QPalette, QColor
from PySide6.QtWidgets import QApplication

from models.config_manager import ConfigManager


class AppInitializer:
    """应用程序初始化器"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.app = None
        
    def initialize(self, app: QApplication) -> ConfigManager:
        """初始化应用程序"""
        self.app = app
        
        # 初始化配置管理器
        self.config_manager = ConfigManager()
        
        # 应用程序设置
        self._setup_application_attributes()
        
        # 设置样式
        self._setup_style()
        
        # 应用样式表
        self._apply_stylesheet()
        
        # 设置应用程序图标
        self._setup_application_icon()
        
        # 设置翻译
        self._setup_translations()
        
        return self.config_manager
    
    def _setup_style(self):
        """设置应用程序样式"""
        # 简化样式设置，不再应用主题
        pass
        
    def apply_theme(self, theme_name: str):
        """应用指定主题"""
        # 简化主题功能，暂时不实现主题切换
        pass
    
    def _apply_main_theme(self):
        """应用主要主题"""
        try:
            with open('resources/styles/main.qss', 'r', encoding='utf-8') as f:
                stylesheet = f.read()
                self.app.setStyleSheet(stylesheet)
        except FileNotFoundError:
            print("未找到主要主题样式表")
            
    def _apply_dark_theme(self):
        """应用深色主题"""
        try:
            with open('resources/styles/dark.qss', 'r', encoding='utf-8') as f:
                stylesheet = f.read()
                self.app.setStyleSheet(stylesheet)
        except FileNotFoundError:
            print("未找到深色主题样式表")
            
    def _apply_light_theme(self):
        """应用浅色主题"""
        try:
            with open('resources/styles/light.qss', 'r', encoding='utf-8') as f:
                stylesheet = f.read()
                self.app.setStyleSheet(stylesheet)
        except FileNotFoundError:
            print("未找到浅色主题样式表")
    
    def _apply_stylesheet(self):
        """应用样式表"""
        stylesheet = """
        QMainWindow {
            background-color: palette(window);
        }
        
        QTreeWidget {
            alternate-background-color: palette(alternate-base);
        }
        
        QTreeWidget::item:selected {
            background-color: palette(highlight);
            color: palette(highlighted-text);
        }
        
        QTreeWidget::item:hover {
            background-color: palette(button);
        }
        
        QPushButton {
            padding: 5px 10px;
            border-radius: 3px;
            border: 1px solid palette(mid);
        }
        
        QPushButton:hover {
            background-color: palette(button);
        }
        
        QPushButton:pressed {
            background-color: palette(dark);
        }
        
        QLineEdit, QComboBox {
            padding: 5px;
            border: 1px solid palette(mid);
            border-radius: 3px;
            background-color: palette(base);
        }
        
        QLineEdit:focus, QComboBox:focus {
            border: 2px solid palette(highlight);
        }
        
        QScrollBar:vertical {
            background-color: palette(window);
            width: 12px;
            border-radius: 6px;
        }
        
        QScrollBar::handle:vertical {
            background-color: palette(mid);
            border-radius: 6px;
            min-height: 20px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: palette(highlight);
        }
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
        }
        """
        
        self.app.setStyleSheet(stylesheet)
    
    def _setup_application_attributes(self):
        """设置应用程序属性"""
        app_info = self.config_manager.get('application', {})
        
        self.app.setApplicationName(app_info.get('name', 'Open资料助手'))
        self.app.setApplicationVersion(app_info.get('version', '2.0.0'))
        self.app.setOrganizationName(app_info.get('company', 'Open Assistant'))
        self.app.setOrganizationDomain("open-assistant.org")
        
        # 设置Qt设置
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    
    def _setup_application_icon(self):
        """设置应用程序图标"""
        # 这里可以加载应用程序图标
        # 简化实现：使用Qt默认图标
        pass
    
    def _setup_translations(self):
        """设置翻译"""
        # 如果需要多语言支持，可以在这里加载翻译文件
        pass
    
    def cleanup(self):
        """清理资源"""
        # 保存当前状态
        state = {
            'window_state': {},
            'last_project': None,
            'session_time': None,
        }
        
        self.config_manager.save_state(state)