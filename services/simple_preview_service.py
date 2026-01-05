#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QFrame
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QPixmap, QImage
from models.file_node import TreeNode


class SimplePreviewWidget(QWidget):
    """简单预览控件 - 用于非Office文件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._node = None
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.content_widget = QWidget()
        self.content_widget.setStyleSheet("""
            QWidget {
                background-color: #2d2d2d;
            }
        """)
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)
        self.content_layout.addStretch()

        self.layout.addWidget(self.content_widget)

    def set_node(self, node: TreeNode):
        """设置节点"""
        self._node = node

    def load_file(self, file_path: str) -> bool:
        """加载文件 - 子类重写"""
        return False

    def clear_content(self):
        """清空内容"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.content_layout.addStretch()

    def close(self):
        """关闭"""
        self.clear_content()


class ImageSimplePreviewWidget(SimplePreviewWidget):
    """图片简单预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None

    def load_file(self, file_path: str) -> bool:
        """加载图片"""
        self.clear_content()

        try:
            pixmap = QPixmap(file_path)
            if pixmap.isNull():
                self._show_error("无法加载图片")
                return False

            self._pixmap = pixmap

            # 适应窗口显示
            label = QLabel()
            scaled_pixmap = pixmap.scaled(
                self.content_widget.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            label.setPixmap(scaled_pixmap)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            self.content_layout.addWidget(label)
            return True

        except Exception as e:
            self._show_error(f"加载失败: {str(e)}")
            return False

    def _show_error(self, message: str):
        """显示错误"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.content_layout.addStretch()

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(label)


class PDFSimplePreviewWidget(SimplePreviewWidget):
    """PDF简单预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)

    def load_file(self, file_path: str) -> bool:
        """加载PDF"""
        self.clear_content()

        try:
            from PySide6.QtPdf import QPdfDocument
            from PySide6.QtPdfWidgets import QPdfView

            doc = QPdfDocument()
            doc.load(file_path)

            if doc.pageCount() == 0:
                self._show_error("PDF文件为空或无法读取")
                return False

            view = QPdfView()
            view.setDocument(doc)
            view.setZoomMode(QPdfView.ZoomMode.FitToWidth)

            self.content_layout.addWidget(view)
            return True

        except ImportError:
            self._show_error("PDF预览不可用")
            return False
        except Exception as e:
            self._show_error(f"加载失败: {str(e)}")
            return False

    def _show_error(self, message: str):
        """显示错误"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.content_layout.addStretch()

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(label)


class MarkdownSimplePreviewWidget(SimplePreviewWidget):
    """Markdown简单预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)

    def load_file(self, file_path: str) -> bool:
        """加载Markdown"""
        self.clear_content()

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            preview = self._render_markdown(content)

            scroll = QLabel()
            scroll.setText(preview)
            scroll.setTextFormat(Qt.TextFormat.RichText)
            scroll.setWordWrap(True)
            scroll.setAlignment(Qt.AlignmentFlag.AlignTop)
            scroll.setStyleSheet("""
                QLabel {
                    background-color: white;
                    color: #333333;
                    padding: 20px;
                    font-size: 12px;
                }
            """)

            self.content_layout.addWidget(scroll)
            return True

        except Exception as e:
            self._show_error(f"加载失败: {str(e)}")
            return False

    def _render_markdown(self, text: str) -> str:
        """渲染Markdown"""
        lines = text.split('\n')
        html_lines = []

        for line in lines:
            stripped = line.strip()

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
                    html_lines.append(f'<h{hash_count} style="color:#333;margin:10px 0;font-size:{size}px;">{title}</h{hash_count}>')
                    continue

            if stripped.startswith('```'):
                continue

            if stripped.startswith('- ') or stripped.startswith('* '):
                html_lines.append(f'<li style="margin:5px 0;">{stripped[2:]}</li>')
                continue

            match = re.match(r'^\d+\.\s', stripped)
            if match:
                html_lines.append(f'<li style="margin:5px 0;">{stripped[match.end():]}</li>')
                continue

            if stripped.startswith('>'):
                html_lines.append(f'<blockquote style="border-left:3px solid #0078D4;margin:10px 0;padding:5px 15px;color:#666;">{stripped[1:].strip()}</blockquote>')
                continue

            if stripped.startswith('---'):
                html_lines.append('<hr style="border:none;border-top:1px solid #ddd;margin:15px 0;">')
                continue

            if stripped:
                escaped = self._escape_html(stripped)
                escaped = re.sub(r'`([^`]+)`', r'<code style="background:#f0f0f0;padding:2px 4px;border-radius:3px;">\1</code>', escaped)
                escaped = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', escaped)
                escaped = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', escaped)
                escaped = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2" style="color:#0078D4;">\1</a>', escaped)
                html_lines.append(f'<p style="margin:8px 0;line-height:1.6;">{escaped}</p>')

        return '\n'.join(html_lines)

    def _escape_html(self, text: str) -> str:
        """转义HTML"""
        replacements = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    def _show_error(self, message: str):
        """显示错误"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.content_layout.addStretch()

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(label)


class CodeSimplePreviewWidget(SimplePreviewWidget):
    """代码简单预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)

    def load_file(self, file_path: str) -> bool:
        """加载代码"""
        self.clear_content()

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # 显示代码
            label = QLabel()
            escaped = self._escape_html(content)
            label.setText(f'<pre style="background:#1E1E1E;color:#D4D4D4;padding:15px;font-family:Consolas,monospace;font-size:11px;margin:0;white-space:pre-wrap;">{escaped}</pre>')
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setAlignment(Qt.AlignmentFlag.AlignTop)

            self.content_layout.addWidget(label)
            return True

        except Exception as e:
            self._show_error(f"加载失败: {str(e)}")
            return False

    def _escape_html(self, text: str) -> str:
        """转义HTML"""
        replacements = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    def _show_error(self, message: str):
        """显示错误"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.content_layout.addStretch()

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(label)


class TextSimplePreviewWidget(SimplePreviewWidget):
    """文本简单预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)

    def load_file(self, file_path: str) -> bool:
        """加载文本"""
        self.clear_content()

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # 限制显示内容大小
            max_size = 50000
            if len(content) > max_size:
                content = content[:max_size] + '\n\n... (内容已截断)'

            label = QLabel()
            escaped = self._escape_html(content)
            label.setText(f'<pre style="background:#1E1E1E;color:#D4D4D4;padding:15px;font-family:Consolas,monospace;font-size:11px;margin:0;white-space:pre-wrap;">{escaped}</pre>')
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setAlignment(Qt.AlignmentFlag.AlignTop)

            self.content_layout.addWidget(label)
            return True

        except Exception as e:
            self._show_error(f"加载失败: {str(e)}")
            return False

    def _escape_html(self, text: str) -> str:
        """转义HTML"""
        replacements = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    def _show_error(self, message: str):
        """显示错误"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.content_layout.addStretch()

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 14px;
                qproperty-alignment: AlignCenter;
            }
        """)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(label)


class UnifiedPreviewManager:
    """统一预览管理器"""

    def __init__(self):
        self._native_preview = None
        self._current_widget = None

    def create_preview_widget(self, file_path: str) -> Optional[QWidget]:
        """创建预览控件"""
        ext = os.path.splitext(file_path)[1].lower()

        if ext in ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']:
            self._current_widget = NativePreviewWidget()
        elif ext in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.ico']:
            self._current_widget = ImageSimplePreviewWidget()
        elif ext == '.pdf':
            self._current_widget = PDFSimplePreviewWidget()
        elif ext in ['.md', '.markdown']:
            self._current_widget = MarkdownSimplePreviewWidget()
        elif self._is_code_file(ext):
            self._current_widget = CodeSimplePreviewWidget()
        elif ext in ['.txt', '.log', '.csv', '.json', '.xml', '.yaml', '.yml']:
            self._current_widget = TextSimplePreviewWidget()
        else:
            self._current_widget = TextSimplePreviewWidget()

        return self._current_widget

    def _is_code_file(self, ext: str) -> bool:
        """是否为代码文件"""
        code_extensions = [
            '.py', '.pyw', '.js', '.ts', '.jsx', '.tsx', '.java', '.c', '.cpp',
            '.h', '.hpp', '.cs', '.go', '.rs', '.php', '.rb', '.swift', '.kt',
            '.m', '.mm', '.lua', '.pl', '.pm', '.sh', '.bat', '.ps1', '.sql'
        ]
        return ext in code_extensions

    def close_preview(self):
        """关闭预览"""
        if self._current_widget:
            self._current_widget.close()
            self._current_widget = None
