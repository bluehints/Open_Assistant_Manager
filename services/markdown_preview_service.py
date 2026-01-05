#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QPushButton, QScrollArea, QFrame, QTextEdit,
                                QSplitter, QApplication)
from PySide6.QtCore import Qt, Signal, QTimer, QSize
from PySide6.QtGui import QFont, QColor, QTextCursor, QTextBlockFormat, QTextCharFormat

from services.preview_service import PreviewWidgetBase, PreviewServiceBase, LoadingWidget, ErrorDisplayWidget
from models.file_node import TreeNode


class MarkdownPreviewWidget(PreviewWidgetBase):
    """Markdown预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._raw_content = ""
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # 工具栏
        self.toolbar = self._create_toolbar()
        self.main_layout.addWidget(self.toolbar)

        # 编辑器/预览分割区域
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_layout.addWidget(self.splitter)

        # 源代码编辑器
        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 11))
        self.editor.setStyleSheet("""
            QTextEdit {
                background-color: #1E1E1E;
                color: #D4D4D4;
                border: none;
                padding: 10px;
            }
        """)
        self.editor.textChanged.connect(self._on_content_changed)
        self.splitter.addWidget(self.editor)

        # 预览区域
        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(True)
        self.preview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.preview_content = QLabel()
        self.preview_content.setFont(QFont("Microsoft YaHei", 10))
        self.preview_content.setStyleSheet("""
            QLabel {
                background-color: white;
                padding: 20px;
            }
        """)
        self.preview_content.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.preview_content.setWordWrap(True)
        self.preview_scroll.setWidget(self.preview_content)
        self.splitter.addWidget(self.preview_scroll)

        # 设置分割比例
        self.splitter.setSizes([400, 400])

        self.loading_widget = LoadingWidget("正在加载Markdown文件...")
        self.main_layout.addWidget(self.loading_widget)
        self.loading_widget.hide()

    def _create_toolbar(self) -> QWidget:
        """创建工具栏"""
        toolbar = QWidget()
        toolbar.setFixedHeight(40)
        toolbar.setStyleSheet("""
            QWidget {
                background-color: #FAFAFA;
                border-bottom: 1px solid #E0E0E0;
            }
        """)

        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(8)

        # 刷新按钮
        refresh_btn = QPushButton("🔄 刷新预览")
        refresh_btn.setFixedSize(100, 30)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078D4;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #106EBE;
            }
        """)
        refresh_btn.clicked.connect(self._refresh_preview)
        layout.addWidget(refresh_btn)

        layout.addStretch()

        # 视图模式切换
        self.view_mode_label = QLabel("视图:")
        self.view_mode_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #666666;
            }
        """)
        layout.addWidget(self.view_mode_label)

        edit_only_btn = QPushButton("仅编辑")
        edit_only_btn.setFixedSize(70, 30)
        edit_only_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #F0F0F0;
            }
        """)
        edit_only_btn.clicked.connect(lambda: self._set_view_mode('edit'))
        layout.addWidget(edit_only_btn)

        split_btn = QPushButton("分屏")
        split_btn.setFixedSize(70, 30)
        split_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #F0F0F0;
            }
        """)
        split_btn.clicked.connect(lambda: self._set_view_mode('split'))
        layout.addWidget(split_btn)

        preview_only_btn = QPushButton("仅预览")
        preview_only_btn.setFixedSize(70, 30)
        preview_only_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #F0F0F0;
            }
        """)
        preview_only_btn.clicked.connect(lambda: self._set_view_mode('preview'))
        layout.addWidget(preview_only_btn)

        return toolbar

    def _setup_connections(self):
        """设置信号连接"""
        pass

    def _on_node_changed(self, node: TreeNode):
        """节点变化处理"""
        if not node or not node.is_file:
            self._show_placeholder()
            return

        ext = os.path.splitext(node.path)[1].lower()

        if ext in ['.md', '.markdown', '.mdown']:
            self._load_markdown(node.path)
        else:
            self._show_error("不支持的文件格式")

    def _load_markdown(self, file_path: str):
        """加载Markdown文件"""
        self.loading_widget.show()
        self.loading_widget.set_message("正在加载Markdown文件...")

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                self._raw_content = f.read()

            self.editor.setPlainText(self._raw_content)
            self._render_markdown(self._raw_content)

        except Exception as e:
            self._show_error(f"无法加载Markdown文件: {str(e)}")

        finally:
            self.loading_widget.hide()

    def _on_content_changed(self):
        """内容变化处理"""
        self._raw_content = self.editor.toPlainText()
        self._render_markdown(self._raw_content)

    def _refresh_preview(self):
        """刷新预览"""
        if self._node:
            self._load_markdown(self._node.path)

    def _set_view_mode(self, mode: str):
        """设置视图模式"""
        if mode == 'edit':
            self.editor.hide()
            self.preview_scroll.hide()
        elif mode == 'split':
            self.editor.show()
            self.preview_scroll.show()
        elif mode == 'preview':
            self.editor.hide()
            self.preview_scroll.show()

    def _render_markdown(self, text: str):
        """渲染Markdown"""
        html = self._convert_markdown_to_html(text)
        self.preview_content.setText(html)
        self.preview_content.setTextFormat(Qt.TextFormat.RichText)

    def _convert_markdown_to_html(self, text: str) -> str:
        """将Markdown转换为HTML"""
        lines = text.split('\n')
        html_lines = []
        in_code_block = False
        in_list = False
        in_ordered_list = False
        list_counter = 1

        for i, line in enumerate(lines):
            stripped = line.strip()

            # 处理代码块
            if stripped.startswith('```'):
                in_code_block = not in_code_block
                if in_code_block:
                    html_lines.append('<pre style="background-color:#1E1E1E;color:#D4D4D4;padding:10px;border-radius:4px;margin:10px 0;font-family:Consolas,monospace;font-size:12px;overflow-x:auto;">')
                else:
                    html_lines.append('</pre>')
                continue

            if in_code_block:
                escaped = self._escape_html(stripped)
                html_lines.append(f'<div>{escaped}</div>')
                continue

            # 处理标题
            if stripped.startswith('#'):
                hash_count = 0
                for char in stripped:
                    if char == '#':
                        hash_count += 1
                    else:
                        break
                if hash_count <= 6:
                    title = stripped[hash_count:].strip()
                    size = 28 - hash_count * 2
                    color = self._get_title_color(hash_count)
                    html_lines.append(f'<h{hash_count} style="color:{color};margin:15px 0 10px 0;font-size:{size}px;">{self._escape_html(title)}</h{hash_count}>')
                    continue

            # 处理粗体
            line = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
            line = re.sub(r'__(.+?)__', r'<strong>\1</strong>', line)

            # 处理斜体
            line = re.sub(r'\*(.+?)\*', r'<em>\1</em>', line)
            line = re.sub(r'_(.+?)_', r'<em>\1</em>', line)

            # 处理删除线
            line = re.sub(r'~~(.+?)~~', r'<del>\1</del>', line)

            # 处理行内代码
            line = re.sub(r'`(.+?)`', r'<code style="background-color:#F0F0F0;color:#D63384;padding:2px 6px;border-radius:3px;font-family:Consolas,monospace;font-size:12px;">\1</code>', line)

            # 处理链接
            line = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2" style="color:#0078D4;text-decoration:none;">\1</a>', line)

            # 处理图片
            line = re.sub(r'!\[(.+?)\]\((.+?)\)', r'<img src="\2" alt="\1" style="max-width:100%;border-radius:4px;margin:10px 0;">', line)

            # 处理无序列表
            if stripped.startswith('- ') or stripped.startswith('* '):
                if not in_list:
                    in_list = True
                    html_lines.append('<ul style="margin:10px 0;padding-left:30px;">')
                item = stripped[2:]
                html_lines.append(f'<li style="margin:5px 0;">{item}</li>')
                continue
            elif in_list:
                in_list = False
                html_lines.append('</ul>')

            # 处理有序列表
            match = re.match(r'^\d+\.\s', stripped)
            if match:
                if not in_ordered_list:
                    in_ordered_list = True
                    html_lines.append('<ol style="margin:10px 0;padding-left:30px;">')
                item = stripped[match.end():]
                html_lines.append(f'<li style="margin:5px 0;">{item}</li>')
                continue
            elif in_ordered_list:
                in_ordered_list = False
                html_lines.append('</ol>')

            # 处理引用
            if stripped.startswith('>'):
                content = stripped[1:].strip()
                html_lines.append(f'<blockquote style="border-left:4px solid #0078D4;margin:10px 0;padding:10px 20px;color:#666666;background-color:#F5F5F5;">{content}</blockquote>')
                continue

            # 处理分割线
            if stripped.startswith('---') or stripped.startswith('***'):
                html_lines.append('<hr style="border:none;border-top:1px solid #E0E0E0;margin:20px 0;">')
                continue

            # 处理水平线
            if stripped.startswith('---') or stripped.startswith('***'):
                html_lines.append('<hr style="border:none;border-top:1px solid #E0E0E0;margin:15px 0;">')
                continue

            # 普通段落
            if stripped:
                html_lines.append(f'<p style="margin:10px 0;line-height:1.6;">{line}</p>')

        # 关闭未闭合的列表
        if in_list:
            html_lines.append('</ul>')
        if in_ordered_list:
            html_lines.append('</ol>')

        return '\n'.join(html_lines)

    def _escape_html(self, text: str) -> str:
        """转义HTML特殊字符"""
        replacements = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    def _get_title_color(self, level: int) -> str:
        """获取标题颜色"""
        colors = {
            1: '#D32F2F',
            2: '#E64A19',
            3: '#F57C00',
            4: '#FFA000',
            5: '#AFB42B',
            6: '#689F38'
        }
        return colors.get(level, '#333333')

    def _on_zoom_changed(self, factor: float):
        """缩放变化处理"""
        base_size = 10
        new_size = base_size * factor
        self.preview_content.setFont(QFont("Microsoft YaHei", new_size))

    def _show_error(self, message: str):
        """显示错误"""
        self.editor.clear()
        self.preview_content.clear()

        error_widget = ErrorDisplayWidget(message)
        self.main_layout.addWidget(error_widget)

    def _show_placeholder(self):
        """显示占位符"""
        self.editor.clear()
        self.preview_content.clear()

        placeholder = QLabel("请选择一个Markdown文件进行预览")
        placeholder.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #999999;
                qproperty-alignment: AlignCenter;
            }
        """)
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setMinimumSize(200, 300)
        self.main_layout.addWidget(placeholder)

    def is_editable(self) -> bool:
        """Markdown可编辑"""
        return True

    def get_content(self) -> str:
        """获取内容"""
        return self._raw_content

    def set_content(self, content: str):
        """设置内容"""
        self._raw_content = content
        self.editor.setPlainText(content)
        self._render_markdown(content)

    def clear_content(self):
        """清空内容"""
        self._raw_content = ""
        self.editor.clear()
        self.preview_content.clear()


class MarkdownPreviewService(PreviewServiceBase):
    """Markdown预览服务"""

    def __init__(self):
        super().__init__()
        self._supported_extensions = ['.md', '.markdown', '.mdown']

    def can_preview(self, node: TreeNode) -> bool:
        """检查是否可以预览"""
        if not node or not node.is_file:
            return False
        ext = os.path.splitext(node.path)[1].lower()
        return ext in self._supported_extensions

    def create_preview_widget(self, node: TreeNode, zoom_factor: float = 1.0) -> Optional[PreviewWidgetBase]:
        """创建预览控件"""
        widget = MarkdownPreviewWidget()
        widget.set_zoom_factor(zoom_factor)
        widget.set_node(node)
        return widget

    def get_supported_extensions(self) -> List[str]:
        """获取支持的文件扩展名"""
        return self._supported_extensions

    def get_service_name(self) -> str:
        """获取服务名称"""
        return "Markdown预览服务"

    def get_preview_priority(self) -> int:
        """获取预览优先级"""
        return 40  # Markdown优先级
