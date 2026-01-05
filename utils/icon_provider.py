#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SVG图标提供器
支持SVG图标的多尺寸渲染和主题化
"""

import os
from pathlib import Path
from typing import Optional, Dict, Tuple
from dataclasses import dataclass

from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt, QSize, QByteArray
from PySide6.QtWidgets import QApplication, QStyle


@dataclass
class IconTheme:
    """图标主题配置"""
    name: str
    primary_color: QColor
    secondary_color: QColor
    stroke_width: float = 1.0


class SvgIconProvider:
    """SVG图标提供器"""
    
    # 内置主题
    THEMES = {
        'light': IconTheme(
            name='light',
            primary_color=QColor(51, 51, 51),      # 深灰色
            secondary_color=QColor(102, 102, 102)  # 浅灰色
        ),
        'dark': IconTheme(
            name='dark',
            primary_color=QColor(224, 224, 224),   # 浅灰色
            secondary_color=QColor(170, 170, 170)  # 中灰色
        ),
        'blue': IconTheme(
            name='blue',
            primary_color=QColor(66, 133, 244),    # 谷歌蓝
            secondary_color=QColor(26, 115, 232)   # 深蓝
        ),
        'green': IconTheme(
            name='green',
            primary_color=QColor(52, 168, 83),     # 谷歌绿
            secondary_color=QColor(30, 142, 62)    # 深绿
        )
    }
    
    def __init__(self, icon_dir: Optional[str] = None):
        # 图标目录
        if icon_dir is None:
            # 默认图标目录
            base_dir = Path(__file__).parent.parent
            icon_dir = base_dir / "resources" / "icons" / "svg"
        
        self.icon_dir = Path(icon_dir)
        
        # 图标缓存：theme -> size -> name -> QIcon
        self.icon_cache: Dict[str, Dict[str, Dict[str, QIcon]]] = {}
        
        # SVG渲染器缓存
        self.svg_renderers: Dict[str, QSvgRenderer] = {}
        
        # 当前主题
        self.current_theme = 'light'
        
        # 备用系统图标
        self.fallback_icons = self._init_fallback_icons()
        
        # 文件扩展名到图标名的映射
        self.extension_map = self._init_extension_map()
    
    def _init_fallback_icons(self) -> Dict[str, QIcon]:
        """初始化备用系统图标"""
        style = QApplication.style()
        
        return {
            'folder': QIcon.fromTheme("folder") or 
                     style.standardIcon(QStyle.StandardPixmap.SP_DirIcon),
            'folder-open': QIcon.fromTheme("folder-open") or 
                          style.standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon),
            'file': QIcon.fromTheme("text-x-generic") or 
                   style.standardIcon(QStyle.StandardPixmap.SP_FileIcon),
            'locked': QIcon.fromTheme("object-locked") or 
                     style.standardIcon(QStyle.StandardPixmap.SP_DialogCancelButton)
        }
    
    def _init_extension_map(self) -> Dict[str, str]:
        """初始化文件扩展名映射"""
        return {
            # 文档
            '.txt': 'text',
            '.md': 'markdown',
            '.pdf': 'pdf',
            '.doc': 'word',
            '.docx': 'word',
            '.odt': 'word',
            '.rtf': 'word',
            
            # 表格
            '.xls': 'excel',
            '.xlsx': 'excel',
            '.ods': 'excel',
            '.csv': 'csv',
            
            # 演示文稿
            '.ppt': 'powerpoint',
            '.pptx': 'powerpoint',
            '.odp': 'powerpoint',
            
            # 代码
            '.py': 'python',
            '.js': 'javascript',
            '.html': 'html',
            '.css': 'css',
            '.json': 'json',
            '.xml': 'xml',
            '.sql': 'database',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.h': 'header',
            
            # 图像
            '.jpg': 'image',
            '.jpeg': 'image',
            '.png': 'image',
            '.gif': 'image',
            '.bmp': 'image',
            '.svg': 'vector',
            '.ico': 'image',
            '.webp': 'image',
            '.tiff': 'image',
            
            # 音频
            '.mp3': 'audio',
            '.wav': 'audio',
            '.ogg': 'audio',
            '.flac': 'audio',
            '.m4a': 'audio',
            
            # 视频
            '.mp4': 'video',
            '.avi': 'video',
            '.mov': 'video',
            '.mkv': 'video',
            '.flv': 'video',
            '.webm': 'video',
            
            # 压缩文件
            '.zip': 'archive',
            '.rar': 'archive',
            '.7z': 'archive',
            '.tar': 'archive',
            '.gz': 'archive',
            '.bz2': 'archive',
            
            # 其他
            '.exe': 'executable',
            '.dll': 'library',
            '.so': 'library',
            '.dylib': 'library',
            '.ini': 'config',
            '.cfg': 'config',
            '.yml': 'config',
            '.yaml': 'config',
            '.log': 'log'
        }
    
    def set_theme(self, theme_name: str):
        """设置主题"""
        if theme_name in self.THEMES:
            self.current_theme = theme_name
            # 清空缓存，重新生成图标
            self.clear_cache()
    
    def get_icon(self, icon_name: str, size: int = 16) -> QIcon:
        """获取图标"""
        # 检查缓存
        if (self.current_theme in self.icon_cache and 
            str(size) in self.icon_cache[self.current_theme] and
            icon_name in self.icon_cache[self.current_theme][str(size)]):
            return self.icon_cache[self.current_theme][str(size)][icon_name]
        
        # 加载SVG并渲染
        icon = self._load_svg_icon(icon_name, size)
        
        # 缓存
        if self.current_theme not in self.icon_cache:
            self.icon_cache[self.current_theme] = {}
        if str(size) not in self.icon_cache[self.current_theme]:
            self.icon_cache[self.current_theme][str(size)] = {}
        
        self.icon_cache[self.current_theme][str(size)][icon_name] = icon
        
        return icon
    
    def get_file_icon(self, file_path: str, size: int = 16) -> QIcon:
        """获取文件图标"""
        import os
        
        # 如果是文件夹
        if os.path.isdir(file_path):
            return self.get_folder_icon(size)
        
        # 获取文件扩展名
        ext = os.path.splitext(file_path)[1].lower()
        
        # 映射到图标名
        icon_name = self.extension_map.get(ext, 'file')
        
        return self.get_icon(icon_name, size)
    
    def get_folder_icon(self, size: int = 16, open: bool = False, locked: bool = False) -> QIcon:
        """获取文件夹图标"""
        if locked:
            return self.get_icon('folder-locked', size)
        elif open:
            return self.get_icon('folder-open', size)
        else:
            return self.get_icon('folder', size)
    
    def _load_svg_icon(self, icon_name: str, size: int) -> QIcon:
        """加载SVG图标"""
        # SVG文件路径
        svg_path = self.icon_dir / f"{icon_name}.svg"
        
        if not svg_path.exists():
            # 尝试备用路径
            svg_path = self.icon_dir / "default.svg"
            if not svg_path.exists():
                # 返回备用图标
                return self._get_fallback_icon(icon_name)
        
        # 从缓存获取渲染器
        if icon_name not in self.svg_renderers:
            try:
                renderer = QSvgRenderer(str(svg_path))
                self.svg_renderers[icon_name] = renderer
            except Exception as e:
                print(f"加载SVG失败 {icon_name}: {e}")
                return self._get_fallback_icon(icon_name)
        
        renderer = self.svg_renderers[icon_name]
        
        # 创建多尺寸图标
        icon = QIcon()
        
        # 多个尺寸：16x16, 24x24, 32x32, 48x48, 64x64
        sizes = [16, 24, 32, 48, 64]
        
        for s in sizes:
            pixmap = self._render_svg_to_pixmap(renderer, s, s)
            if pixmap:
                icon.addPixmap(pixmap)
        
        return icon
    
    def _render_svg_to_pixmap(self, renderer: QSvgRenderer, width: int, height: int) -> Optional[QPixmap]:
        """渲染SVG到QPixmap"""
        try:
            pixmap = QPixmap(width, height)
            pixmap.fill(Qt.GlobalColor.transparent)
            
            painter = QPainter(pixmap)
            renderer.render(painter)
            painter.end()
            
            return pixmap
        except Exception as e:
            print(f"渲染SVG失败: {e}")
            return None
    
    def _get_fallback_icon(self, icon_name: str) -> QIcon:
        """获取备用图标"""
        # 映射到系统图标
        fallback_map = {
            'folder': 'folder',
            'folder-open': 'folder-open',
            'folder-locked': 'locked',
            'file': 'file'
        }
        
        fallback_name = fallback_map.get(icon_name, 'file')
        return self.fallback_icons.get(fallback_name, self.fallback_icons['file'])
    
    def clear_cache(self):
        """清空图标缓存"""
        self.icon_cache.clear()
        self.svg_renderers.clear()
    
    def create_themed_svg(self, svg_content: str, theme: IconTheme) -> str:
        """创建主题化的SVG内容"""
        # 这里可以实现SVG颜色替换
        # 简单实现：替换颜色占位符
        themed_svg = svg_content
        
        # 替换主色
        primary_hex = theme.primary_color.name()
        themed_svg = themed_svg.replace('{{primary_color}}', primary_hex)
        
        # 替换辅色
        secondary_hex = theme.secondary_color.name()
        themed_svg = themed_svg.replace('{{secondary_color}}', secondary_hex)
        
        return themed_svg