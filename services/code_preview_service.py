#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
from typing import Optional, List, Dict, Any, Set
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QPushButton, QScrollArea, QFrame, QTextEdit,
                                QComboBox, QApplication, QPlainTextEdit)
from PySide6.QtCore import Qt, Signal, QTimer, QSize, QRect
from PySide6.QtGui import (QFont, QColor, QTextCursor, QTextCharFormat, 
                            QTextBlockFormat, QSyntaxHighlighter,
                            QFontDatabase)

from services.preview_service import PreviewWidgetBase, PreviewServiceBase, LoadingWidget, ErrorDisplayWidget
from models.file_node import TreeNode


class SyntaxHighlighter(QSyntaxHighlighter):
    """语法高亮器"""

    LANGUAGES = {
        'python': {
            'extensions': ['.py', '.pyw', '.pyx'],
            'keywords': ['def', 'class', 'if', 'elif', 'else', 'for', 'while', 'try', 'except', 
                        'finally', 'with', 'as', 'import', 'from', 'return', 'yield', 'raise',
                        'pass', 'break', 'continue', 'and', 'or', 'not', 'in', 'is', 'None',
                        'True', 'False', 'async', 'await', 'lambda', 'global', 'nonlocal'],
            'types': ['int', 'float', 'str', 'bool', 'list', 'dict', 'tuple', 'set', 'bytes',
                     'object', 'type', 'Exception', 'ValueError', 'KeyError', 'IndexError'],
            'decorator': ['@']
        },
        'javascript': {
            'extensions': ['.js', '.jsx', '.mjs', '.cjs'],
            'keywords': ['function', 'const', 'let', 'var', 'if', 'else', 'for', 'while', 'do',
                        'switch', 'case', 'break', 'continue', 'return', 'try', 'catch', 'finally',
                        'throw', 'new', 'this', 'class', 'extends', 'import', 'export', 'default',
                        'async', 'await', 'yield', 'true', 'false', 'null', 'undefined', 'typeof'],
            'types': ['string', 'number', 'boolean', 'object', 'array', 'function', 'symbol', 'bigint'],
            'decorator': ['@']
        },
        'java': {
            'extensions': ['.java'],
            'keywords': ['public', 'private', 'protected', 'static', 'final', 'abstract', 'class',
                        'interface', 'extends', 'implements', 'new', 'return', 'if', 'else', 'for',
                        'while', 'do', 'switch', 'case', 'break', 'continue', 'try', 'catch', 'finally',
                        'throw', 'throws', 'void', 'int', 'long', 'double', 'float', 'boolean',
                        'char', 'byte', 'short', 'true', 'false', 'null', 'package', 'import'],
            'types': ['String', 'Integer', 'Long', 'Double', 'Float', 'Boolean', 'Character', 'Byte',
                     'Short', 'IntStream', 'List', 'ArrayList', 'HashMap', 'Map', 'Set', 'Object'],
            'decorator': ['@']
        },
        'cpp': {
            'extensions': ['.cpp', '.cxx', '.cc', '.hpp', '.hxx', '.h'],
            'keywords': ['int', 'long', 'double', 'float', 'char', 'void', 'bool', 'true', 'false',
                        'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'break', 'continue',
                        'return', 'class', 'struct', 'public', 'private', 'protected', 'virtual',
                        'override', 'static', 'const', 'constexpr', 'new', 'delete', 'this',
                        'namespace', 'using', 'template', 'typename', 'try', 'catch', 'throw',
                        'include', 'define', 'ifdef', 'ifndef', 'endif'],
 'types': ['string', 'vector', 'map', 'set', 'list', 'queue', 'stack', 'pair', 'unique_ptr', 'shared_ptr'],
            'decorator': []
        },
        'csharp': {
            'extensions': ['.cs'],
            'keywords': ['public', 'private', 'protected', 'static', 'readonly', 'const', 'class',
                        'struct', 'interface', 'enum', 'new', 'return', 'if', 'else', 'for', 'foreach',
                        'while', 'do', 'switch', 'case', 'break', 'continue', 'try', 'catch', 'finally',
                        'throw', 'using', 'namespace', 'void', 'int', 'long', 'double', 'float',
                        'bool', 'char', 'string', 'object', 'var', 'async', 'await', 'true', 'false', 'null'],
            'types': ['String', 'Int32', 'Int64', 'Double', 'Boolean', 'Char', 'Object', 'List', 'Dictionary'],
            'decorator': ['@']
        },
        'html': {
            'extensions': ['.html', '.htm'],
            'keywords': [],
            'types': [],
            'decorator': []
        },
        'css': {
            'extensions': ['.css', '.scss', '.sass', '.less'],
            'keywords': [],
            'types': [],
            'decorator': []
        },
        'sql': {
            'extensions': ['.sql'],
            'keywords': ['SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'NOT', 'INKE', 'BETWEEN',
                        '', 'LIJOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'ON', 'GROUP BY', 'HAVING',
                        'ORDER BY', 'ASC', 'DESC', 'LIMIT', 'OFFSET', 'INSERT', 'INTO', 'VALUES',
                        'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'DROP', 'ALTER', 'INDEX',
                        'DATABASE', 'VIEW', 'TRIGGER', 'PROCEDURE', 'FUNCTION', 'BEGIN', 'END',
                        'IF', 'ELSE', 'CASE', 'WHEN', 'THEN', 'NULL', 'IS', 'AS', 'DISTINCT'],
            'types': [],
            'decorator': []
        },
        'go': {
            'extensions': ['.go'],
            'keywords': ['package', 'import', 'func', 'return', 'var', 'const', 'type', 'struct',
                        'interface', 'map', 'chan', 'if', 'else', 'for', 'range', 'switch', 'case',
                        'break', 'continue', 'goto', 'fallthrough', 'defer', 'go', 'select',
                        'nil', 'true', 'false', 'make', 'new', 'len', 'cap', 'append', 'copy'],
            'types': ['string', 'int', 'int8', 'int16', 'int32', 'int64', 'uint', 'uint8', 
                     'uint16', 'uint32', 'uint64', 'float32', 'float64', 'bool', 'byte', 'rune', 'error'],
            'decorator': []
        },
        'rust': {
            'extensions': ['.rs'],
            'keywords': ['fn', 'let', 'mut', 'const', 'static', 'if', 'else', 'match', 'for',
                        'while', 'loop', 'break', 'continue', 'return', 'struct', 'enum', 'impl',
                        'trait', 'type', 'where', 'use', 'mod', 'pub', 'crate', 'self', 'super',
                        'true', 'false', 'Some', 'None', 'Ok', 'Err', 'async', 'await', 'move'],
            'types': ['String', 'Vec', 'Option', 'Result', 'HashMap', 'HashSet', 'Box', 'Rc', 'Arc'],
            'decorator': []
        },
        'php': {
            'extensions': ['.php', '.phtml'],
            'keywords': ['function', 'return', 'if', 'elseif', 'else', 'for', 'foreach', 'while',
                        'do', 'switch', 'case', 'break', 'continue', 'class', 'interface', 'trait',
                        'extends', 'implements', 'new', 'this', 'self', 'parent', 'public', 'private',
                        'protected', 'static', 'final', 'abstract', 'echo', 'print', 'var', 'let',
                        'const', 'array', 'list', 'unset', 'isset', 'empty', 'include', 'require',
                        'namespace', 'use', 'try', 'catch', 'throw', 'finally', 'true', 'false', 'null'],
            'types': ['string', 'int', 'float', 'bool', 'array', 'object', 'resource', 'mixed'],
            'decorator': ['@']
        },
        'ruby': {
            'extensions': ['.rb', '.erb'],
            'keywords': ['def', 'class', 'module', 'if', 'elsif', 'else', 'unless', 'end',
                        'for', 'while', 'until', 'begin', 'rescue', 'ensure', 'retry', 'return',
                        'yield', 'super', 'self', 'nil', 'true', 'false', 'and', 'or', 'not',
                        'do', 'begin', 'case', 'when', 'then', 'break', 'next', 'redo'],
            'types': ['String', 'Integer', 'Float', 'Array', 'Hash', 'Symbol', 'TrueClass', 'FalseClass'],
            'decorator': []
        },
        'swift': {
            'extensions': ['.swift'],
            'keywords': ['func', 'var', 'let', 'if', 'else', 'guard', 'switch', 'case', 'for',
                        'while', 'repeat', 'break', 'continue', 'return', 'class', 'struct',
                        'enum', 'protocol', 'extension', 'import', 'public', 'private', 'internal',
                        'open', 'static', 'final', 'override', 'init', 'deinit', 'subscript',
                        'typealias', 'associatedtype', 'where', 'in', 'is', 'as', 'nil',
                        'true', 'false', 'self', 'Self', 'super'],
            'types': ['String', 'Int', 'Double', 'Float', 'Bool', 'Character', 'Array', 'Dictionary'],
            'decorator': ['@']
        },
        'kotlin': {
            'extensions': ['.kt', '.kts'],
            'keywords': ['fun', 'val', 'var', 'if', 'else', 'when', 'for', 'while', 'do',
                        'return', 'break', 'continue', 'class', 'object', 'interface', 'data',
                        'sealed', 'enum', 'annotation', 'companion', 'open', 'abstract',
                        'final', 'override', 'private', 'protected', 'public', 'internal',
                        'constructor', 'init', 'this', 'super', 'null', 'true', 'false',
                        'is', 'as', 'in', 'out', 'by', 'where', 'suspend', 'inline'],
            'types': ['String', 'Int', 'Long', 'Short', 'Byte', 'Float', 'Double', 'Boolean',
                     'Char', 'Unit', 'Nothing', 'Any', 'List', 'Map', 'Set', 'Array'],
            'decorator': ['@']
        },
        'typescript': {
            'extensions': ['.ts', '.tsx'],
            'keywords': ['function', 'const', 'let', 'var', 'if', 'else', 'for', 'while', 'do',
                        'switch', 'case', 'break', 'continue', 'return', 'try', 'catch', 'finally',
                        'throw', 'new', 'this', 'class', 'extends', 'import', 'export', 'default',
                        'async', 'await', 'yield', 'true', 'false', 'null', 'undefined', 'typeof',
                        'interface', 'type', 'enum', 'namespace', 'module', 'declare'],
            'types': ['string', 'number', 'boolean', 'object', 'array', 'function', 'symbol', 'void',
                     'null', 'undefined', 'never', 'any', 'unknown', 'Promise', 'React'],
            'decorator': ['@']
        },
        'xml': {
            'extensions': ['.xml', '.xsl', '.xslt'],
            'keywords': [],
            'types': [],
            'decorator': []
        },
        'json': {
            'extensions': ['.json'],
            'keywords': ['true', 'false', 'null'],
            'types': [],
            'decorator': []
        },
        'yaml': {
            'extensions': ['.yaml', '.yml'],
            'keywords': ['true', 'false', 'yes', 'no', 'on', 'off', 'null'],
            'types': [],
            'decorator': []
        },
        'shell': {
            'extensions': ['.sh', '.bash', '.zsh', '.fish'],
            'keywords': ['if', 'then', 'else', 'elif', 'fi', 'case', 'esac', 'for', 'while',
                        'until', 'do', 'done', 'in', 'function', 'local', 'export', 'unset',
                        'readonly', 'shift', 'source', 'alias', 'echo', 'printf', 'read'],
            'types': [],
            'decorator': []
        },
        'powershell': {
            'extensions': ['.ps1', '.psm1', '.psd1'],
            'keywords': ['if', 'else', 'elseif', 'switch', 'for', 'foreach', 'while', 'do',
                        'until', 'return', 'break', 'continue', 'function', 'filter', 'param',
                        'begin', 'process', 'end', 'class', 'enum', 'try', 'catch', 'finally',
                        'throw', 'trap', 'using', 'namespace', 'module', 'import', 'export'],
            'types': ['String', 'Int', 'Long', 'Double', 'Boolean', 'Object', 'Array', 'Hashtable'],
            'decorator': []
        }
    }

    def __init__(self, parent=None, language: str = 'python'):
        super().__init__(parent)
        self.language = language
        self._setup_formats()

    def _setup_formats(self):
        """设置高亮格式"""
        # 关键词格式
        self.keyword_format = QTextCharFormat()
        self.keyword_format.setForeground(QColor("#569CD6"))
        self.keyword_format.setFontWeight(QFont.Weight.Bold)

        # 类型格式
        self.type_format = QTextCharFormat()
        self.type_format.setForeground(QColor("#4EC9B0"))

        # 字符串格式
        self.string_format = QTextCharFormat()
        self.string_format.setForeground(QColor("#CE9178"))

        # 注释格式
        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor("#6A9955"))
        self.comment_format.setFontItalic(True)

        # 数字格式
        self.number_format = QTextCharFormat()
        self.number_format.setForeground(QColor("#B5CEA8"))

        # 函数格式
        self.function_format = QTextCharFormat()
        self.function_format.setForeground(QColor("#DCDCAA"))

        # 装饰器格式
        self.decorator_format = QTextCharFormat()
        self.decorator_format.setForeground(QColor("#C586C0"))

        # HTML/CSS标签格式
        self.tag_format = QTextCharFormat()
        self.tag_format.setForeground(QColor("#569CD6"))

        # HTML属性格式
        self.attribute_format = QTextCharFormat()
        self.attribute_format.setForeground(QColor("#9CDCFE"))

    def highlightBlock(self, text):
        """高亮文本块"""
        if not text.isValid():
            return

        self._highlight_keywords(text)
        self._highlight_strings(text)
        self._highlight_comments(text)
        self._highlight_numbers(text)

    def _highlight_keywords(self, text):
        """高亮关键词"""
        lang_config = self.LANGUAGES.get(self.language, {})
        keywords = lang_config.get('keywords', [])
        types = lang_config.get('types', [])
        decorators = lang_config.get('decorator', [])

        # 高亮关键词
        for keyword in keywords:
            self._apply_format(text, rf'\b{keyword}\b', self.keyword_format)

        # 高亮类型
        for type_name in types:
            self._apply_format(text, rf'\b{type_name}\b', self.type_format)

    def _highlight_strings(self, text):
        """高亮字符串"""
        if self.language in ['python', 'javascript', 'typescript', 'java', 'cpp', 'csharp', 'go', 'rust', 'php', 'ruby', 'swift', 'kotlin']:
            self._apply_format(text, r'\"\"\"[\s\S]*?\"\"\"', self.string_format)
            self._apply_format(text, r'\'\'\'[\s\S]*?\'\'\'', self.string_format)
            self._apply_format(text, r'\"[^\"\\]*(\\.[^\"\\]*)*\"', self.string_format)
            self._apply_format(text, r"\'[^\'\\]*(\\.[^\'\\]*)*\'", self.string_format)
            self._apply_format(text, r'`[^`]*`', self.string_format)

        elif self.language in ['html', 'xml', 'css']:
            self._apply_format(text, r'\"[^\"]*\"', self.string_format)
            self._apply_format(text, r"\'[^\']*\'", self.string_format)

    def _highlight_comments(self, text):
        """高亮注释"""
        if self.language in ['python', '#']:
            self._apply_format(text, r'#.*$', self.comment_format)

        elif self.language in ['javascript', 'typescript', 'java', 'cpp', 'csharp', 'go', 'rust', 'php', 'swift', 'kotlin', 'shell', 'powershell']:
            self._apply_format(text, r'//.*$', self.comment_format)
            self._apply_format(text, r'/\*[\s\S]*?\*/', self.comment_format)

        elif self.language in ['html', 'xml']:
            self._apply_format(text, r'<!--[\s\S]*?-->', self.comment_format)

        elif self.language == 'sql':
            self._apply_format(text, r'--.*$', self.comment_format)
            self._apply_format(text, r'/\*[\s\S]*?\*/', self.comment_format)

        elif self.language == 'ruby':
            self._apply_format(text, r'#.*$', self.comment_format)
            self._apply_format(text, r'=begin[\s\S]*?=end', self.comment_format)

    def _highlight_numbers(self, text):
        """高亮数字"""
        self._apply_format(text, r'\b\d+(\.\d+)?\b', self.number_format)
        self._apply_format(text, r'\b0x[0-9A-Fa-f]+\b', self.number_format)
        self._apply_format(text, r'\b0b[01]+\b', self.number_format)

    def _apply_format(self, text, pattern: str, fmt: QTextCharFormat):
        """应用格式"""
        try:
            expression = re.compile(pattern)
            for match in expression.finditer(text.text()):
                self.setFormat(match.start(), match.end() - match.start(), fmt)
        except re.error:
            pass


class CodeEditor(QPlainTextEdit):
    """代码编辑器"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        self.setFont(QFont("Consolas", 11))
        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1E1E1E;
                color: #D4D4D4;
                border: none;
                padding: 10px;
                padding-left: 50px;
            }
        """)
        self._update_line_number_area_width()

    def line_number_area_width(self):
        """获取行号区域宽度"""
        digits = len(str(self.blockCount()))
        return 10 + self.fontMetrics().horizontalAdvance('9') * digits

    def _update_line_number_area_width(self):
        """更新行号区域宽度"""
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_line_number_area(self, rect, dy):
        """更新行号区域"""
        if dy:
            self._line_number_area.scroll(0, dy)
        else:
            self._line_number_area.update(0, rect.y(), self._line_number_area.width(), rect.height())

        if rect.contains(self.viewport().rect()):
            self._update_line_number_area_width()

    def resizeEvent(self, event):
        """重写调整大小事件"""
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def _highlight_current_line(self):
        """高亮当前行"""
        extra_selections = []

        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            line_color = QColor(40, 40, 40)
            selection.format.setBackground(line_color)
            selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            extra_selections.append(selection)

        self.setExtraSelections(extra_selections)


class LineNumberArea(QWidget):
    """行号区域"""

    def __init__(self, editor: CodeEditor):
        super().__init__(editor)
        self._editor = editor

    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(30, 30, 30))

        block = self._editor.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self._editor.blockBoundingGeometry(block).translated(self._editor.contentOffset()).top()
        bottom = top + self._editor.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible():
                number = str(block_number + 1)
                painter.setPen(QColor(100, 100, 100))
                painter.setFont(QFont("Consolas", 10))
                painter.drawText(0, int(top), self.width() - 5, self._editor.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight, number)

            block = block.next()
            top = bottom
            bottom = top + self._editor.blockBoundingRect(block).height()
            block_number += 1


class CodePreviewWidget(PreviewWidgetBase):
    """代码预览控件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._raw_content = ""
        self._language = "python"
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # 工具栏
        self.toolbar = self._create_toolbar()
        self.main_layout.addWidget(self.toolbar)

        # 代码编辑器
        self.editor = CodeEditor()
        self.editor.textChanged.connect(self._on_content_changed)
        self.main_layout.addWidget(self.editor)

        self.loading_widget = LoadingWidget("正在加载代码文件...")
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

        # 语言选择
        language_label = QLabel("语言:")
        language_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #666666;
            }
        """)
        layout.addWidget(language_label)

        self.language_combo = QComboBox()
        self.language_combo.addItems(sorted(SyntaxHighlighter.LANGUAGES.keys()))
        self.language_combo.setFixedWidth(120)
        self.language_combo.setStyleSheet("""
            QComboBox {
                padding: 5px;
                border: 1px solid #D0D0D0;
                border-radius: 4px;
                background-color: white;
            }
        """)
        self.language_combo.currentTextChanged.connect(self._on_language_changed)
        layout.addWidget(self.language_combo)

        layout.addStretch()

        # 文件信息
        self.file_info_label = QLabel()
        self.file_info_label.setStyleSheet("""
            QLabel {
                font-size: 11px;
                color: #999999;
            }
        """)
        layout.addWidget(self.file_info_label)

        return toolbar

    def _setup_connections(self):
        """设置信号连接"""
        pass

    def _detect_language(self, file_path: str) -> str:
        """检测语言"""
        ext = os.path.splitext(file_path)[1].lower()

        for lang, config in SyntaxHighlighter.LANGUAGES.items():
            if ext in config.get('extensions', []):
                return lang

        return 'python'

    def _on_node_changed(self, node: TreeNode):
        """节点变化处理"""
        if not node or not node.is_file:
            self._show_placeholder()
            return

        ext = os.path.splitext(node.path)[1].lower()

        # 检测语言
        self._language = self._detect_language(node.path)
        self.language_combo.setCurrentText(self._language)

        # 设置语法高亮
        self._setup_syntax_highlighter(self._language)

        self._load_code(node.path)

    def _setup_syntax_highlighter(self, language: str):
        """设置语法高亮器"""
        self._highlighter = SyntaxHighlighter(self.editor.document(), language)

    def _load_code(self, file_path: str):
        """加载代码文件"""
        self.loading_widget.show()
        self.loading_widget.set_message("正在加载代码文件...")

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                self._raw_content = f.read()

            self.editor.setPlainText(self._raw_content)

            # 显示文件信息
            file_size = os.path.getsize(file_path)
            line_count = self.editor.blockCount()
            self.file_info_label.setText(f"{line_count} 行  |  {self._format_size(file_size)}")

        except Exception as e:
            self._show_error(f"无法加载代码文件: {str(e)}")

        finally:
            self.loading_widget.hide()

    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def _on_content_changed(self):
        """内容变化处理"""
        self._raw_content = self.editor.toPlainText()

    def _on_language_changed(self, language: str):
        """语言变化处理"""
        self._language = language
        self._setup_syntax_highlighter(language)
        self.editor.repaint()

    def _on_zoom_changed(self, factor: float):
        """缩放变化处理"""
        base_size = 11
        new_size = base_size * factor
        self.editor.setFont(QFont("Consolas", new_size))

    def _show_error(self, message: str):
        """显示错误"""
        self.editor.clear()

        error_widget = ErrorDisplayWidget(message)
        self.main_layout.addWidget(error_widget)

    def _show_placeholder(self):
        """显示占位符"""
        self.editor.clear()

        placeholder = QLabel("请选择一个代码文件进行预览")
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
        """代码可编辑"""
        return True

    def get_content(self) -> str:
        """获取内容"""
        return self._raw_content

    def set_content(self, content: str):
        """设置内容"""
        self._raw_content = content
        self.editor.setPlainText(content)

    def clear_content(self):
        """清空内容"""
        self._raw_content = ""
        self.editor.clear()

    def get_line_count(self) -> int:
        """获取行数"""
        return self.editor.blockCount()

    def get_language(self) -> str:
        """获取当前语言"""
        return self._language


class CodePreviewService(PreviewServiceBase):
    """代码预览服务"""

    def __init__(self):
        super().__init__()
        self._supported_extensions = self._get_all_extensions()

    def _get_all_extensions(self) -> List[str]:
        """获取所有支持的扩展名"""
        extensions = []
        for lang, config in SyntaxHighlighter.LANGUAGES.items():
            extensions.extend(config.get('extensions', []))
        return list(set(extensions))

    def can_preview(self, node: TreeNode) -> bool:
        """检查是否可以预览"""
        if not node or not node.is_file:
            return False
        ext = os.path.splitext(node.path)[1].lower()
        return ext in self._supported_extensions

    def create_preview_widget(self, node: TreeNode, zoom_factor: float = 1.0) -> Optional[PreviewWidgetBase]:
        """创建预览控件"""
        widget = CodePreviewWidget()
        widget.set_zoom_factor(zoom_factor)
        widget.set_node(node)
        return widget

    def get_supported_extensions(self) -> List[str]:
        """获取支持的文件扩展名"""
        return self._supported_extensions

    def get_service_name(self) -> str:
        """获取服务名称"""
        return "代码预览服务"

    def get_preview_priority(self) -> int:
        """获取预览优先级"""
        return 50  # 代码优先级最低

    def get_supported_languages(self) -> List[str]:
        """获取支持的语言列表"""
        return list(SyntaxHighlighter.LANGUAGES.keys())
