## 1. 核心COM接口的完全实现

python

```
# preview_handler_complete.py
import pythoncom
import win32com.client
import win32gui
import win32process
import win32con
import win32api
import winerror
from ctypes import byref, POINTER, c_void_p, cast, c_ulong, Structure
import comtypes
from comtypes import client, GUID, COMMETHOD, IUnknown
import os
import sys
from typing import Optional, Tuple

# 定义必要的GUID
IID_IPreviewHandler = GUID('{8895b1c6-b41f-4c1c-a562-0d564250836f}')
IID_IInitializeWithFile = GUID('{b7d14566-0509-4cce-a71f-0a554233bd9b}')
IID_IInitializeWithStream = GUID('{b824b49d-22ac-4161-ac8a-9916e8fa3f7f}')
IID_IOleWindow = GUID('{00000114-0000-0000-C000-000000000046}')
IID_IPreviewHandlerSite = GUID('{724b6c20-8018-4fd0-8fd9-4b4dab0c6c3f}')
IID_IObjectWithSite = GUID('{fc4801a3-2ba9-11cf-a229-00aa003d7352}')
IID_IStream = GUID('{0000000C-0000-0000-C000-000000000046}')

class RECT(Structure):
    _fields_ = [("left", c_ulong),
                ("top", c_ulong),
                ("right", c_ulong),
                ("bottom", c_ulong)]

# ==================== 完整的IStream实现 ====================
class PythonStream(IUnknown):
    """完整的IStream实现，包装Python文件对象"""
    _iid_ = IID_IStream
    _methods_ = []
    
    def __init__(self, file_obj):
        super().__init__()
        self.file = file_obj
        self._ref_count = 1
        self._position = 0
        
    def QueryInterface(self, riid):
        if riid == IID_IStream or riid == pythoncom.IID_IUnknown:
            return self
        raise comtypes.COMError(winerror.E_NOINTERFACE)
    
    def AddRef(self):
        self._ref_count += 1
        return self._ref_count
    
    def Release(self):
        self._ref_count -= 1
        if self._ref_count == 0:
            self.file.close()
            del self
        return self._ref_count
    
    def Read(self, pv, cb, pcbRead):
        """实现IStream::Read"""
        try:
            data = self.file.read(cb)
            bytes_read = len(data)
            
            # 将数据复制到COM缓冲区
            from ctypes import create_string_buffer, memmove
            buffer = create_string_buffer(data)
            memmove(pv, buffer, bytes_read)
            
            if pcbRead:
                pcbRead[0] = bytes_read
            
            self._position += bytes_read
            return winerror.S_OK if bytes_read > 0 else winerror.S_FALSE
        except Exception as e:
            return winerror.E_FAIL
    
    def Write(self, pv, cb, pcbWritten):
        """实现IStream::Write"""
        return winerror.E_NOTIMPL  # 预览只需要读
    
    def Seek(self, dlibMove, dwOrigin, plibNewPosition):
        """实现IStream::Seek"""
        try:
            # 转换起始位置
            if dwOrigin == 0:  # STREAM_SEEK_SET
                self.file.seek(dlibMove, 0)
            elif dwOrigin == 1:  # STREAM_SEEK_CUR
                self.file.seek(dlibMove, 1)
            elif dwOrigin == 2:  # STREAM_SEEK_END
                self.file.seek(dlibMove, 2)
            
            new_pos = self.file.tell()
            if plibNewPosition:
                plibNewPosition[0] = new_pos
            
            self._position = new_pos
            return winerror.S_OK
        except Exception:
            return winerror.E_FAIL
    
    def SetSize(self, libNewSize):
        return winerror.E_NOTIMPL
    
    def CopyTo(self, pstm, cb, pcbRead, pcbWritten):
        return winerror.E_NOTIMPL
    
    def Commit(self, grfCommitFlags):
        return winerror.S_OK
    
    def Revert(self):
        return winerror.E_NOTIMPL
    
    def LockRegion(self, libOffset, cb, dwLockType):
        return winerror.E_NOTIMPL
    
    def UnlockRegion(self, libOffset, cb, dwLockType):
        return winerror.E_NOTIMPL
    
    def Stat(self, pstatstg, grfStatFlag):
        """实现IStream::Stat"""
        try:
            import stat
            st = os.stat(self.file.name)
            
            # 填充STATSTG结构
            # 这里简化处理，实际需要填充更多字段
            class STATSTG(Structure):
                _fields_ = [
                    ("pwcsName", c_void_p),
                    ("type", c_ulong),
                    ("cbSize", c_ulonglong),
                    ("mtime", c_ulonglong),
                    ("ctime", c_ulonglong),
                    ("atime", c_ulonglong),
                    ("grfMode", c_ulong),
                    ("grfLocksSupported", c_ulong),
                    ("clsid", GUID),
                    ("grfStateBits", c_ulong),
                    ("reserved", c_ulong)
                ]
            
            if pstatstg:
                statstg = STATSTG()
                statstg.cbSize = st.st_size
                statstg.grfMode = 0  # STGM_READ
                statstg.type = 2  # STGTY_STREAM
                # ... 其他字段
                
                # 复制到输出缓冲区
                memmove(pstatstg, byref(statstg), sizeof(STATSTG))
            
            return winerror.S_OK
        except Exception:
            return winerror.E_FAIL
    
    def Clone(self, ppstm):
        return winerror.E_NOTIMPL

# ==================== 预览处理器站点 ====================
class PreviewHandlerSite(IUnknown):
    """完全实现的预览处理器站点"""
    _reg_clsid_ = "{a1b2c3d4-e5f6-7890-abcd-ef1234567890}"
    _com_interfaces_ = [IID_IPreviewHandlerSite, IID_IOleWindow]
    
    def __init__(self, hwnd_parent):
        super().__init__()
        self.hwnd_parent = hwnd_parent
        self._ref_count = 1
        
    def QueryInterface(self, riid):
        if riid == IID_IPreviewHandlerSite or riid == pythoncom.IID_IUnknown:
            return self
        elif riid == IID_IOleWindow:
            return self
        raise comtypes.COMError(winerror.E_NOINTERFACE)
    
    def AddRef(self):
        self._ref_count += 1
        return self._ref_count
    
    def Release(self):
        self._ref_count -= 1
        if self._ref_count == 0:
            self._cleanup()
            return 0
        return self._ref_count
    
    def GetWindow(self):
        """IOleWindow::GetWindow"""
        return self.hwnd_parent
    
    def ContextSensitiveHelp(self, fEnterMode):
        """IOleWindow::ContextSensitiveHelp"""
        return winerror.E_NOTIMPL
    
    def _cleanup(self):
        """清理资源"""
        self.hwnd_parent = None

# ==================== 优化的预览管理器 ====================
class NativePreviewHandler:
    """
    Windows原生预览处理器的完整封装
    完全拥抱COM体系，正确处理生命周期
    """
    
    def __init__(self):
        self.preview_handler = None
        self.site = None
        self.current_hwnd = None
        self._com_initialized = False
        
    def initialize_com(self):
        """初始化COM环境"""
        if not self._com_initialized:
            pythoncom.CoInitialize()
            self._com_initialized = True
    
    def _get_clsid_for_extension(self, extension: str) -> Optional[GUID]:
        """根据扩展名获取预览处理器的CLSID"""
        import winreg
        
        # 方法1：直接查询扩展名的预览处理器
        try:
            with winreg.OpenKey(
                winreg.HKEY_CLASSES_ROOT,
                f"{extension}\\ShellEx\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            ) as key:
                clsid_str, _ = winreg.QueryValueEx(key, "")
                return GUID(clsid_str)
        except WindowsError:
            pass
        
        # 方法2：通过ProgID查询
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, extension) as key:
                progid, _ = winreg.QueryValueEx(key, "")
            
            with winreg.OpenKey(
                winreg.HKEY_CLASSES_ROOT,
                f"{progid}\\ShellEx\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            ) as key:
                clsid_str, _ = winreg.QueryValueEx(key, "")
                return GUID(clsid_str)
        except WindowsError:
            pass
        
        return None
    
    def _create_preview_handler(self, clsid: GUID):
        """创建预览处理器实例"""
        try:
            # 方法1：使用comtypes创建
            try:
                handler = client.CreateObject(clsid, interface=IUnknown)
                return handler.QueryInterface(IID_IPreviewHandler)
            except:
                pass
            
            # 方法2：使用CoCreateInstance
            try:
                handler = pythoncom.CoCreateInstance(
                    clsid,
                    None,
                    pythoncom.CLSCTX_INPROC_SERVER | pythoncom.CLSCTX_LOCAL_SERVER,
                    IID_IPreviewHandler
                )
                return handler
            except pythoncom.com_error:
                pass
            
            # 方法3：使用Dispatch
            try:
                clsid_str = str(clsid).strip('{}')
                handler = win32com.client.Dispatch(clsid_str)
                return handler.QueryInterface(IID_IPreviewHandler)
            except:
                pass
                
        except Exception as e:
            print(f"创建预览处理器失败: {e}")
        
        return None
    
    def _initialize_with_file(self, handler, file_path: str):
        """使用IInitializeWithFile初始化"""
        try:
            init_file = handler.QueryInterface(IID_IInitializeWithFile)
            init_file.Initialize(file_path, 0)  # 0 = STGM_READ
            return True
        except pythoncom.com_error:
            return False
    
    def _initialize_with_stream(self, handler, file_path: str):
        """使用IInitializeWithStream初始化（完整实现）"""
        try:
            init_stream = handler.QueryInterface(IID_IInitializeWithStream)
            
            # 创建真正的IStream对象
            file_obj = open(file_path, 'rb')
            python_stream = PythonStream(file_obj)
            
            # 包装为COM对象
            stream_com = pythoncom.WrapObject(python_stream, IID_IStream)
            
            init_stream.Initialize(stream_com, 0)  # 0 = STGM_READ
            return True
        except Exception as e:
            print(f"流初始化失败: {e}")
            return False
    
    def preview_file(self, file_path: str, hwnd_parent: int, rect: Optional[Tuple] = None):
        """
        在指定窗口中预览文件
        Args:
            file_path: 文件路径
            hwnd_parent: 父窗口句柄
            rect: (left, top, right, bottom) 矩形区域
        """
        # 确保COM已初始化
        self.initialize_com()
        
        # 清理之前的预览
        self.unload()
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 获取扩展名
        ext = os.path.splitext(file_path)[1].lower()
        if not ext:
            raise ValueError("文件没有扩展名")
        
        # 获取预览处理器CLSID
        clsid = self._get_clsid_for_extension(ext)
        if not clsid:
            # 尝试常见Office扩展名
            common_exts = {
                '.doc': GUID('{84F66100-FF7C-4fb4-B0C0-02CD7FB668FE}'),  # Word预览器
                '.docx': GUID('{84F66100-FF7C-4fb4-B0C0-02CD7FB668FE}'),
                '.xls': GUID('{00020827-0000-0000-C000-000000000046}'),  # Excel预览器
                '.xlsx': GUID('{00020827-0000-0000-C000-000000000046}'),
                '.ppt': GUID('{65235197-874B-4A07-BDC5-E65EA825B718}'),  # PowerPoint预览器
                '.pptx': GUID('{65235197-874B-4A07-BDC5-E65EA825B718}'),
                '.pdf': GUID('{DC6EFB56-9CFA-464D-8880-44885D7DC193}'),  # PDF预览器
            }
            clsid = common_exts.get(ext)
        
        if not clsid:
            raise Exception(f"未找到 {ext} 文件的预览处理器")
        
        # 创建预览处理器
        self.preview_handler = self._create_preview_handler(clsid)
        if not self.preview_handler:
            raise Exception("无法创建预览处理器实例")
        
        # 创建站点
        self.site = PreviewHandlerSite(hwnd_parent)
        site_com = pythoncom.WrapObject(self.site, IID_IPreviewHandlerSite)
        
        # 初始化处理器
        initialized = False
        
        # 尝试各种初始化方式
        if not initialized:
            initialized = self._initialize_with_file(self.preview_handler, file_path)
        
        if not initialized:
            initialized = self._initialize_with_stream(self.preview_handler, file_path)
        
        if not initialized:
            # 尝试通过ShellItem初始化
            try:
                from comtypes.shellapi import SHCreateItemFromParsingName
                from comtypes.shellapi import IShellItem
                
                shell_item = SHCreateItemFromParsingName(file_path, None, IID_IShellItem)
                init_item = self.preview_handler.QueryInterface(
                    GUID('{7F73BE3F-DF2D-4F30-BA7D-AD7F9E6B341C}')  # IInitializeWithItem
                )
                init_item.Initialize(shell_item, 0)
                initialized = True
            except:
                pass
        
        if not initialized:
            raise Exception("无法初始化预览处理器")
        
        # 设置窗口和矩形
        try:
            if not rect:
                # 获取父窗口客户区
                rect_tuple = win32gui.GetClientRect(hwnd_parent)
                rect = (0, 0, rect_tuple[2], rect_tuple[3])
            
            # 设置站点和父窗口
            self.preview_handler.SetWindow(site_com, hwnd_parent)
            
            # 设置预览区域
            rect_struct = RECT()
            rect_struct.left = rect[0]
            rect_struct.top = rect[1]
            rect_struct.right = rect[2]
            rect_struct.bottom = rect[3]
            
            self.preview_handler.SetRect(byref(rect_struct))
        except pythoncom.com_error as e:
            raise Exception(f"设置预览窗口失败: {e}")
        
        # 执行预览
        try:
            self.preview_handler.DoPreview()
            self.current_hwnd = hwnd_parent
            return True
        except pythoncom.com_error as e:
            self.unload()
            raise Exception(f"执行预览失败: {e}")
    
    def resize(self, rect: Tuple[int, int, int, int]):
        """调整预览大小"""
        if self.preview_handler and rect:
            try:
                rect_struct = RECT()
                rect_struct.left = rect[0]
                rect_struct.top = rect[1]
                rect_struct.right = rect[2]
                rect_struct.bottom = rect[3]
                
                self.preview_handler.SetRect(byref(rect_struct))
            except:
                pass
    
    def set_focus(self):
        """设置焦点到预览窗口"""
        if self.preview_handler:
            try:
                self.preview_handler.SetFocus()
            except:
                pass
    
    def unload(self):
        """完全卸载预览处理器，释放所有资源"""
        try:
            if self.preview_handler:
                try:
                    self.preview_handler.Unload()
                except:
                    pass
                
                # 确保引用计数清零
                try:
                    self.preview_handler.Release()
                except:
                    pass
                
                self.preview_handler = None
            
            if self.site:
                try:
                    self.site.Release()
                except:
                    pass
                self.site = None
            
            self.current_hwnd = None
            
        finally:
            # 清理COM资源
            if self._com_initialized:
                pythoncom.CoUninitialize()
                self._com_initialized = False
    
    def __del__(self):
        """析构函数确保资源释放"""
        self.unload()
```



## 2. 优化的PySide6集成

python

```
# main_window_optimized.py
import sys
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QTreeView, QFileSystemModel, QSplitter,
    QLabel, QMessageBox, QFrame
)
from PySide6.QtCore import Qt, QTimer, QRect, Signal, Slot, QSize
from PySide6.QtGui import QAction, QFont, QPalette, QColor
import win32gui
import pythoncom

from preview_handler_complete import NativePreviewHandler

class PreviewContainer(QFrame):
    """专为预览设计的容器，确保窗口句柄稳定"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewContainer")
        self.setFrameStyle(QFrame.Box | QFrame.Plain)
        self.setLineWidth(1)
        
        # 设置背景色
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor(240, 240, 240))
        self.setPalette(palette)
        self.setAutoFillBackground(True)
        
        # 确保有稳定的窗口句柄
        self.setAttribute(Qt.WA_NativeWindow, True)
        self.setAttribute(Qt.WA_DontCreateNativeAncestors, True)
        
    def get_hwnd(self):
        """获取Windows句柄"""
        return int(self.winId())
    
    def get_client_rect(self):
        """获取客户区矩形"""
        rect = self.rect()
        # 转换为Windows API格式 (left, top, right, bottom)
        return (0, 0, rect.width(), rect.height())

class PreviewWidget(QWidget):
    """优化的预览组件"""
    
    preview_loaded = Signal(str)
    preview_unloaded = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.preview_handler = None
        self.current_file = None
        self._com_initialized = False
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 标题栏
        title_frame = QFrame()
        title_frame.setStyleSheet("""
            QFrame {
                background-color: #e6e6e6;
                border-bottom: 1px solid #cccccc;
                padding: 4px;
            }
        """)
        title_layout = QHBoxLayout(title_frame)
        title_layout.setContentsMargins(8, 4, 8, 4)
        
        self.title_label = QLabel("Windows 原生预览")
        self.title_label.setFont(QFont("Segoe UI", 9, QFont.Medium))
        title_layout.addWidget(self.title_label)
        title_layout.addStretch()
        
        layout.addWidget(title_frame)
        
        # 预览容器
        self.container = PreviewContainer()
        layout.addWidget(self.container, 1)
        
        # 状态栏
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #666666;
                padding: 2px 8px;
                font-size: 9pt;
                border-top: 1px solid #cccccc;
                background-color: #f8f8f8;
            }
        """)
        layout.addWidget(self.status_label)
        
        self.setLayout(layout)
        
        # 初始化COM
        self._initialize_com()
        
    def _initialize_com(self):
        """初始化COM环境"""
        if not self._com_initialized:
            try:
                pythoncom.CoInitialize()
                self._com_initialized = True
            except Exception as e:
                print(f"COM初始化失败: {e}")
    
    def preview_file(self, file_path: str) -> bool:
        """预览文件"""
        if not os.path.exists(file_path):
            self.status_label.setText("错误: 文件不存在")
            return False
        
        try:
            # 确保COM已初始化
            self._initialize_com()
            
            # 创建预览处理器
            if not self.preview_handler:
                self.preview_handler = NativePreviewHandler()
            else:
                # 先卸载之前的预览
                self.preview_handler.unload()
                self.preview_handler = NativePreviewHandler()
            
            # 获取容器句柄和尺寸
            hwnd = self.container.get_hwnd()
            rect = self.container.get_client_rect()
            
            # 预览文件
            self.preview_handler.preview_file(file_path, hwnd, rect)
            
            # 更新状态
            self.current_file = file_path
            file_name = os.path.basename(file_path)
            self.title_label.setText(f"预览: {file_name}")
            self.status_label.setText(f"正在预览: {file_name}")
            
            self.preview_loaded.emit(file_path)
            return True
            
        except Exception as e:
            error_msg = str(e)
            self.status_label.setText(f"预览失败: {error_msg}")
            QMessageBox.warning(self, "预览错误", 
                f"无法预览文件:\n\n{error_msg}\n\n"
                f"请确保已安装对应的Office应用程序或预览处理器。")
            return False
    
    def resize_preview(self):
        """调整预览大小"""
        if self.preview_handler and self.current_file:
            rect = self.container.get_client_rect()
            self.preview_handler.resize(rect)
    
    def clear_preview(self):
        """清除预览"""
        if self.preview_handler:
            self.preview_handler.unload()
            self.preview_handler = None
        
        self.current_file = None
        self.title_label.setText("Windows 原生预览")
        self.status_label.setText("就绪")
        self.preview_unloaded.emit()
    
    def resizeEvent(self, event):
        """窗口大小改变事件"""
        super().resizeEvent(event)
        # 延迟调整预览大小，避免频繁调用
        QTimer.singleShot(50, self.resize_preview)
    
    def closeEvent(self, event):
        """关闭事件"""
        self.clear_preview()
        if self._com_initialized:
            try:
                pythoncom.CoUninitialize()
            except:
                pass
        super().closeEvent(event)
    
    def __del__(self):
        """析构函数"""
        self.clear_preview()

class FileExplorerWindow(QMainWindow):
    """文件资源管理器窗口"""
    
    def __init__(self):
        super().__init__()
        self.preview_widget = None
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("Windows文件资源管理器 - 原生预览版")
        self.setGeometry(100, 100, 1400, 900)
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 使用分割器
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(3)
        
        # 左侧文件树
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(5, 5, 5, 5)
        
        tree_label = QLabel("文件浏览器")
        tree_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        left_layout.addWidget(tree_label)
        
        self.file_tree = self.create_file_tree()
        left_layout.addWidget(self.file_tree)
        
        splitter.addWidget(left_panel)
        
        # 右侧预览区域
        self.preview_widget = PreviewWidget()
        splitter.addWidget(self.preview_widget)
        
        # 设置分割比例
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([400, 1000])
        
        main_layout.addWidget(splitter)
        
        # 创建菜单栏
        self.create_menu()
        
        # 连接信号
        self.file_tree.clicked.connect(self.on_file_selected)
        self.preview_widget.preview_loaded.connect(self.on_preview_loaded)
        
        # 设置样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QTreeView {
                border: 1px solid #cccccc;
                border-radius: 3px;
                background-color: white;
            }
            QTreeView::item {
                padding: 4px;
            }
            QTreeView::item:selected {
                background-color: #e6f2ff;
                color: #0066cc;
            }
        """)
    
    def create_file_tree(self):
        """创建文件树视图"""
        tree = QTreeView()
        tree.setAlternatingRowColors(True)
        tree.setAnimated(True)
        
        # 文件系统模型
        model = QFileSystemModel()
        model.setRootPath("")
        
        tree.setModel(model)
        tree.setRootIndex(model.index(""))
        
        # 隐藏不需要的列
        for i in range(1, model.columnCount()):
            tree.hideColumn(i)
        
        # 设置列宽
        tree.header().setStretchLastSection(False)
        tree.header().setSectionResizeMode(0, tree.header().Stretch)
        
        return tree
    
    def create_menu(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 查看菜单
        view_menu = menubar.addMenu("查看(&V)")
        
        refresh_action = QAction("刷新(&R)", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_view)
        view_menu.addAction(refresh_action)
        
        # 预览菜单
        preview_menu = menubar.addMenu("预览(&P)")
        
        clear_action = QAction("清除预览(&C)", self)
        clear_action.setShortcut("Esc")
        clear_action.triggered.connect(self.clear_preview)
        preview_menu.addAction(clear_action)
    
    @Slot()
    def on_file_selected(self, index):
        """文件选择事件"""
        model = self.file_tree.model()
        if isinstance(model, QFileSystemModel):
            file_path = model.filePath(index)
            
            if os.path.isfile(file_path):
                # 检查是否支持预览
                if self.is_preview_supported(file_path):
                    self.preview_widget.preview_file(file_path)
                else:
                    self.show_unsupported_message(file_path)
            else:
                self.preview_widget.clear_preview()
    
    def is_preview_supported(self, file_path):
        """检查文件是否支持预览"""
        ext = os.path.splitext(file_path)[1].lower()
        
        # 常见Office和文档格式
        supported_extensions = {
            # Office文档
            '.doc', '.docx', '.dot', '.dotx', '.docm', '.dotm',
            '.xls', '.xlsx', '.xlt', '.xltx', '.xlsm', '.xltm',
            '.ppt', '.pptx', '.pot', '.potx', '.pps', '.ppsm',
            
            # PDF和图像
            '.pdf',
            '.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif',
            
            # 文本文件
            '.txt', '.rtf', '.csv', '.xml', '.html', '.htm',
            
            # 其他
            '.md', '.ini', '.cfg', '.conf', '.log',
        }
        
        return ext in supported_extensions
    
    def show_unsupported_message(self, file_path):
        """显示不支持的文件类型消息"""
        ext = os.path.splitext(file_path)[1].lower()
        if ext:
            QMessageBox.information(self, "不支持预览",
                f"暂时不支持预览 {ext.upper()} 文件。\n\n"
                f"支持的类型包括:\n"
                f"• Office文档 (.docx, .xlsx, .pptx)\n"
                f"• PDF文件 (.pdf)\n"
                f"• 图像文件 (.jpg, .png, .bmp)\n"
                f"• 文本文件 (.txt, .rtf)")
    
    @Slot(str)
    def on_preview_loaded(self, file_path):
        """预览加载成功"""
        self.statusBar().showMessage(f"已加载: {os.path.basename(file_path)}", 3000)
    
    @Slot()
    def refresh_view(self):
        """刷新视图"""
        model = self.file_tree.model()
        if isinstance(model, QFileSystemModel):
            model.setRootPath("")
    
    @Slot()
    def clear_preview(self):
        """清除预览"""
        self.preview_widget.clear_preview()
    
    def closeEvent(self, event):
        """关闭事件"""
        self.preview_widget.clear_preview()
        super().closeEvent(event)

def main():
    """主函数"""
    # 创建应用程序
    app = QApplication(sys.argv)
    app.setApplicationName("Windows文件资源管理器")
    app.setOrganizationName("NativePreview")
    
    # 设置Fusion样式
    app.setStyle("Fusion")
    
    # 创建并显示窗口
    window = FileExplorerWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
```



## 3. 系统集成工具

python

```
# system_integration.py
import winreg
import pythoncom
from typing import Dict, List, Optional

class PreviewHandlerExplorer:
    """预览处理器资源管理器"""
    
    @staticmethod
    def list_system_preview_handlers() -> Dict[str, str]:
        """列出系统中所有预览处理器"""
        handlers = {}
        
        # 预览处理器注册表路径
        paths = [
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\PreviewHandlers",
            r"SOFTWARE\Wow6432Node\Microsoft\Windows\CurrentVersion\PreviewHandlers"
        ]
        
        for path in paths:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                    i = 0
                    while True:
                        try:
                            clsid, name, _ = winreg.EnumValue(key, i)
                            handlers[clsid] = name
                            i += 1
                        except OSError:
                            break
            except WindowsError:
                continue
        
        return handlers
    
    @staticmethod
    def get_handler_for_extension(extension: str) -> Optional[str]:
        """获取特定扩展名的预览处理器"""
        # 尝试多种注册表路径
        paths = [
            f"{extension}\\ShellEx\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}",
        ]
        
        for path in paths:
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, path) as key:
                    clsid, _ = winreg.QueryValueEx(key, "")
                    return clsid
            except WindowsError:
                continue
        
        return None
    
    @staticmethod
    def get_handler_info(clsid: str) -> Dict:
        """获取预览处理器的详细信息"""
        try:
            key_path = f"CLSID\\{clsid}"
            
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key_path) as key:
                info = {
                    "clsid": clsid,
                    "name": PreviewHandlerExplorer._get_reg_value(key, ""),
                    "dll_path": PreviewHandlerExplorer._get_reg_value(key, "InProcServer32", ""),
                    "threading_model": PreviewHandlerExplorer._get_reg_value(key, "InProcServer32", "ThreadingModel"),
                    "progid": PreviewHandlerExplorer._get_reg_value(key, "ProgID"),
                }
                
                return {k: v for k, v in info.items() if v is not None}
                
        except WindowsError:
            return {"clsid": clsid, "error": "未找到信息"}
    
    @staticmethod
    def _get_reg_value(key, subkey=None, value_name=""):
        """读取注册表值"""
        try:
            if subkey:
                with winreg.OpenKey(key, subkey) as subkey_handle:
                    value, _ = winreg.QueryValueEx(subkey_handle, value_name)
            else:
                value, _ = winreg.QueryValueEx(key, value_name)
            return value
        except WindowsError:
            return None
    
    @staticmethod
    def register_custom_preview_handler(
        clsid: str,
        name: str,
        dll_path: str,
        extensions: List[str],
        threading_model: str = "Apartment"
    ):
        """注册自定义预览处理器"""
        # 注册CLSID
        clsid_key_path = f"CLSID\\{clsid}"
        
        with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, clsid_key_path) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, name)
            
            # 注册InProcServer32
            with winreg.CreateKey(key, "InProcServer32") as subkey:
                winreg.SetValueEx(subkey, "", 0, winreg.REG_SZ, dll_path)
                winreg.SetValueEx(subkey, "ThreadingModel", 0, winreg.REG_SZ, threading_model)
        
        # 为每个扩展名注册预览处理器
        for ext in extensions:
            # 确保扩展名以点开头
            if not ext.startswith('.'):
                ext = f".{ext}"
            
            shell_ex_key_path = f"{ext}\\ShellEx\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            
            with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, shell_ex_key_path) as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, clsid)
```



## 4. 增强的测试脚本

python

```
# test_office_preview.py
import sys
import os
import time
from pathlib import Path

def test_office_preview():
    """测试Office文件预览功能"""
    print("=" * 60)
    print("Windows 11 Office文件原生预览测试")
    print("=" * 60)
    
    # 检查系统预览处理器
    from system_integration import PreviewHandlerExplorer
    
    print("\n1. 系统预览处理器检查:")
    handlers = PreviewHandlerExplorer.list_system_preview_handlers()
    print(f"   找到 {len(handlers)} 个系统预览处理器")
    
    # 常见Office处理器
    office_handlers = {
        "Word": "{84F66100-FF7C-4fb4-B0C0-02CD7FB668FE}",
        "Excel": "{00020827-0000-0000-C000-000000000046}",
        "PowerPoint": "{65235197-874B-4A07-BDC5-E65EA825B718}",
        "PDF": "{DC6EFB56-9CFA-464D-8880-44885D7DC193}",
    }
    
    print("\n2. Office预览处理器状态:")
    for name, clsid in office_handlers.items():
        info = PreviewHandlerExplorer.get_handler_info(clsid)
        if info.get("dll_path"):
            status = "✓ 已安装"
            dll_name = os.path.basename(info["dll_path"])
            print(f"   {name:15} {status:10} ({dll_name})")
        else:
            print(f"   {name:15} ✗ 未安装")
    
    # 测试文件扩展名
    print("\n3. 文件类型支持检查:")
    test_extensions = ['.docx', '.xlsx', '.pptx', '.pdf', '.jpg', '.txt']
    
    for ext in test_extensions:
        handler_clsid = PreviewHandlerExplorer.get_handler_for_extension(ext)
        if handler_clsid:
            info = PreviewHandlerExplorer.get_handler_info(handler_clsid)
            handler_name = info.get('name', '未知处理器')
            print(f"   {ext:10} ✓ {handler_name[:40]}")
        else:
            print(f"   {ext:10} ✗ 无预览处理器")
    
    # COM环境测试
    print("\n4. COM环境测试:")
    try:
        import pythoncom
        pythoncom.CoInitialize()
        print("   COM初始化: ✓ 成功")
        pythoncom.CoUninitialize()
    except Exception as e:
        print(f"   COM初始化: ✗ 失败 - {e}")
    
    # 建议
    print("\n5. 建议:")
    print("   • 确保已安装Microsoft Office或Office查看器")
    print("   • PDF预览需要安装Microsoft Edge或PDF预览器")
    print("   • 图像预览需要Windows照片查看器")
    
    print("\n" + "=" * 60)
    
    # 启动应用
    choice = input("\n启动文件资源管理器测试？(y/n): ")
    if choice.lower() == 'y':
        from main_window_optimized import main
        main()

if __name__ == "__main__":
    test_office_preview()
```



## 5. 部署配置

yaml

```
# pyproject.toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "windows-native-preview"
version = "2.0.0"
description = "Windows原生Office文件预览器"
readme = "README.md"
requires-python = ">=3.8"
license = {text = "MIT"}

dependencies = [
    "PySide6>=6.5.0",
    "pywin32>=306",
    "comtypes>=1.3.0",
    "pillow>=10.0.0",
]

[project.optional-dependencies]
dev = ["pytest", "black", "flake8"]
packaging = ["pyinstaller", "nsis"]

[project.scripts]
win-preview = "main_window_optimized:main"
preview-test = "test_office_preview:test_office_preview"

[tool.setuptools.packages.find]
where = ["."]
include = ["*"]
exclude = ["tests", "tests.*"]
```