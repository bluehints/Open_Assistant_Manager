#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QFrame
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QIcon, QPixmap, QImage
from models.file_node import TreeNode


class PreviewWidgetBase(QWidget):
    """预览控件基类，提供通用功能"""

    content_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._node = None
        self._zoom_factor = 1.0
        self._setup_ui()
        self._setup_connections()

    def _setup_ui(self):
        """设置基础UI"""
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(10)
        self.setLayout(self.layout)

    def _setup_connections(self):
        """设置信号连接 - 子类重写"""
        pass

    def set_node(self, node: TreeNode):
        """设置当前节点"""
        self._node = node
        self._on_node_changed(node)

    def get_node(self) -> Optional[TreeNode]:
        """获取当前节点"""
        return self._node

    @abstractmethod
    def _on_node_changed(self, node: TreeNode):
        """节点变化处理 - 子类必须实现"""
        pass

    def set_zoom_factor(self, factor: float):
        """设置缩放因子"""
        self._zoom_factor = max(0.1, min(3.0, factor))
        self._on_zoom_changed(self._zoom_factor)

    def get_zoom_factor(self) -> float:
        """获取缩放因子"""
        return self._zoom_factor

    @abstractmethod
    def _on_zoom_changed(self, factor: float):
        """缩放变化处理 - 子类必须实现"""
        pass

    def get_content(self) -> Optional[str]:
        """获取内容 - 子类重写"""
        return None

    def set_content(self, content: str):
        """设置内容 - 子类重写"""
        pass

    def is_editable(self) -> bool:
        """是否可编辑 - 默认不可编辑"""
        return False

    def reload(self):
        """重新加载"""
        if self._node:
            self._on_node_changed(self._node)

    def clear_content(self):
        """清空内容"""
        pass


class PreviewServiceBase(ABC):
    """预览服务基类"""

    @abstractmethod
    def can_preview(self, node: TreeNode) -> bool:
        """检查是否可以预览"""
        pass

    @abstractmethod
    def create_preview_widget(self, node: TreeNode, zoom_factor: float = 1.0) -> Optional[PreviewWidgetBase]:
        """创建预览控件"""
        pass

    @abstractmethod
    def get_supported_extensions(self) -> List[str]:
        """获取支持的文件扩展名"""
        pass

    @abstractmethod
    def get_service_name(self) -> str:
        """获取服务名称"""
        pass

    def get_preview_priority(self) -> int:
        """获取预览优先级 - 数字越小优先级越高"""
        return 100


class ErrorDisplayWidget(QWidget):
    """错误显示控件"""

    def __init__(self, error_message: str = "", parent=None):
        super().__init__(parent)
        self._error_message = error_message
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addStretch()

        # 错误图标
        error_icon = QLabel("⚠️")
        error_icon.setStyleSheet("""
            QLabel {
                font-size: 48px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(error_icon)

        # 错误标题
        title = QLabel("无法预览此文件")
        title.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #D32F2F;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(title)

        # 错误信息
        message = QLabel(self._error_message)
        message.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #666666;
                qproperty-alignment: AlignCenter;
            }
        """)
        message.setWordWrap(True)
        layout.addWidget(message)

        layout.addStretch()

    def set_error_message(self, message: str):
        """设置错误信息"""
        self._error_message = message
        self._setup_ui()


class LoadingWidget(QWidget):
    """加载提示控件"""

    def __init__(self, message: str = "正在加载...", parent=None):
        super().__init__(parent)
        self._message = message
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        layout.addStretch()

        # 加载动画占位
        loading_icon = QLabel("⏳")
        loading_icon.setStyleSheet("""
            QLabel {
                font-size: 36px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(loading_icon)

        # 加载文本
        message = QLabel(self._message)
        message.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #666666;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(message)

        layout.addStretch()

    def set_message(self, message: str):
        """设置消息"""
        self._message = message
        self._setup_ui()


class PlaceholderWidget(QWidget):
    """占位符控件"""

    def __init__(self, message: str = "选择文件以预览", parent=None):
        super().__init__(parent)
        self._message = message
        self._setup_ui()

    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addStretch()

        # 图标
        icon = QLabel("📄")
        icon.setStyleSheet("""
            QLabel {
                font-size: 48px;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(icon)

        # 消息
        message = QLabel(self._message)
        message.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #999999;
                qproperty-alignment: AlignCenter;
            }
        """)
        layout.addWidget(message)

        layout.addStretch()

    def set_message(self, message: str):
        """设置消息"""
        self._message = message
        self._setup_ui()
