#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows原生预览处理器 - 核心COM接口实现
支持Office文件(.docx, .xlsx, .pptx等)的原生预览
"""

import pythoncom
import win32com.client
import win32gui
import win32con
import win32api
import winerror
import os
import sys
import threading
from typing import Optional, Tuple, Any
from ctypes import byref, c_ulong, Structure, create_string_buffer, memmove, c_void_p, POINTER, sizeof


IID_IUnknown = pythoncom.IID_IUnknown
IID_IStream = pythoncom.IID_IStream
IID_IPreviewHandler = GUID('{8895b1c6-b41f-4c1c-a562-0d564250836f}')
IID_IInitializeWithFile = GUID('{b7d14566-0509-4cce-a71f-0a554233bd9b}')
IID_IInitializeWithStream = GUID('{b824b49d-22ac-4161-ac8a-9916e8fa3f7f}')
IID_IOleWindow = GUID('{00000114-0000-0000-C000-000000000046}')


class GUID:
    _fields_ = [("Data1", c_ulong),
                ("Data2", c_ushort),
                ("Data3", c_ushort),
                ("Data4", c_ubyte * 8)]
    
    def __init__(self, guid_str: str):
        guid_str = guid_str.strip('{}')
        parts = guid_str.split('-')
        self.Data1 = int(parts[0], 16)
        self.Data2 = int(parts[1], 16)
        self.Data3 = int(parts[2], 16)
        bytes_part = bytes.fromhex(parts[3] + parts[4])
        self.Data4 = tuple(bytes_part)


class RECT(Structure):
    _fields_ = [("left", c_ulong),
                ("top", c_ulong),
                ("right", c_ulong),
                ("bottom", c_ulong)]


class COMPreviewHandler:
    """
    Windows原生预览处理器封装
    正确处理COM生命周期和STA线程模型
    """
    
    def __init__(self):
        self.preview_handler = None
        self.current_hwnd = None
        self._com_initialized = False
        self._com_lock = threading.Lock()
        self._current_file = None
    
    def _initialize_com(self):
        """初始化COM环境（STA模式）"""
        with self._com_lock:
            if not self._com_initialized:
                try:
                    pythoncom.CoInitialize()
                    self._com_initialized = True
                except Exception as e:
                    print(f"[PreviewHandler] COM初始化失败: {e}")
                    raise
    
    def _get_clsid_from_registry(self, extension: str) -> Optional[str]:
        """从注册表获取预览处理器CLSID"""
        import winreg
        
        try:
            with winreg.OpenKey(
                winreg.HKEY_CLASSES_ROOT,
                f"{extension}\\ShellEx\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            ) as key:
                clsid_str, _ = winreg.QueryValueEx(key, "")
                return clsid_str
        except WindowsError:
            pass
        
        return None
    
    def _get_preview_handler_clsid(self, file_path: str) -> Optional[str]:
        """获取文件的预览处理器CLSID"""
        ext = os.path.splitext(file_path)[1].lower()
        
        clsid = self._get_clsid_from_registry(ext)
        if clsid:
            return clsid
        
        return None
    
    def _create_preview_handler(self, clsid: str):
        """创建预览处理器实例"""
        try:
            try:
                handler = win32com.client.Dispatch(clsid)
                return handler
            except Exception as e:
                print(f"[PreviewHandler] Dispatch失败: {e}")
                return None
            
        except Exception as e:
            print(f"[PreviewHandler] 创建处理器失败: {e}")
            return None
    
    def _initialize_handler(self, handler, file_path: str) -> bool:
        """初始化预览处理器"""
        try:
            handler.Initialize(file_path, 0)
            return True
        except Exception as e:
            print(f"[PreviewHandler] 初始化失败: {e}")
            return False
    
    def _get_parent_hwnd(self, hwnd_parent: int) -> int:
        """获取有效的父窗口句柄"""
        if hwnd_parent and win32gui.IsWindow(hwnd_parent):
            return hwnd_parent
        return 0
    
    def preview_file(self, file_path: str, hwnd_parent: int, 
                    rect: Optional[Tuple[int, int, int, int]] = None) -> bool:
        """
        在指定窗口中预览文件
        
        Args:
            file_path: 文件路径
            hwnd_parent: 父窗口句柄
            rect: (left, top, right, bottom) 矩形区域
            
        Returns:
            是否预览成功
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        self._initialize_com()
        
        try:
            self.unload()
            
            self._current_file = file_path
            
            clsid = self._get_preview_handler_clsid(file_path)
            if not clsid:
                raise Exception(f"未找到 {os.path.splitext(file_path)[1]} 文件的预览处理器")
            
            self.preview_handler = self._create_preview_handler(clsid)
            if not self.preview_handler:
                raise Exception("无法创建预览处理器")
            
            self._initialize_handler(self.preview_handler, file_path)
            
            hwnd_parent = self._get_parent_hwnd(hwnd_parent)
            
            try:
                self.preview_handler.SetWindow(hwnd_parent, hwnd_parent)
            except Exception as e:
                print(f"[PreviewHandler] SetWindow失败: {e}")
            
            if rect:
                preview_rect = rect
            else:
                try:
                    client_rect = win32gui.GetClientRect(hwnd_parent)
                    preview_rect = (0, 0, client_rect[2], client_rect[3])
                except:
                    preview_rect = (0, 0, 800, 600)
            
            try:
                rect_struct = RECT()
                rect_struct.left = preview_rect[0]
                rect_struct.top = preview_rect[1]
                rect_struct.right = preview_rect[2]
                rect_struct.bottom = preview_rect[3]
                self.preview_handler.SetRect(byref(rect_struct))
            except Exception as e:
                print(f"[PreviewHandler] 设置矩形失败: {e}")
            
            try:
                self.preview_handler.DoPreview()
                self.current_hwnd = hwnd_parent
                return True
            except Exception as e:
                print(f"[PreviewHandler] DoPreview失败: {e}")
                raise
            
        except Exception as e:
            print(f"[PreviewHandler] 预览失败: {e}")
            self.unload()
            raise
    
    def resize(self, rect: Tuple[int, int, int, int]):
        """调整预览区域大小"""
        if self.preview_handler and rect:
            try:
                rect_struct = RECT()
                rect_struct.left = rect[0]
                rect_struct.top = rect[1]
                rect_struct.right = rect[2]
                rect_struct.bottom = rect[3]
                self.preview_handler.SetRect(byref(rect_struct))
            except Exception as e:
                print(f"[PreviewHandler] 调整大小失败: {e}")
    
    def set_focus(self):
        """设置焦点到预览窗口"""
        if self.preview_handler:
            try:
                self.preview_handler.SetFocus()
            except:
                pass
    
    def unload(self):
        """完全卸载预览处理器"""
        if self.preview_handler:
            try:
                self.preview_handler.Unload()
            except:
                pass
            
            try:
                self.preview_handler.Release()
            except:
                pass
            
            self.preview_handler = None
        
        self.current_hwnd = None
        self._current_file = None
    
    def cleanup(self):
        """清理所有资源"""
        self.unload()
        
        with self._com_lock:
            if self._com_initialized:
                try:
                    pythoncom.CoUninitialize()
                except:
                    pass
                self._com_initialized = False
    
    def get_current_file(self) -> Optional[str]:
        return self._current_file
    
    def is_loaded(self) -> bool:
        return self.preview_handler is not None and self._current_file is not None


class PreviewHandlerManager:
    """预览处理器管理器（支持STA线程）"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._handlers = {}
            self._initialized = True
    
    def get_handler(self, thread_id: Optional[int] = None) -> COMPreviewHandler:
        """获取指定线程的预览处理器"""
        tid = thread_id or threading.current_thread().ident
        
        if tid not in self._handlers:
            self._handlers[tid] = COMPreviewHandler()
        
        return self._handlers[tid]
    
    def cleanup_thread(self, thread_id: Optional[int] = None):
        """清理指定线程的资源"""
        tid = thread_id or threading.current_thread().ident
        
        if tid in self._handlers:
            self._handlers[tid].cleanup()
            del self._handlers[tid]
    
    def cleanup_all(self):
        """清理所有线程的资源"""
        for handler in self._handlers.values():
            handler.cleanup()
        self._handlers.clear()


def get_preview_handler() -> COMPreviewHandler:
    """获取当前线程的预览处理器"""
    return PreviewHandlerManager().get_handler()


def check_preview_handler(extension: str) -> Optional[str]:
    """检查特定扩展名的预览处理器"""
    import winreg
    
    try:
        with winreg.OpenKey(
            winreg.HKEY_CLASSES_ROOT,
            f"{extension}\\ShellEx\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
        ) as key:
            clsid_str, _ = winreg.QueryValueEx(key, "")
            return clsid_str
    except WindowsError:
        return None


if __name__ == "__main__":
    print("原生预览处理器模块已加载")
    
    print("\n检查系统预览处理器:")
    for ext in ['.docx', '.xlsx', '.pptx', '.pdf']:
        clsid = check_preview_handler(ext)
        if clsid:
            print(f"  {ext}: {clsid}")
        else:
            print(f"  {ext}: 未找到预览处理器")
