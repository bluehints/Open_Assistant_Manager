#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from typing import Optional, Dict, List, Any
from PySide6.QtWidgets import QWidget, QSizePolicy
from PySide6.QtCore import Qt, Signal


class PreviewManager:
    """统一预览管理器 - 协调所有预览服务"""

    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._current_widget: Optional[QWidget] = None
        self._setup_services()

    def _setup_services(self):
        """设置预览服务"""
        from services.image_preview_service import ImagePreviewService
        from services.pdf_preview_service import PDFPreviewService

        self._services = {
            'image': ImagePreviewService(),
            'pdf': PDFPreviewService()
        }

    def get_service_for_file(self, file_path: str) -> str:
        """获取适合文件的服务"""
        if not file_path:
            return 'unknown'

        ext = os.path.splitext(file_path)[1].lower()

        image_exts = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.ico',
                      '.tiff', '.tif', '.bmp', '.dib', '.pbm', '.pgm', '.ppm',
                      '.xbm', '.xpm']
        if ext in image_exts:
            return 'image'

        if ext == '.pdf':
            return 'pdf'

        office_exts = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
        if ext in office_exts:
            return 'office'

        return 'unknown'

    def create_preview_widget(self, file_path: str) -> Optional[QWidget]:
        """创建预览控件"""
        service_name = self.get_service_for_file(file_path)

        if service_name == 'image':
            from services.image_preview_service import ImagePreviewWidget
            self._current_widget = ImagePreviewWidget()
        elif service_name == 'pdf':
            from services.pdf_preview_service import PDFPreviewWidget
            self._current_widget = PDFPreviewWidget()
        elif service_name == 'office':
            from services.native_preview_service import NativePreviewWidget
            self._current_widget = NativePreviewWidget()
        else:
            from services.native_preview_service import SimplePreviewWidget
            self._current_widget = SimplePreviewWidget()

        if self._current_widget:
            self._current_widget.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Expanding
            )

        return self._current_widget

    def load_preview(self, file_path: str) -> bool:
        """加载预览"""
        if not self._current_widget:
            return False

        try:
            self._current_widget.load_file(file_path)
            return True
        except Exception as e:
            print(f"加载预览失败: {e}")
            return False

    def cleanup(self):
        """清理所有服务"""
        for service in self._services.values():
            if hasattr(service, 'cleanup'):
                service.cleanup()

        if self._current_widget:
            if hasattr(self._current_widget, 'cleanup'):
                self._current_widget.cleanup()
            self._current_widget = None

    def get_image_service(self):
        """获取图片服务"""
        return self._services.get('image')

    def get_pdf_service(self):
        """获取PDF服务"""
        return self._services.get('pdf')
