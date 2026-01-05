"""
Windows Shell API 文件预览管理器 - 完整实现
支持 Office 2003-2024, Windows 7-11, 智能缓存，自动检测
"""

import os
import sys
import json
import hashlib
import pickle
import sqlite3
import win32com.client
import pythoncom
import winreg
import time
import ctypes
from ctypes import wintypes, POINTER, byref, c_void_p, c_ulong, cast
from typing import Dict, List, Set, Optional, Any, Tuple, Callable
from dataclasses import dataclass, asdict, field
from enum import Enum
import logging
from pathlib import Path
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import traceback

from PySide6.QtCore import (
    QObject, Signal, QThread, QTimer, 
    QMutex, QMutexLocker, QWaitCondition,
    Qt, QSize, QRect, QPoint, QEvent
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QMessageBox, QSizePolicy,
    QProgressBar, QGroupBox, QCheckBox,
    QComboBox, QSpinBox, QFormLayout,
    QApplication, QMainWindow, QSplitter,
    QTreeView, QFileSystemModel, QStatusBar,
    QToolBar, QMenu, QAction, QMenuBar
)
from PySide6.QtGui import (
    QIcon, QFont, QPalette, QColor,
    QPainter, QBrush, QPen, QActionEvent
)


# ============================================================================
# 配置和常量
# ============================================================================

# 配置日志系统
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('preview_manager.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# COM 接口 GUIDs
class InterfaceGUIDs:
    IID_IPreviewHandler = pythoncom.IID('{8895b1c6-b41f-4c1c-a562-0d564250836f}')
    IID_IInitializeWithFile = pythoncom.IID('{b7d14566-0509-4cce-a71f-0a554233bd9b}')
    IID_IInitializeWithStream = pythoncom.IID('{b824b49d-22ac-4161-ac8a-9916e8fa3f7f}')
    IID_IInitializeWithItem = pythoncom.IID('{7f73be3f-fb79-493c-a6c7-7ee14e245841}')
    IID_IObjectWithSite = pythoncom.IID('{FC4801A3-2BA9-11CF-A229-00AA003D7352}')
    IID_IOleWindow = pythoncom.IID('{00000114-0000-0000-C000-000000000046}')


# ============================================================================
# 数据类型和枚举
# ============================================================================

class PreviewHandlerType(Enum):
    """预览处理器类型"""
    OFFICE_WORD = "Microsoft Word"
    OFFICE_EXCEL = "Microsoft Excel"
    OFFICE_POWERPOINT = "Microsoft PowerPoint"
    OFFICE_VISIO = "Microsoft Visio"
    OFFICE_PROJECT = "Microsoft Project"
    OFFICE_OUTLOOK = "Microsoft Outlook"
    OFFICE_ONENOTE = "Microsoft OneNote"
    OFFICE_PUBLISHER = "Microsoft Publisher"
    ADOBE_PDF = "Adobe PDF"
    WINDOWS_PDF = "Windows PDF"
    IMAGE = "Image Preview"
    TEXT = "Text Preview"
    MEDIA = "Media Preview"
    ARCHIVE = "Archive Preview"
    CODE = "Code Preview"
    EMAIL = "Email Preview"
    WEB = "Web Preview"
    UNKNOWN = "Unknown"


class OfficeEdition(Enum):
    """Office 版本类型"""
    OFFICE_2003 = "2003"
    OFFICE_2007 = "2007"
    OFFICE_2010 = "2010"
    OFFICE_2013 = "2013"
    OFFICE_2016 = "2016"
    OFFICE_2019 = "2019"
    OFFICE_2021 = "2021"
    OFFICE_2024 = "2024"
    OFFICE_365 = "365"
    OFFICE_MAC = "Mac"
    UNKNOWN = "Unknown"


class DetectionStatus(Enum):
    """检测状态"""
    NOT_STARTED = "未开始"
    DETECTING = "检测中"
    CACHE_VALID = "缓存有效"
    NEEDS_UPDATE = "需要更新"
    ERROR = "错误"
    COMPLETED = "完成"


@dataclass
class SystemFingerprint:
    """系统指纹 - 用于检测系统变化"""
    windows_version: str = ""
    windows_build: str = ""
    office_version: str = ""
    office_build: str = ""
    office_edition: str = ""
    office_installed: bool = False
    office_components: List[str] = field(default_factory=list)
    adobe_reader_installed: bool = False
    adobe_version: str = ""
    system_hash: str = ""
    preview_handlers_count: int = 0
    last_modified: float = 0.0
    detection_time: float = 0.0
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'SystemFingerprint':
        """从字典创建"""
        return cls(**data)


@dataclass
class PreviewHandlerInfo:
    """预览处理器信息"""
    clsid: str
    name: str
    handler_type: PreviewHandlerType
    file_extensions: List[str]
    progid: str = ""
    description: str = ""
    version: str = ""
    is_available: bool = True
    priority: int = 0
    last_verified: float = 0.0
    init_methods: Dict[str, bool] = field(default_factory=lambda: {
        "file": True, 
        "stream": False, 
        "item": False
    })
    office_version: str = ""  # 关联的Office版本
    requires_office: bool = False
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        data = asdict(self)
        data['handler_type'] = self.handler_type.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'PreviewHandlerInfo':
        """从字典创建"""
        data['handler_type'] = PreviewHandlerType(data['handler_type'])
        return cls(**data)


@dataclass
class OfficeInstallation:
    """Office 安装信息"""
    version: str  # 如 "16.0"
    display_name: str  # 如 "Office 2024"
    build_number: str  # 如 "14332.20481"
    edition: str  # 如 "ProfessionalPlus"
    architecture: str  # "x86" 或 "x64"
    install_path: str
    components: List[str]
    is_click_to_run: bool
    is_msi: bool
    language: str
    has_preview_handlers: bool
    preview_handler_clsids: List[str]
    install_date: str = ""
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'OfficeInstallation':
        return cls(**data)


# ============================================================================
# Windows API 包装器
# ============================================================================

class WinAPI:
    """Windows API 包装器"""
    
    # Windows Shell 常量
    SHGFP_TYPE_CURRENT = 0
    CSIDL_COMMON_PROGRAMS = 0x0017
    CSIDL_PROGRAM_FILES = 0x0026
    CSIDL_PROGRAM_FILESX86 = 0x002a
    
    @staticmethod
    def get_windows_version() -> Tuple[str, str]:
        """获取Windows版本信息"""
        try:
            # 方法1: 通过注册表
            try:
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
                ) as key:
                    product_name, _ = winreg.QueryValueEx(key, "ProductName")
                    build_number, _ = winreg.QueryValueEx(key, "CurrentBuildNumber")
                    return product_name, build_number
            except:
                pass
            
            # 方法2: 通过platform模块
            import platform
            return platform.system(), platform.version()
            
        except Exception as e:
            logger.error(f"获取Windows版本失败: {e}")
            return "Unknown", ""
    
    @staticmethod
    def get_program_files_paths() -> List[str]:
        """获取Program Files路径列表"""
        paths = []
        
        # 常规路径
        env_paths = [
            os.environ.get("ProgramFiles", "C:\\Program Files"),
            os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"),
            os.environ.get("ProgramW6432", "C:\\Program Files"),
        ]
        
        for path in env_paths:
            if path and os.path.exists(path) and path not in paths:
                paths.append(path)
        
        return paths
    
    @staticmethod
    def get_common_files_paths() -> List[str]:
        """获取Common Files路径列表"""
        paths = []
        
        env_paths = [
            os.environ.get("CommonProgramFiles", "C:\\Program Files\\Common Files"),
            os.environ.get("CommonProgramFiles(x86)", "C:\\Program Files (x86)\\Common Files"),
            os.environ.get("CommonProgramW6432", "C:\\Program Files\\Common Files"),
        ]
        
        for path in env_paths:
            if path and os.path.exists(path) and path not in paths:
                paths.append(path)
        
        return paths
    
    @staticmethod
    def registry_key_exists(hive, key_path) -> bool:
        """检查注册表项是否存在"""
        try:
            with winreg.OpenKey(hive, key_path):
                return True
        except:
            return False
    
    @staticmethod
    def get_registry_value(hive, key_path, value_name, default=None):
        """获取注册表值"""
        try:
            with winreg.OpenKey(hive, key_path) as key:
                value, _ = winreg.QueryValueEx(key, value_name)
                return value
        except:
            return default


# ============================================================================
# Office 检测器
# ============================================================================

class OfficeDetector:
    """Office 安装检测器"""
    
    # Office 版本映射（保持最新）
    OFFICE_VERSION_MAP = {
        # 版本号: (显示名称, 发布年份, 内部版本号范围, 支持预览)
        "17.0": ("Office 2028+", 2028, (18000, 19999), True),  # 未来版本预留
        "16.0": ("Office 2016/2019/2021/2024/365", 2024, (14000, 17999), True),
        "15.0": ("Office 2013", 2013, (15000, 15999), True),
        "14.0": ("Office 2010", 2010, (14000, 14999), True),
        "12.0": ("Office 2007", 2007, (12000, 12999), True),
        "11.0": ("Office 2003", 2003, (11000, 11999), False),
        "10.0": ("Office XP", 2001, (10000, 10999), False),
        "9.0": ("Office 2000", 1999, (9000, 9999), False),
        "8.0": ("Office 97", 1997, (8000, 8999), False),
    }
    
    # Office 组件映射
    OFFICE_COMPONENTS = {
        "Word": ["WINWORD.EXE", "Word.Application"],
        "Excel": ["EXCEL.EXE", "Excel.Application"],
        "PowerPoint": ["POWERPNT.EXE", "PowerPoint.Application"],
        "Outlook": ["OUTLOOK.EXE", "Outlook.Application"],
        "Access": ["MSACCESS.EXE", "Access.Application"],
        "Publisher": ["MSPUB.EXE", "Publisher.Application"],
        "OneNote": ["ONENOTE.EXE", "OneNote.Application"],
        "Visio": ["VISIO.EXE", "Visio.Application"],
        "Project": ["WINPROJ.EXE", "MSProject.Application"],
        "InfoPath": ["INFOPATH.EXE", "InfoPath.Application"],
    }
    
    @classmethod
    def detect_all_office_installations(cls) -> List[OfficeInstallation]:
        """检测所有Office安装"""
        installations = []
        
        try:
            # 1. 检测Click-to-Run版本 (Office 365, 2019+)
            c2r_installs = cls._detect_click_to_run_office()
            installations.extend(c2r_installs)
            
            # 2. 检测MSI版本 (传统安装)
            msi_installs = cls._detect_msi_office()
            installations.extend(msi_installs)
            
            # 3. 检测Mac版Office (通过Wine/CrossOver)
            mac_installs = cls._detect_mac_office()
            installations.extend(mac_installs)
            
            # 4. 检测便携版Office
            portable_installs = cls._detect_portable_office()
            installations.extend(portable_installs)
            
            # 5. 去重 (基于版本和安装路径)
            unique_installs = cls._deduplicate_installations(installations)
            
            return unique_installs
            
        except Exception as e:
            logger.error(f"检测Office安装失败: {e}")
            return []
    
    @classmethod
    def _detect_click_to_run_office(cls) -> List[OfficeInstallation]:
        """检测Click-to-Run版Office"""
        installations = []
        
        try:
            # Office 365/Click-to-Run注册表路径
            c2r_paths = [
                r"SOFTWARE\Microsoft\Office\ClickToRun",
                r"SOFTWARE\Microsoft\Office\ClickToRun\Configuration",
                r"SOFTWARE\Microsoft\Office\16.0\ClickToRun",
                r"SOFTWARE\Microsoft\Office\15.0\ClickToRun",
            ]
            
            for c2r_path in c2r_paths:
                if not WinAPI.registry_key_exists(winreg.HKEY_LOCAL_MACHINE, c2r_path):
                    continue
                
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, c2r_path) as key:
                        # 获取安装信息
                        version = WinAPI.get_registry_value(key, "", "VersionToReport", "")
                        product_id = WinAPI.get_registry_value(key, "", "ProductReleaseIds", "")
                        install_path = WinAPI.get_registry_value(key, "", "InstallPath", "")
                        
                        if version and install_path:
                            # 解析版本
                            version_display = cls._parse_office_version(version)
                            build_number = version.split('.')[1] if '.' in version else ""
                            
                            # 检测组件
                            components = cls._detect_office_components(install_path)
                            
                            # 检测预览处理器
                            preview_handlers = cls._detect_office_preview_handlers(version)
                            
                            installation = OfficeInstallation(
                                version=version.split('.')[0] if '.' in version else version,
                                display_name=version_display,
                                build_number=build_number,
                                edition=cls._parse_office_edition(product_id),
                                architecture="x64" if "64" in product_id else "x86",
                                install_path=install_path,
                                components=components,
                                is_click_to_run=True,
                                is_msi=False,
                                language=cls._detect_office_language(install_path),
                                has_preview_handlers=len(preview_handlers) > 0,
                                preview_handler_clsids=preview_handlers,
                            )
                            installations.append(installation)
                            
                except Exception as e:
                    logger.debug(f"检测Click-to-Run Office失败: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"检测Click-to-Run Office时发生错误: {e}")
        
        return installations
    
    @classmethod
    def _detect_msi_office(cls) -> List[OfficeInstallation]:
        """检测传统MSI安装版Office"""
        installations = []
        
        try:
            # Office版本列表 (包括未来版本)
            office_versions = ["17.0", "16.0", "15.0", "14.0", "12.0", "11.0", "10.0", "9.0"]
            
            for version in office_versions:
                # 检查是否安装
                reg_path = rf"SOFTWARE\Microsoft\Office\{version}"
                if not WinAPI.registry_key_exists(winreg.HKEY_LOCAL_MACHINE, reg_path):
                    continue
                
                try:
                    # 获取安装路径
                    install_path = None
                    for component in ["Word", "Excel", "PowerPoint"]:
                        comp_path = rf"{reg_path}\{component}\InstallRoot"
                        try:
                            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, comp_path) as key:
                                path = WinAPI.get_registry_value(key, "", "Path", "")
                                if path and os.path.exists(path):
                                    install_path = os.path.dirname(path)
                                    break
                        except:
                            continue
                    
                    if not install_path:
                        # 尝试从Common路径获取
                        common_path = rf"{reg_path}\Common\InstallRoot"
                        try:
                            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, common_path) as key:
                                install_path = WinAPI.get_registry_value(key, "", "Path", "")
                        except:
                            continue
                    
                    if not install_path or not os.path.exists(install_path):
                        continue
                    
                    # 获取版本信息
                    try:
                        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{reg_path}\Common\ProductVersion") as key:
                            build_number = WinAPI.get_registry_value(key, "", "LastProduct", "")
                    except:
                        build_number = ""
                    
                    # 检测组件
                    components = cls._detect_office_components(install_path)
                    
                    # 检测预览处理器
                    preview_handlers = cls._detect_office_preview_handlers(version)
                    
                    installation = OfficeInstallation(
                        version=version,
                        display_name=cls.OFFICE_VERSION_MAP.get(version, ("Unknown", "", (0, 0), False))[0],
                        build_number=build_number,
                        edition=cls._detect_msi_office_edition(version),
                        architecture=cls._detect_office_architecture(install_path),
                        install_path=install_path,
                        components=components,
                        is_click_to_run=False,
                        is_msi=True,
                        language=cls._detect_office_language(install_path),
                        has_preview_handlers=len(preview_handlers) > 0,
                        preview_handler_clsids=preview_handlers,
                    )
                    installations.append(installation)
                    
                except Exception as e:
                    logger.debug(f"检测MSI Office {version} 失败: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"检测MSI Office时发生错误: {e}")
        
        return installations
    
    @classmethod
    def _detect_mac_office(cls) -> List[OfficeInstallation]:
        """检测Mac版Office (通过兼容层)"""
        installations = []
        
        try:
            # 检查Wine/CrossOver安装
            wine_prefixes = [
                os.path.expanduser("~/.wine"),
                os.path.expanduser("~/Applications/CrossOver/Managed Applications"),
            ]
            
            for prefix in wine_prefixes:
                if os.path.exists(prefix):
                    # 在Wine前缀中查找Office
                    office_paths = [
                        os.path.join(prefix, "drive_c", "Program Files", "Microsoft Office"),
                        os.path.join(prefix, "drive_c", "Program Files (x86)", "Microsoft Office"),
                    ]
                    
                    for office_path in office_paths:
                        if os.path.exists(office_path):
                            # 检测Office版本
                            for version in ["Office16", "Office15", "Office14", "Office12", "Office11"]:
                                version_path = os.path.join(office_path, version)
                                if os.path.exists(version_path):
                                    installation = OfficeInstallation(
                                        version=version.replace("Office", "") + ".0",
                                        display_name=f"Office for Mac (via Wine)",
                                        build_number="",
                                        edition="Wine",
                                        architecture="x86",
                                        install_path=version_path,
                                        components=cls._detect_office_components(version_path),
                                        is_click_to_run=False,
                                        is_msi=True,
                                        language="en-US",
                                        has_preview_handlers=False,
                                        preview_handler_clsids=[],
                                    )
                                    installations.append(installation)
                                    break
                                    
        except Exception as e:
            logger.debug(f"检测Mac版Office失败: {e}")
        
        return installations
    
    @classmethod
    def _detect_portable_office(cls) -> List[OfficeInstallation]:
        """检测便携版Office"""
        installations = []
        
        try:
            # 常见便携版Office路径
            common_paths = [
                os.path.join(os.environ.get("APPDATA", ""), "PortableApps", "MicrosoftOffice"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "PortableApps", "MicrosoftOffice"),
                "D:\\PortableApps\\MicrosoftOffice",
                "E:\\PortableApps\\MicrosoftOffice",
            ]
            
            for base_path in common_paths:
                if os.path.exists(base_path):
                    # 查找Office可执行文件
                    for root, dirs, files in os.walk(base_path):
                        for file in files:
                            if file.lower() in ["winword.exe", "excel.exe", "powerpnt.exe"]:
                                install_path = os.path.dirname(root)
                                
                                # 尝试确定版本
                                version = cls._detect_office_version_from_binary(
                                    os.path.join(root, file)
                                )
                                
                                installation = OfficeInstallation(
                                    version=version or "16.0",
                                    display_name="Portable Office",
                                    build_number="",
                                    edition="Portable",
                                    architecture="x86",
                                    install_path=install_path,
                                    components=cls._detect_office_components(install_path),
                                    is_click_to_run=False,
                                    is_msi=False,
                                    language="en-US",
                                    has_preview_handlers=False,
                                    preview_handler_clsids=[],
                                )
                                installations.append(installation)
                                break
                                
        except Exception as e:
            logger.debug(f"检测便携版Office失败: {e}")
        
        return installations
    
    @classmethod
    def _detect_office_components(cls, install_path: str) -> List[str]:
        """检测已安装的Office组件"""
        components = []
        
        for comp_name, comp_info in cls.OFFICE_COMPONENTS.items():
            exe_name = comp_info[0]
            
            # 检查可执行文件是否存在
            exe_paths = [
                os.path.join(install_path, exe_name),
                os.path.join(install_path, "root", "Office16", exe_name),
                os.path.join(install_path, "Office16", exe_name),
                os.path.join(install_path, "Office15", exe_name),
                os.path.join(install_path, "Office14", exe_name),
                os.path.join(install_path, "Office12", exe_name),
            ]
            
            for exe_path in exe_paths:
                if os.path.exists(exe_path):
                    components.append(comp_name)
                    break
        
        return components
    
    @classmethod
    def _detect_office_preview_handlers(cls, version: str) -> List[str]:
        """检测Office预览处理器CLSID"""
        handlers = []
        
        try:
            # Office预览处理器注册表路径
            base_path = f"SOFTWARE\\Classes\\CLSID"
            
            # 已知的Office预览处理器模式
            office_patterns = [
                "{84F66100-FF7C-4fb4-B0C0-02CD7FB668FE}",  # Word
                "{00020827-0000-0000-C000-000000000046}",  # Excel
                "{62B4E1D9-7D6D-40b2-9B63-6B6D2606B33C}",  # PowerPoint
            ]
            
            for pattern in office_patterns:
                handler_path = f"{base_path}\\{pattern}"
                if WinAPI.registry_key_exists(winreg.HKEY_LOCAL_MACHINE, handler_path):
                    handlers.append(pattern)
                    
            # 查找版本特定的预览处理器
            version_key = f"SOFTWARE\\Microsoft\\Office\\{version}\\PreviewHandlers"
            if WinAPI.registry_key_exists(winreg.HKEY_LOCAL_MACHINE, version_key):
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, version_key) as key:
                        i = 0
                        while True:
                            try:
                                clsid = winreg.EnumKey(key, i)
                                handlers.append(clsid)
                                i += 1
                            except OSError:
                                break
                except:
                    pass
                    
        except Exception as e:
            logger.debug(f"检测Office预览处理器失败: {e}")
        
        return list(set(handlers))  # 去重
    
    @classmethod
    def _parse_office_version(cls, version_str: str) -> str:
        """解析Office版本字符串"""
        if not version_str:
            return "Unknown"
        
        # 版本号映射
        version_map = {
            "17.0": "Office 2028+",
            "16.0": "Office 2016/2019/2021/2024/365",
            "15.0": "Office 2013",
            "14.0": "Office 2010",
            "12.0": "Office 2007",
            "11.0": "Office 2003",
            "10.0": "Office XP",
            "9.0": "Office 2000",
        }
        
        main_version = version_str.split('.')[0] if '.' in version_str else version_str
        return version_map.get(main_version, f"Office {version_str}")
    
    @classmethod
    def _parse_office_edition(cls, product_id: str) -> str:
        """解析Office版本"""
        if not product_id:
            return "Unknown"
        
        edition_map = {
            "ProPlus": "Professional Plus",
            "ProfessionalPlus": "Professional Plus",
            "Professional": "Professional",
            "Standard": "Standard",
            "HomeBusiness": "Home & Business",
            "HomeStudent": "Home & Student",
            "O365ProPlus": "Microsoft 365 Apps",
            "O365Business": "Microsoft 365 Business",
        }
        
        for key, value in edition_map.items():
            if key in product_id:
                return value
        
        return "Unknown"
    
    @classmethod
    def _detect_msi_office_edition(cls, version: str) -> str:
        """检测MSI版Office版本"""
        try:
            # 尝试从注册表获取版本
            edition_keys = [
                rf"SOFTWARE\Microsoft\Office\{version}\Common\ProductVersion",
                rf"SOFTWARE\Microsoft\Office\{version}\Registration",
            ]
            
            for key_path in edition_keys:
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
                        # 尝试读取各种可能的键值
                        for name in ["ProductName", "ProductID", "Edition"]:
                            value = WinAPI.get_registry_value(key, "", name, "")
                            if value:
                                return value
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"检测MSI Office版本失败: {e}")
        
        return "Unknown"
    
    @classmethod
    def _detect_office_architecture(cls, install_path: str) -> str:
        """检测Office架构"""
        try:
            # 检查是否有64位可执行文件
            for exe_name in ["WINWORD.EXE", "EXCEL.EXE"]:
                exe_path = os.path.join(install_path, exe_name)
                if os.path.exists(exe_path):
                    # 检查PE头判断架构
                    with open(exe_path, 'rb') as f:
                        f.seek(0x3C)  # PE头偏移
                        pe_offset = int.from_bytes(f.read(4), 'little')
                        f.seek(pe_offset + 4)  # Machine字段
                        machine = int.from_bytes(f.read(2), 'little')
                        
                        if machine == 0x8664:  # AMD64
                            return "x64"
                        elif machine == 0x14c:  # I386
                            return "x86"
                        
        except:
            pass
        
        return "x86"  # 默认x86
    
    @classmethod
    def _detect_office_language(cls, install_path: str) -> str:
        """检测Office语言"""
        try:
            # 从路径中提取语言
            for lang_code in ["1033", "2052", "1041", "1042", "1036", "1031"]:
                if lang_code in install_path:
                    # 语言代码映射
                    lang_map = {
                        "1033": "en-US",  # 英语(美国)
                        "2052": "zh-CN",  # 简体中文
                        "1041": "ja-JP",  # 日语
                        "1042": "ko-KR",  # 韩语
                        "1036": "fr-FR",  # 法语
                        "1031": "de-DE",  # 德语
                    }
                    return lang_map.get(lang_code, "en-US")
                    
        except:
            pass
        
        return "en-US"
    
    @classmethod
    def _detect_office_version_from_binary(cls, exe_path: str) -> Optional[str]:
        """从可执行文件检测Office版本"""
        try:
            import pefile
            
            pe = pefile.PE(exe_path)
            
            # 检查版本信息资源
            if hasattr(pe, 'VS_VERSIONINFO'):
                for entry in pe.FileInfo[0]:
                    if hasattr(entry, 'StringTable'):
                        for st in entry.StringTable:
                            for str_entry in st.entries.items():
                                if "FileVersion" in str_entry[0]:
                                    version_str = str_entry[1]
                                    # 解析版本号
                                    parts = version_str.split('.')
                                    if len(parts) >= 2:
                                        return f"{parts[0]}.0"
                                        
        except ImportError:
            # pefile 不可用，使用简单检测
            try:
                with open(exe_path, 'rb') as f:
                    content = f.read(1000)
                    
                    # 搜索版本模式
                    import re
                    patterns = [
                        rb"Office (\d+)",
                        rb"(\d+)\.0\.\d+",
                    ]
                    
                    for pattern in patterns:
                        match = re.search(pattern, content)
                        if match:
                            return f"{match.group(1)}.0"
                            
            except:
                pass
        
        return None
    
    @classmethod
    def _deduplicate_installations(cls, installations: List[OfficeInstallation]) -> List[OfficeInstallation]:
        """去重Office安装"""
        unique_installs = []
        seen_paths = set()
        
        for install in installations:
            # 规范化路径
            norm_path = os.path.normpath(install.install_path).lower()
            
            if norm_path not in seen_paths:
                seen_paths.add(norm_path)
                unique_installs.append(install)
        
        # 按版本排序 (新版本在前)
        unique_installs.sort(
            key=lambda x: float(x.version) if x.version.replace('.', '').isdigit() else 0,
            reverse=True
        )
        
        return unique_installs


# ============================================================================
# 预览处理器检测器
# ============================================================================

class PreviewHandlerDetector:
    """预览处理器检测器"""
    
    # 已知预览处理器模式
    KNOWN_HANDLER_PATTERNS = {
        PreviewHandlerType.OFFICE_WORD: [
            "Word", "DOC", "Document", "WinWord",
        ],
        PreviewHandlerType.OFFICE_EXCEL: [
            "Excel", "XLS", "Workbook", "Spreadsheet",
        ],
        PreviewHandlerType.OFFICE_POWERPOINT: [
            "PowerPoint", "PPT", "Presentation", "Slide",
        ],
        PreviewHandlerType.OFFICE_VISIO: [
            "Visio", "VSD", "Drawing",
        ],
        PreviewHandlerType.OFFICE_PROJECT: [
            "Project", "MPP",
        ],
        PreviewHandlerType.ADOBE_PDF: [
            "Adobe", "PDF", "Acrobat",
        ],
        PreviewHandlerType.WINDOWS_PDF: [
            "Windows PDF", "Microsoft PDF",
        ],
        PreviewHandlerType.IMAGE: [
            "Photo", "Image", "Picture", "JPEG", "PNG", "GIF", "BMP",
        ],
        PreviewHandlerType.TEXT: [
            "Text", "Notepad", "Source", "Code", "XML", "JSON",
        ],
        PreviewHandlerType.MEDIA: [
            "Media", "Video", "Audio", "Movie", "MP4", "MP3",
        ],
        PreviewHandlerType.ARCHIVE: [
            "Zip", "RAR", "Archive", "7-Zip",
        ],
        PreviewHandlerType.CODE: [
            "Code", "Source", "Developer",
        ],
        PreviewHandlerType.EMAIL: [
            "Outlook", "Email", "Mail", "Message",
        ],
        PreviewHandlerType.WEB: [
            "HTML", "Web", "Browser", "Internet",
        ],
    }
    
    @classmethod
    def detect_all_preview_handlers(cls) -> List[PreviewHandlerInfo]:
        """检测所有预览处理器"""
        handlers = []
        
        try:
            # 1. 从注册表枚举预览处理器
            preview_handlers = cls._enumerate_registry_handlers()
            handlers.extend(preview_handlers)
            
            # 2. 检测扩展名关联的处理器
            extension_handlers = cls._detect_extension_handlers()
            handlers.extend(extension_handlers)
            
            # 3. 检测ProgID关联的处理器
            progid_handlers = cls._detect_progid_handlers()
            handlers.extend(progid_handlers)
            
            # 4. 去重和合并
            unique_handlers = cls._deduplicate_handlers(handlers)
            
            # 5. 验证处理器可用性
            verified_handlers = cls._verify_handlers(unique_handlers)
            
            return verified_handlers
            
        except Exception as e:
            logger.error(f"检测预览处理器失败: {e}")
            return []
    
    @classmethod
    def _enumerate_registry_handlers(cls) -> List[PreviewHandlerInfo]:
        """从注册表枚举预览处理器"""
        handlers = []
        
        try:
            # 主要注册表路径
            registry_paths = [
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\PreviewHandlers",
                r"SOFTWARE\Classes\CLSID",
            ]
            
            for reg_path in registry_paths:
                try:
                    if reg_path.endswith("PreviewHandlers"):
                        handlers.extend(cls._scan_preview_handlers_key(reg_path))
                    else:
                        handlers.extend(cls._scan_clsid_key(reg_path))
                except Exception as e:
                    logger.debug(f"扫描注册表路径 {reg_path} 失败: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"枚举注册表处理器失败: {e}")
        
        return handlers
    
    @classmethod
    def _scan_preview_handlers_key(cls, key_path: str) -> List[PreviewHandlerInfo]:
        """扫描PreviewHandlers注册表键"""
        handlers = []
        
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
                i = 0
                while True:
                    try:
                        clsid = winreg.EnumKey(key, i)
                        
                        # 打开子键获取名称
                        try:
                            with winreg.OpenKey(key, clsid) as subkey:
                                name, _ = winreg.QueryValueEx(subkey, "")
                                
                                # 检测处理器类型
                                handler_type = cls._detect_handler_type(name, clsid)
                                
                                # 检测支持的扩展名
                                extensions = cls._detect_handler_extensions(clsid)
                                
                                handler = PreviewHandlerInfo(
                                    clsid=clsid,
                                    name=name,
                                    handler_type=handler_type,
                                    file_extensions=extensions,
                                    priority=100 - i,  # 前面的优先级高
                                )
                                handlers.append(handler)
                                
                        except Exception as e:
                            logger.debug(f"处理CLSID {clsid} 失败: {e}")
                        
                        i += 1
                    except OSError:
                        break
                        
        except Exception as e:
            logger.debug(f"扫描PreviewHandlers键失败: {e}")
        
        return handlers
    
    @classmethod
    def _scan_clsid_key(cls, key_path: str) -> List[PreviewHandlerInfo]:
        """扫描CLSID注册表键，查找预览处理器"""
        handlers = []
        
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key_path) as key:
                i = 0
                while True:
                    try:
                        clsid = winreg.EnumKey(key, i)
                        
                        # 检查是否是预览处理器
                        if cls._is_preview_handler_clsid(clsid):
                            try:
                                # 获取处理器信息
                                handler_info = cls._get_clsid_handler_info(clsid)
                                if handler_info:
                                    handlers.append(handler_info)
                            except Exception as e:
                                logger.debug(f"获取CLSID {clsid} 信息失败: {e}")
                        
                        i += 1
                    except OSError:
                        break
                        
        except Exception as e:
            logger.debug(f"扫描CLSID键失败: {e}")
        
        return handlers
    
    @classmethod
    def _is_preview_handler_clsid(cls, clsid: str) -> bool:
        """检查CLSID是否是预览处理器"""
        try:
            # 检查是否有PreviewHandler接口
            handler_key = f"CLSID\\{clsid}"
            
            # 检查是否实现了IPreviewHandler接口
            interface_key = f"{handler_key}\\Implemented Categories\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            if WinAPI.registry_key_exists(winreg.HKEY_CLASSES_ROOT, interface_key):
                return True
            
            # 检查是否有PreviewHandler注册表项
            preview_key = f"{handler_key}\\shellex\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            if WinAPI.registry_key_exists(winreg.HKEY_CLASSES_ROOT, preview_key):
                return True
                
        except:
            pass
        
        return False
    
    @classmethod
    def _get_clsid_handler_info(cls, clsid: str) -> Optional[PreviewHandlerInfo]:
        """获取CLSID的处理器信息"""
        try:
            handler_key = f"CLSID\\{clsid}"
            
            # 获取处理器名称
            name = ""
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, handler_key) as key:
                    name, _ = winreg.QueryValueEx(key, "")
            except:
                pass
            
            # 获取ProgID
            progid = ""
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, f"{handler_key}\\ProgID") as key:
                    progid, _ = winreg.QueryValueEx(key, "")
            except:
                pass
            
            # 检测处理器类型
            handler_type = cls._detect_handler_type(name, clsid)
            
            # 检测支持的扩展名
            extensions = cls._detect_handler_extensions(clsid)
            
            if not extensions and progid:
                # 尝试从ProgID获取扩展名
                extensions = cls._get_extensions_from_progid(progid)
            
            return PreviewHandlerInfo(
                clsid=clsid,
                name=name or f"Unknown Handler ({clsid})",
                handler_type=handler_type,
                file_extensions=extensions,
                progid=progid,
                priority=50,  # 默认优先级
            )
            
        except Exception as e:
            logger.debug(f"获取CLSID处理器信息失败: {e}")
            return None
    
    @classmethod
    def _detect_extension_handlers(cls) -> List[PreviewHandlerInfo]:
        """检测扩展名关联的处理器"""
        handlers = []
        
        try:
            # 常见扩展名列表
            common_extensions = [
                # Office文档
                '.doc', '.docx', '.docm', '.dot', '.dotx',
                '.xls', '.xlsx', '.xlsm', '.xlt', '.xltx',
                '.ppt', '.pptx', '.pptm', '.pot', '.potx',
                '.vsd', '.vsdx', '.mpp', '.mppx',
                
                # PDF和图像
                '.pdf', '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif',
                
                # 文本和代码
                '.txt', '.xml', '.json', '.html', '.htm', '.css', '.js',
                '.py', '.java', '.cpp', '.cs', '.php',
                
                # 媒体文件
                '.mp3', '.wav', '.mp4', '.avi', '.mkv', '.mov',
                
                # 压缩文件
                '.zip', '.rar', '.7z', '.tar', '.gz',
            ]
            
            for ext in common_extensions:
                handler = cls._get_handler_for_extension(ext)
                if handler:
                    handlers.append(handler)
                    
        except Exception as e:
            logger.debug(f"检测扩展名处理器失败: {e}")
        
        return handlers
    
    @classmethod
    def _get_handler_for_extension(cls, extension: str) -> Optional[PreviewHandlerInfo]:
        """获取扩展名关联的处理器"""
        try:
            # 检查扩展名是否有关联的预览处理器
            ext_key = f"{extension}\\shellex\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
            
            if WinAPI.registry_key_exists(winreg.HKEY_CLASSES_ROOT, ext_key):
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, ext_key) as key:
                    clsid, _ = winreg.QueryValueEx(key, "")
                
                # 获取处理器信息
                handler = cls._get_clsid_handler_info(clsid)
                if handler:
                    # 确保扩展名在列表中
                    if extension not in handler.file_extensions:
                        handler.file_extensions.append(extension)
                    return handler
                    
        except Exception as e:
            logger.debug(f"获取扩展名 {extension} 的处理器失败: {e}")
        
        return None
    
    @classmethod
    def _detect_progid_handlers(cls) -> List[PreviewHandlerInfo]:
        """检测ProgID关联的处理器"""
        handlers = []
        
        try:
            # 常见ProgID模式
            progid_patterns = [
                # Office ProgIDs
                "Word.Document", "Excel.Sheet", "PowerPoint.Show",
                "Visio.Drawing", "MSProject.Project",
                
                # 其他ProgIDs
                "AcroExch.Document", "Paint.Picture", "WindowsMediaPlayer",
                "WinRAR.ZIP", "7-Zip.Archive",
            ]
            
            for pattern in progid_patterns:
                handler = cls._get_handler_for_progid(pattern)
                if handler:
                    handlers.append(handler)
                    
        except Exception as e:
            logger.debug(f"检测ProgID处理器失败: {e}")
        
        return handlers
    
    @classmethod
    def _get_handler_for_progid(cls, progid: str) -> Optional[PreviewHandlerInfo]:
        """获取ProgID关联的处理器"""
        try:
            # 检查ProgID是否有关联的CLSID
            progid_key = f"{progid}\\CLSID"
            
            if WinAPI.registry_key_exists(winreg.HKEY_CLASSES_ROOT, progid_key):
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid_key) as key:
                    clsid, _ = winreg.QueryValueEx(key, "")
                
                # 检查是否是预览处理器
                if cls._is_preview_handler_clsid(clsid):
                    handler = cls._get_clsid_handler_info(clsid)
                    if handler:
                        handler.progid = progid
                        return handler
                        
        except Exception as e:
            logger.debug(f"获取ProgID {progid} 的处理器失败: {e}")
        
        return None
    
    @classmethod
    def _detect_handler_type(cls, name: str, clsid: str) -> PreviewHandlerType:
        """检测处理器类型"""
        if not name:
            return PreviewHandlerType.UNKNOWN
        
        name_lower = name.lower()
        
        # 检查已知模式
        for handler_type, patterns in cls.KNOWN_HANDLER_PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in name_lower:
                    return handler_type
        
        # 检查CLSID模式
        clsid_lower = clsid.lower()
        
        # Office处理器
        if "84f66100" in clsid_lower or "word" in name_lower:
            return PreviewHandlerType.OFFICE_WORD
        elif "00020827" in clsid_lower or "excel" in name_lower:
            return PreviewHandlerType.OFFICE_EXCEL
        elif "62b4e1d9" in clsid_lower or "powerpoint" in name_lower:
            return PreviewHandlerType.OFFICE_POWERPOINT
        
        # PDF处理器
        elif "dc6efb56" in clsid_lower or "pdf" in name_lower:
            if "adobe" in name_lower or "acro" in name_lower:
                return PreviewHandlerType.ADOBE_PDF
            else:
                return PreviewHandlerType.WINDOWS_PDF
        
        # 图像处理器
        elif "d3b1db73" in clsid_lower or "image" in name_lower or "photo" in name_lower:
            return PreviewHandlerType.IMAGE
        
        # 文本处理器
        elif "4a1e3510" in clsid_lower or "text" in name_lower or "notepad" in name_lower:
            return PreviewHandlerType.TEXT
        
        return PreviewHandlerType.UNKNOWN
    
    @classmethod
    def _detect_handler_extensions(cls, clsid: str) -> List[str]:
        """检测处理器支持的扩展名"""
        extensions = []
        
        try:
            # 方法1: 从关联的扩展名查找
            handler_key = f"CLSID\\{clsid}"
            
            # 检查Handler的关联
            assoc_key = f"{handler_key}\\File Extensions"
            if WinAPI.registry_key_exists(winreg.HKEY_CLASSES_ROOT, assoc_key):
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, assoc_key) as key:
                    i = 0
                    while True:
                        try:
                            ext = winreg.EnumKey(key, i)
                            if ext.startswith("."):
                                extensions.append(ext.lower())
                            i += 1
                        except OSError:
                            break
            
            # 方法2: 从ProgID查找
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, f"{handler_key}\\ProgID") as key:
                    progid, _ = winreg.QueryValueEx(key, "")
                    progid_extensions = cls._get_extensions_from_progid(progid)
                    extensions.extend(progid_extensions)
            except:
                pass
                
            # 方法3: 反向查找注册表
            if not extensions:
                extensions = cls._find_extensions_by_clsid(clsid)
                
        except Exception as e:
            logger.debug(f"检测处理器扩展名失败: {e}")
        
        # 去重
        return list(set(extensions))
    
    @classmethod
    def _get_extensions_from_progid(cls, progid: str) -> List[str]:
        """从ProgID获取扩展名"""
        extensions = []
        
        try:
            # 查找所有关联此ProgID的扩展名
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "") as root_key:
                i = 0
                while True:
                    try:
                        key_name = winreg.EnumKey(root_key, i)
                        
                        # 检查是否是扩展名
                        if key_name.startswith("."):
                            try:
                                with winreg.OpenKey(root_key, key_name) as ext_key:
                                    # 检查是否关联到此ProgID
                                    try:
                                        ext_progid, _ = winreg.QueryValueEx(ext_key, "")
                                        if ext_progid == progid:
                                            extensions.append(key_name.lower())
                                    except:
                                        pass
                            except:
                                pass
                        
                        i += 1
                    except OSError:
                        break
                        
        except Exception as e:
            logger.debug(f"从ProgID获取扩展名失败: {e}")
        
        return extensions
    
    @classmethod
    def _find_extensions_by_clsid(cls, clsid: str) -> List[str]:
        """通过CLSID查找扩展名"""
        extensions = []
        
        try:
            # 扫描所有扩展名
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "") as root_key:
                i = 0
                while True:
                    try:
                        key_name = winreg.EnumKey(root_key, i)
                        
                        # 检查是否是扩展名
                        if key_name.startswith("."):
                            try:
                                # 检查扩展名是否有预览处理器
                                preview_key = f"{key_name}\\shellex\\{{8895b1c6-b41f-4c1c-a562-0d564250836f}}"
                                if WinAPI.registry_key_exists(winreg.HKEY_CLASSES_ROOT, preview_key):
                                    with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, preview_key) as preview_subkey:
                                        handler_clsid, _ = winreg.QueryValueEx(preview_subkey, "")
                                        if handler_clsid == clsid:
                                            extensions.append(key_name.lower())
                            except:
                                pass
                        
                        i += 1
                    except OSError:
                        break
                        
        except Exception as e:
            logger.debug(f"通过CLSID查找扩展名失败: {e}")
        
        return extensions
    
    @classmethod
    def _deduplicate_handlers(cls, handlers: List[PreviewHandlerInfo]) -> List[PreviewHandlerInfo]:
        """去重处理器"""
        unique_handlers = []
        seen_clsids = set()
        
        for handler in handlers:
            if handler.clsid not in seen_clsids:
                seen_clsids.add(handler.clsid)
                unique_handlers.append(handler)
        
        return unique_handlers
    
    @classmethod
    def _verify_handlers(cls, handlers: List[PreviewHandlerInfo]) -> List[PreviewHandlerInfo]:
        """验证处理器可用性"""
        verified_handlers = []
        
        # 使用线程池并行验证
        with ThreadPoolExecutor(max_workers=4) as executor:
            # 提交验证任务
            future_to_handler = {
                executor.submit(cls._verify_single_handler, handler): handler
                for handler in handlers[:20]  # 限制验证数量，避免耗时过长
            }
            
            # 收集结果
            for future in as_completed(future_to_handler):
                handler = future_to_handler[future]
                try:
                    result = future.result(timeout=5.0)
                    if result:
                        verified_handlers.append(result)
                except Exception as e:
                    logger.debug(f"验证处理器 {handler.clsid} 失败: {e}")
                    # 仍然添加，但标记为不可用
                    handler.is_available = False
                    verified_handlers.append(handler)
        
        # 添加未验证的处理器（标记为未验证）
        for handler in handlers[20:]:
            handler.is_available = False
            verified_handlers.append(handler)
        
        return verified_handlers
    
    @classmethod
    def _verify_single_handler(cls, handler: PreviewHandlerInfo) -> Optional[PreviewHandlerInfo]:
        """验证单个处理器"""
        try:
            # 初始化COM
            pythoncom.CoInitialize()
            
            try:
                # 尝试创建COM对象
                com_obj = pythoncom.CoCreateInstance(
                    handler.clsid,
                    None,
                    pythoncom.CLSCTX_INPROC_SERVER | pythoncom.CLSCTX_LOCAL_SERVER,
                    InterfaceGUIDs.IID_IPreviewHandler
                )
                
                # 检查支持的初始化方法
                init_methods = cls._detect_init_methods(com_obj)
                handler.init_methods = init_methods
                
                # 标记为可用
                handler.is_available = True
                handler.last_verified = time.time()
                
                return handler
                
            except pythoncom.com_error as e:
                logger.debug(f"创建COM对象失败 {handler.clsid}: {e}")
                handler.is_available = False
                return handler
            except Exception as e:
                logger.debug(f"验证处理器失败 {handler.clsid}: {e}")
                handler.is_available = False
                return handler
            finally:
                pythoncom.CoUninitialize()
                
        except Exception as e:
            logger.debug(f"验证处理器时发生异常 {handler.clsid}: {e}")
            handler.is_available = False
            return handler


# ============================================================================
# 缓存管理器
# ============================================================================

class CacheManager:
    """缓存管理器"""
    
    def __init__(self, app_name: str = "FileManager"):
        self.app_name = app_name
        
        # 缓存目录
        self.cache_dir = Path(os.path.expanduser("~")) / f".{app_name.lower()}_cache"
        self.cache_dir.mkdir(exist_ok=True)
        
        # 缓存文件
        self.fingerprint_file = self.cache_dir / "system_fingerprint.json"
        self.handlers_file = self.cache_dir / "preview_handlers.json"
        self.office_file = self.cache_dir / "office_installations.json"
        self.settings_file = self.cache_dir / "settings.json"
        
        # 缓存数据
        self.system_fingerprint: Optional[SystemFingerprint] = None
        self.preview_handlers: List[PreviewHandlerInfo] = []
        self.office_installations: List[OfficeInstallation] = []
        self.settings: Dict[str, Any] = {}
        
        # 缓存状态
        self.cache_valid = False
        self.last_check = 0.0
        
    def initialize(self) -> bool:
        """初始化缓存管理器"""
        logger.info("初始化缓存管理器...")
        
        try:
            # 1. 检查缓存文件是否存在
            if not self._cache_files_exist():
                logger.info("缓存文件不存在，需要重新检测")
                return False
            
            # 2. 加载缓存
            if not self._load_all_cache():
                logger.info("加载缓存失败")
                return False
            
            # 3. 验证缓存有效性
            if not self._validate_cache():
                logger.info("缓存验证失败")
                return False
            
            # 4. 检查缓存新鲜度（7天）
            if self._is_cache_stale():
                logger.info("缓存已过期")
                return False
            
            logger.info("缓存初始化成功")
            self.cache_valid = True
            return True
            
        except Exception as e:
            logger.error(f"初始化缓存管理器失败: {e}")
            return False
    
    def _cache_files_exist(self) -> bool:
        """检查缓存文件是否存在"""
        required_files = [
            self.fingerprint_file,
            self.handlers_file,
            self.office_file,
        ]
        
        for file in required_files:
            if not file.exists():
                return False
        
        return True
    
    def _load_all_cache(self) -> bool:
        """加载所有缓存"""
        try:
            # 加载系统指纹
            if not self._load_fingerprint():
                return False
            
            # 加载预览处理器
            if not self._load_preview_handlers():
                return False
            
            # 加载Office安装信息
            if not self._load_office_installations():
                return False
            
            # 加载设置（可选）
            self._load_settings()
            
            return True
            
        except Exception as e:
            logger.error(f"加载缓存失败: {e}")
            return False
    
    def _load_fingerprint(self) -> bool:
        """加载系统指纹"""
        try:
            with open(self.fingerprint_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.system_fingerprint = SystemFingerprint.from_dict(data)
                return True
        except Exception as e:
            logger.error(f"加载系统指纹失败: {e}")
            return False
    
    def _load_preview_handlers(self) -> bool:
        """加载预览处理器"""
        try:
            with open(self.handlers_file, 'r', encoding='utf-8') as f:
                data_list = json.load(f)
                self.preview_handlers = [
                    PreviewHandlerInfo.from_dict(item)
                    for item in data_list
                ]
                return True
        except Exception as e:
            logger.error(f"加载预览处理器失败: {e}")
            return False
    
    def _load_office_installations(self) -> bool:
        """加载Office安装信息"""
        try:
            with open(self.office_file, 'r', encoding='utf-8') as f:
                data_list = json.load(f)
                self.office_installations = [
                    OfficeInstallation.from_dict(item)
                    for item in data_list
                ]
                return True
        except Exception as e:
            logger.error(f"加载Office安装信息失败: {e}")
            return False
    
    def _load_settings(self):
        """加载设置"""
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    self.settings = json.load(f)
        except Exception as e:
            logger.debug(f"加载设置失败: {e}")
            self.settings = {}
    
    def _validate_cache(self) -> bool:
        """验证缓存有效性"""
        if not self.system_fingerprint:
            return False
        
        # 检查必要字段
        if not all([
            self.system_fingerprint.windows_version,
            self.system_fingerprint.system_hash,
        ]):
            return False
        
        return True
    
    def _is_cache_stale(self) -> bool:
        """检查缓存是否过期"""
        if not self.system_fingerprint:
            return True
        
        # 缓存有效期（7天）
        CACHE_TTL = 7 * 24 * 60 * 60  # 秒
        
        current_time = time.time()
        cache_age = current_time - self.system_fingerprint.last_modified
        
        return cache_age > CACHE_TTL
    
    def save_cache(
        self,
        fingerprint: SystemFingerprint,
        handlers: List[PreviewHandlerInfo],
        office_installs: List[OfficeInstallation]
    ) -> bool:
        """保存缓存"""
        try:
            # 更新指纹时间
            fingerprint.last_modified = time.time()
            fingerprint.detection_time = time.time()
            
            # 保存系统指纹
            with open(self.fingerprint_file, 'w', encoding='utf-8') as f:
                json.dump(fingerprint.to_dict(), f, indent=2, ensure_ascii=False)
            
            # 保存预览处理器
            handlers_data = [handler.to_dict() for handler in handlers]
            with open(self.handlers_file, 'w', encoding='utf-8') as f:
                json.dump(handlers_data, f, indent=2, ensure_ascii=False)
            
            # 保存Office安装信息
            office_data = [install.to_dict() for install in office_installs]
            with open(self.office_file, 'w', encoding='utf-8') as f:
                json.dump(office_data, f, indent=2, ensure_ascii=False)
            
            # 更新内存缓存
            self.system_fingerprint = fingerprint
            self.preview_handlers = handlers
            self.office_installations = office_installs
            self.cache_valid = True
            
            logger.info("缓存保存成功")
            return True
            
        except Exception as e:
            logger.error(f"保存缓存失败: {e}")
            return False
    
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """保存设置"""
        try:
            self.settings = settings
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"保存设置失败: {e}")
            return False
    
    def get_extension_map(self) -> Dict[str, List[PreviewHandlerInfo]]:
        """获取扩展名映射表"""
        extension_map = {}
        
        for handler in self.preview_handlers:
            if not handler.is_available:
                continue
                
            for ext in handler.file_extensions:
                if ext not in extension_map:
                    extension_map[ext] = []
                
                # 按优先级排序
                extension_map[ext].append(handler)
                extension_map[ext].sort(key=lambda x: x.priority, reverse=True)
        
        return extension_map
    
    def clear_cache(self) -> bool:
        """清除缓存"""
        try:
            for file in [
                self.fingerprint_file,
                self.handlers_file,
                self.office_file,
                self.settings_file,
            ]:
                if file.exists():
                    file.unlink()
            
            self.system_fingerprint = None
            self.preview_handlers = []
            self.office_installations = []
            self.settings = {}
            self.cache_valid = False
            
            logger.info("缓存已清除")
            return True
            
        except Exception as e:
            logger.error(f"清除缓存失败: {e}")
            return False


# ============================================================================
# 预览管理器主类
# ============================================================================

class PreviewManager(QObject):
    """预览管理器 - 主控制器"""
    
    # 信号
    detection_started = Signal()
    detection_progress = Signal(int, str)  # 进度, 消息
    detection_finished = Signal(bool, str)  # 成功, 消息
    cache_loaded = Signal()
    cache_updated = Signal()
    preview_ready = Signal(str)  # 文件路径
    preview_error = Signal(str, str)  # 文件路径, 错误消息
    
    def __init__(self, app_name: str = "FileManager"):
        super().__init__()
        self.app_name = app_name
        
        # 组件
        self.cache_manager = CacheManager(app_name)
        self.detector = PreviewHandlerDetector()
        self.office_detector = OfficeDetector()
        
        # 状态
        self.is_detecting = False
        self.is_initialized = False
        self.current_file: Optional[str] = None
        self.current_handler: Optional[PreviewHandlerInfo] = None
        
        # 数据
        self.system_fingerprint: Optional[SystemFingerprint] = None
        self.preview_handlers: List[PreviewHandlerInfo] = []
        self.office_installations: List[OfficeInstallation] = []
        self.extension_map: Dict[str, List[PreviewHandlerInfo]] = {}
        
        # 线程
        self.detection_thread: Optional[QThread] = None
        self.preview_thread: Optional[QThread] = None
        
        # COM 初始化状态
        self.com_initialized = False
        
        logger.info(f"预览管理器初始化: {app_name}")
    
    def initialize(self) -> bool:
        """初始化管理器"""
        logger.info("开始初始化预览管理器...")
        
        try:
            # 1. 初始化COM（主线程）
            self._initialize_com()
            
            # 2. 尝试加载缓存
            if self.cache_manager.initialize():
                logger.info("缓存加载成功")
                
                # 从缓存加载数据
                self.system_fingerprint = self.cache_manager.system_fingerprint
                self.preview_handlers = self.cache_manager.preview_handlers
                self.office_installations = self.cache_manager.office_installations
                self.extension_map = self.cache_manager.get_extension_map()
                
                self.is_initialized = True
                self.cache_loaded.emit()
                
                logger.info(f"已加载 {len(self.preview_handlers)} 个预览处理器")
                logger.info(f"已加载 {len(self.office_installations)} 个Office安装")
                logger.info(f"已映射 {len(self.extension_map)} 种扩展名")
                
                return True
            else:
                logger.info("缓存不存在或无效，开始系统检测...")
                
                # 3. 在后台执行系统检测
                self.start_detection()
                return False
                
        except Exception as e:
            logger.error(f"初始化预览管理器失败: {e}")
            return False
    
    def _initialize_com(self):
        """初始化COM"""
        try:
            pythoncom.CoInitialize()
            self.com_initialized = True
            logger.info("COM初始化成功")
        except Exception as e:
            logger.warning(f"COM初始化失败: {e}")
            self.com_initialized = False
    
    def start_detection(self):
        """开始系统检测"""
        if self.is_detecting:
            logger.warning("检测已在运行")
            return
        
        logger.info("启动系统检测...")
        
        # 创建检测线程
        self.detection_thread = DetectionThread(self)
        self.detection_thread.detection_complete.connect(self._on_detection_complete)
        self.detection_thread.start()
        
        self.is_detecting = True
        self.detection_started.emit()
    
    def _on_detection_complete(self, success: bool, message: str):
        """检测完成回调"""
        self.is_detecting = False
        
        if success:
            logger.info("系统检测完成")
            
            # 更新数据
            self.system_fingerprint = self.detection_thread.fingerprint
            self.preview_handlers = self.detection_thread.handlers
            self.office_installations = self.detection_thread.office_installs
            self.extension_map = self.cache_manager.get_extension_map()
            
            # 保存缓存
            self.cache_manager.save_cache(
                self.system_fingerprint,
                self.preview_handlers,
                self.office_installations
            )
            
            self.is_initialized = True
            self.cache_updated.emit()
        
        # 清理线程
        if self.detection_thread:
            self.detection_thread.quit()
            self.detection_thread.wait()
            self.detection_thread = None
        
        self.detection_finished.emit(success, message)
    
    def preview_file(self, file_path: str, preview_widget: QWidget) -> bool:
        """预览文件"""
        if not self.is_initialized:
            logger.error("预览管理器未初始化")
            return False
        
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return False
        
        # 获取文件扩展名
        ext = os.path.splitext(file_path)[1].lower()
        if not ext:
            logger.error(f"文件无扩展名: {file_path}")
            return False
        
        # 查找处理器
        handlers = self.extension_map.get(ext, [])
        if not handlers:
            logger.warning(f"无可用预览处理器: {ext}")
            return False
        
        # 选择最高优先级的可用处理器
        for handler in handlers:
            if handler.is_available:
                return self._create_preview(file_path, handler, preview_widget)
        
        logger.warning(f"无可用预览处理器: {ext}")
        return False
    
    def _create_preview(
        self, 
        file_path: str, 
        handler: PreviewHandlerInfo,
        preview_widget: QWidget
    ) -> bool:
        """创建预览"""
        try:
            # 设置当前文件和处理器
            self.current_file = file_path
            self.current_handler = handler
            
            # 在后台线程中创建预览
            self.preview_thread = PreviewThread(file_path, handler, preview_widget)
            self.preview_thread.preview_created.connect(self._on_preview_created)
            self.preview_thread.preview_error.connect(self._on_preview_error)
            self.preview_thread.start()
            
            return True
            
        except Exception as e:
            logger.error(f"创建预览失败: {e}")
            self.preview_error.emit(file_path, str(e))
            return False
    
    def _on_preview_created(self, file_path: str):
        """预览创建成功"""
        self.preview_ready.emit(file_path)
        
        # 清理线程
        if self.preview_thread:
            self.preview_thread.quit()
            self.preview_thread.wait()
            self.preview_thread = None
    
    def _on_preview_error(self, file_path: str, error_msg: str):
        """预览创建失败"""
        self.preview_error.emit(file_path, error_msg)
        
        # 清理线程
        if self.preview_thread:
            self.preview_thread.quit()
            self.preview_thread.wait()
            self.preview_thread = None
    
    def get_handler_for_extension(self, extension: str) -> Optional[PreviewHandlerInfo]:
        """获取扩展名的处理器"""
        if not self.is_initialized:
            return None
        
        handlers = self.extension_map.get(extension.lower(), [])
        if handlers:
            return handlers[0]  # 最高优先级
        
        return None
    
    def get_supported_extensions(self) -> List[str]:
        """获取支持的扩展名列表"""
        if not self.is_initialized:
            return []
        
        return sorted(list(self.extension_map.keys()))
    
    def get_office_info(self) -> Dict[str, Any]:
        """获取Office信息"""
        if not self.is_initialized or not self.office_installations:
            return {"installed": False}
        
        # 获取最新版本的Office
        latest_office = max(
            self.office_installations,
            key=lambda x: float(x.version) if x.version.replace('.', '').isdigit() else 0
        )
        
        return {
            "installed": True,
            "version": latest_office.display_name,
            "build": latest_office.build_number,
            "edition": latest_office.edition,
            "architecture": latest_office.architecture,
            "components": latest_office.components,
            "has_preview": latest_office.has_preview_handlers,
        }
    
    def cleanup(self):
        """清理资源"""
        logger.info("清理预览管理器资源...")
        
        # 停止线程
        if self.detection_thread and self.detection_thread.isRunning():
            self.detection_thread.quit()
            self.detection_thread.wait()
        
        if self.preview_thread and self.preview_thread.isRunning():
            self.preview_thread.quit()
            self.preview_thread.wait()
        
        # 清理COM
        if self.com_initialized:
            try:
                pythoncom.CoUninitialize()
                self.com_initialized = False
            except:
                pass


# ============================================================================
# 工作线程
# ============================================================================

class DetectionThread(QThread):
    """检测线程"""
    
    detection_progress = Signal(int, str)
    detection_complete = Signal(bool, str)
    
    def __init__(self, manager: PreviewManager):
        super().__init__()
        self.manager = manager
        
        # 检测结果
        self.fingerprint: Optional[SystemFingerprint] = None
        self.handlers: List[PreviewHandlerInfo] = []
        self.office_installs: List[OfficeInstallation] = []
    
    def run(self):
        """线程主函数"""
        try:
            self.detection_progress.emit(0, "开始系统检测...")
            
            # 1. 生成系统指纹
            self.detection_progress.emit(10, "生成系统指纹...")
            self.fingerprint = self._generate_system_fingerprint()
            
            # 2. 检测Office安装
            self.detection_progress.emit(30, "检测Office安装...")
            self.office_installs = OfficeDetector.detect_all_office_installations()
            
            # 3. 检测预览处理器
            self.detection_progress.emit(60, "检测预览处理器...")
            self.handlers = PreviewHandlerDetector.detect_all_preview_handlers()
            
            # 4. 更新系统指纹
            self.detection_progress.emit(90, "更新系统信息...")
            self._update_fingerprint()
            
            self.detection_progress.emit(100, "检测完成")
            self.detection_complete.emit(True, "系统检测完成")
            
        except Exception as e:
            logger.error(f"系统检测失败: {e}")
            self.detection_complete.emit(False, f"检测失败: {str(e)}")
    
    def _generate_system_fingerprint(self) -> SystemFingerprint:
        """生成系统指纹"""
        fingerprint = SystemFingerprint()
        
        try:
            # 获取Windows信息
            windows_name, windows_build = WinAPI.get_windows_version()
            fingerprint.windows_version = windows_name
            fingerprint.windows_build = windows_build
            
            # 检测Office
            if self.office_installs:
                latest_office = max(
                    self.office_installs,
                    key=lambda x: float(x.version) if x.version.replace('.', '').isdigit() else 0
                )
                fingerprint.office_version = latest_office.display_name
                fingerprint.office_build = latest_office.build_number
                fingerprint.office_edition = latest_office.edition
                fingerprint.office_installed = True
                fingerprint.office_components = latest_office.components
            
            # 检测Adobe Reader
            fingerprint.adobe_reader_installed = self._check_adobe_reader()
            
            # 生成系统哈希
            system_hash = hashlib.md5()
            system_hash.update(fingerprint.windows_version.encode('utf-8', 'ignore'))
            system_hash.update(fingerprint.windows_build.encode('utf-8', 'ignore'))
            system_hash.update(str(fingerprint.office_installed).encode())
            
            if fingerprint.office_installed:
                system_hash.update(fingerprint.office_version.encode('utf-8', 'ignore'))
                system_hash.update(fingerprint.office_build.encode('utf-8', 'ignore'))
            
            fingerprint.system_hash = system_hash.hexdigest()
            fingerprint.last_modified = time.time()
            
        except Exception as e:
            logger.error(f"生成系统指纹失败: {e}")
        
        return fingerprint
    
    def _update_fingerprint(self):
        """更新系统指纹信息"""
        if not self.fingerprint:
            return
        
        # 更新处理器数量
        self.fingerprint.preview_handlers_count = len(self.handlers)
        
        # 更新检测时间
        self.fingerprint.detection_time = time.time()
    
    def _check_adobe_reader(self) -> bool:
        """检查Adobe Reader是否安装"""
        try:
            # 检查注册表
            adobe_paths = [
                r"SOFTWARE\Adobe\Acrobat Reader",
                r"SOFTWARE\Adobe\Adobe Acrobat",
                r"SOFTWARE\Classes\AcroExch.Document",
            ]
            
            for path in adobe_paths:
                if WinAPI.registry_key_exists(winreg.HKEY_LOCAL_MACHINE, path):
                    return True
            
            # 检查安装路径
            program_paths = WinAPI.get_program_files_paths()
            for path in program_paths:
                adobe_dirs = [
                    os.path.join(path, "Adobe"),
                    os.path.join(path, "Adobe", "Acrobat Reader"),
                    os.path.join(path, "Adobe", "Acrobat"),
                ]
                
                for adobe_dir in adobe_dirs:
                    if os.path.exists(adobe_dir):
                        return True
            
            return False
            
        except Exception as e:
            logger.debug(f"检查Adobe Reader失败: {e}")
            return False


class PreviewThread(QThread):
    """预览线程"""
    
    preview_created = Signal(str)
    preview_error = Signal(str, str)
    
    def __init__(
        self, 
        file_path: str, 
        handler: PreviewHandlerInfo,
        preview_widget: QWidget
    ):
        super().__init__()
        self.file_path = file_path
        self.handler = handler
        self.preview_widget = preview_widget
        self.preview_handler = None
    
    def run(self):
        """创建预览"""
        try:
            # 初始化COM（在线程中）
            pythoncom.CoInitialize()
            
            try:
                # 创建预览处理器
                self.preview_handler = self._create_preview_handler()
                if not self.preview_handler:
                    raise Exception("无法创建预览处理器")
                
                # 初始化处理器
                if not self._initialize_handler():
                    raise Exception("无法初始化预览处理器")
                
                # 设置父窗口
                self._set_parent_window()
                
                # 执行预览
                self._do_preview()
                
                self.preview_created.emit(self.file_path)
                
            finally:
                # 清理COM
                if self.preview_handler:
                    try:
                        self.preview_handler.Unload()
                    except:
                        pass
                    self.preview_handler = None
                
                pythoncom.CoUninitialize()
                
        except Exception as e:
            logger.error(f"预览创建失败: {e}")
            self.preview_error.emit(self.file_path, str(e))
    
    def _create_preview_handler(self):
        """创建预览处理器"""
        try:
            clsid = self.handler.clsid
            
            # 创建COM对象
            com_obj = pythoncom.CoCreateInstance(
                clsid,
                None,
                pythoncom.CLSCTX_INPROC_SERVER | pythoncom.CLSCTX_LOCAL_SERVER,
                InterfaceGUIDs.IID_IPreviewHandler
            )
            
            return com_obj.QueryInterface(InterfaceGUIDs.IID_IPreviewHandler)
            
        except pythoncom.com_error as e:
            logger.error(f"创建预览处理器失败: {e}")
            return None
    
    def _initialize_handler(self) -> bool:
        """初始化处理器"""
        try:
            # 尝试不同的初始化方法
            init_methods = [
                self._initialize_with_file,
                self._initialize_with_stream,
                self._initialize_with_item,
            ]
            
            for method in init_methods:
                try:
                    if method():
                        return True
                except Exception as e:
                    logger.debug(f"初始化方法失败: {e}")
                    continue
            
            return False
            
        except Exception as e:
            logger.error(f"初始化处理器失败: {e}")
            return False
    
    def _initialize_with_file(self) -> bool:
        """使用文件初始化"""
        try:
            if not self.handler.init_methods.get("file", False):
                return False
            
            # 获取IInitializeWithFile接口
            init_with_file = self.preview_handler.QueryInterface(
                InterfaceGUIDs.IID_IInitializeWithFile
            )
            
            # 初始化
            init_with_file.Initialize(self.file_path, 0)
            return True
            
        except pythoncom.com_error as e:
            logger.debug(f"使用文件初始化失败: {e}")
            return False
    
    def _initialize_with_stream(self) -> bool:
        """使用流初始化"""
        try:
            if not self.handler.init_methods.get("stream", False):
                return False
            
            # 获取IInitializeWithStream接口
            init_with_stream = self.preview_handler.QueryInterface(
                InterfaceGUIDs.IID_IInitializeWithStream
            )
            
            # 创建文件流
            import win32file
            from pywintypes import IID
            
            # 打开文件
            handle = win32file.CreateFile(
                self.file_path,
                win32file.GENERIC_READ,
                win32file.FILE_SHARE_READ,
                None,
                win32file.OPEN_EXISTING,
                0,
                None
            )
            
            # 创建流对象
            stream = pythoncom.WrapObject(
                handle,
                pythoncom.IID_IStream,
                pythoncom.IID_IStream
            )
            
            # 初始化
            init_with_stream.Initialize(stream, 0)
            return True
            
        except pythoncom.com_error as e:
            logger.debug(f"使用流初始化失败: {e}")
            return False
    
    def _initialize_with_item(self) -> bool:
        """使用Shell项初始化"""
        try:
            if not self.handler.init_methods.get("item", False):
                return False
            
            # 获取IInitializeWithItem接口
            init_with_item = self.preview_handler.QueryInterface(
                InterfaceGUIDs.IID_IInitializeWithItem
            )
            
            # 创建Shell项
            import win32com.shell.shell as shell
            shell_item = shell.SHCreateItemFromParsingName(
                self.file_path,
                None,
                shell.IID_IShellItem
            )
            
            # 初始化
            init_with_item.Initialize(shell_item, 0)
            return True
            
        except pythoncom.com_error as e:
            logger.debug(f"使用Shell项初始化失败: {e}")
            return False
    
    def _set_parent_window(self):
        """设置父窗口"""
        try:
            # 获取窗口句柄
            hwnd = int(self.preview_widget.winId())
            
            # 获取窗口矩形
            rect = self.preview_widget.rect()
            rect_params = (
                rect.left(),
                rect.top(),
                rect.width(),
                rect.height()
            )
            
            # 设置窗口
            self.preview_handler.SetWindow(hwnd, rect_params)
            
        except Exception as e:
            logger.error(f"设置父窗口失败: {e}")
            raise
    
    def _do_preview(self):
        """执行预览"""
        try:
            # 执行预览
            self.preview_handler.DoPreview()
            
        except Exception as e:
            logger.error(f"执行预览失败: {e}")
            raise


# ============================================================================
# 预览窗口组件
# ============================================================================

class PreviewWidget(QWidget):
    """预览窗口组件"""
    
    def __init__(self, manager: PreviewManager, parent=None):
        super().__init__(parent)
        self.manager = manager
        
        # 当前预览状态
        self.current_file: Optional[str] = None
        self.is_previewing = False
        
        # 创建UI
        self._setup_ui()
        
        # 设置样式
        self._setup_style()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )
        
        # 预览区域（占位符）
        self.preview_area = QWidget()
        self.preview_area.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.preview_area)
    
    def _setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            PreviewWidget {
                background-color: #f0f0f0;
                border: 1px solid #cccccc;
            }
            
            QLabel {
                font-size: 12px;
                color: #666666;
                padding: 5px;
            }
        """)
    
    def preview_file(self, file_path: str) -> bool:
        """预览文件"""
        try:
            # 清除当前预览
            self.clear_preview()
            
            # 更新状态
            self.current_file = file_path
            self.status_label.setText(f"正在预览: {os.path.basename(file_path)}")
            
            # 开始预览
            success = self.manager.preview_file(file_path, self.preview_area)
            
            if success:
                self.is_previewing = True
                self.status_label.setText(f"正在预览: {os.path.basename(file_path)}")
            else:
                self.status_label.setText(f"预览失败: {os.path.basename(file_path)}")
            
            return success
            
        except Exception as e:
            logger.error(f"预览文件失败: {e}")
            self.status_label.setText(f"错误: {str(e)}")
            return False
    
    def clear_preview(self):
        """清除预览"""
        self.current_file = None
        self.is_previewing = False
        self.status_label.setText("就绪")
        
        # 清理预览区域
        for child in self.preview_area.children():
            if child != self.status_label:
                child.deleteLater()
    
    def resizeEvent(self, event):
        """窗口大小改变事件"""
        super().resizeEvent(event)
        
        # 如果正在预览，通知预览处理器更新大小
        if self.is_previewing and self.current_file:
            # 这里可以添加更新预览大小的逻辑
            pass


# ============================================================================
# 主窗口示例
# ============================================================================

class FileManagerWindow(QMainWindow):
    """文件管理器主窗口示例"""
    
    def __init__(self):
        super().__init__()
        
        # 初始化预览管理器
        self.preview_manager = PreviewManager("FileManager")
        
        # 设置窗口属性
        self.setWindowTitle("文件管理器 - Windows Shell 预览")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建UI
        self._setup_ui()
        
        # 初始化预览管理器
        self._initialize_preview_manager()
    
    def _setup_ui(self):
        """设置UI"""
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧：文件树
        self.file_tree = self._create_file_tree()
        splitter.addWidget(self.file_tree)
        
        # 右侧：预览窗口
        self.preview_widget = PreviewWidget(self.preview_manager)
        splitter.addWidget(self.preview_widget)
        
        # 设置分割器比例
        splitter.setSizes([400, 800])
        
        main_layout.addWidget(splitter)
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 创建菜单栏
        self._setup_menu_bar()
    
    def _create_file_tree(self) -> QTreeView:
        """创建文件树"""
        # 创建文件系统模型
        model = QFileSystemModel()
        model.setRootPath("")
        
        # 创建树视图
        tree = QTreeView()
        tree.setModel(model)
        tree.setRootIndex(model.index(""))
        
        # 设置列宽
        tree.setColumnWidth(0, 250)
        
        # 连接选择信号
        tree.selectionModel().selectionChanged.connect(self._on_file_selected)
        
        return tree
    
    def _setup_menu_bar(self):
        """设置菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        refresh_action = QAction("刷新", self)
        refresh_action.triggered.connect(self._refresh_preview)
        file_menu.addAction(refresh_action)
        
        clear_cache_action = QAction("清除缓存", self)
        clear_cache_action.triggered.connect(self._clear_cache)
        file_menu.addAction(clear_cache_action)
        
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 查看菜单
        view_menu = menubar.addMenu("查看")
        
        info_action = QAction("系统信息", self)
        info_action.triggered.connect(self._show_system_info)
        view_menu.addAction(info_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _initialize_preview_manager(self):
        """初始化预览管理器"""
        self.status_bar.showMessage("正在初始化预览管理器...")
        
        # 连接信号
        self.preview_manager.detection_started.connect(
            lambda: self.status_bar.showMessage("正在检测系统环境...")
        )
        
        self.preview_manager.detection_finished.connect(
            self._on_detection_finished
        )
        
        self.preview_manager.cache_loaded.connect(
            lambda: self.status_bar.showMessage("缓存加载成功")
        )
        
        self.preview_manager.cache_updated.connect(
            lambda: self.status_bar.showMessage("缓存更新成功")
        )
        
        self.preview_manager.preview_ready.connect(
            lambda file_path: self.status_bar.showMessage(f"预览就绪: {os.path.basename(file_path)}")
        )
        
        self.preview_manager.preview_error.connect(
            lambda file_path, error: self.status_bar.showMessage(f"预览失败: {error}")
        )
        
        # 初始化
        success = self.preview_manager.initialize()
        
        if not success:
            self.status_bar.showMessage("初始化失败，正在检测系统...")
    
    def _on_file_selected(self, selected, deselected):
        """文件选择变化"""
        indexes = selected.indexes()
        if not indexes:
            return
        
        # 获取文件路径
        model = self.file_tree.model()
        file_path = model.filePath(indexes[0])
        
        # 检查是否是文件
        if os.path.isfile(file_path):
            self.status_bar.showMessage(f"正在预览: {os.path.basename(file_path)}")
            self.preview_widget.preview_file(file_path)
    
    def _on_detection_finished(self, success: bool, message: str):
        """检测完成"""
        if success:
            self.status_bar.showMessage("系统检测完成")
            
            # 显示系统信息
            office_info = self.preview_manager.get_office_info()
            if office_info["installed"]:
                self.status_bar.showMessage(
                    f"检测到 {office_info['version']}，"
                    f"支持 {len(self.preview_manager.get_supported_extensions())} 种文件格式"
                )
            else:
                self.status_bar.showMessage(
                    f"未检测到Office，"
                    f"支持 {len(self.preview_manager.get_supported_extensions())} 种文件格式"
                )
        else:
            self.status_bar.showMessage(f"检测失败: {message}")
    
    def _refresh_preview(self):
        """刷新预览"""
        if self.preview_widget.current_file:
            self.preview_widget.preview_file(self.preview_widget.current_file)
    
    def _clear_cache(self):
        """清除缓存"""
        reply = QMessageBox.question(
            self,
            "清除缓存",
            "确定要清除所有缓存吗？\n这将导致下次启动时重新检测系统。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.preview_manager.cache_manager.clear_cache()
            self.status_bar.showMessage("缓存已清除，请重启程序")
    
    def _show_system_info(self):
        """显示系统信息"""
        if not self.preview_manager.is_initialized:
            QMessageBox.information(self, "系统信息", "预览管理器未初始化")
            return
        
        # 收集信息
        info_lines = []
        
        # Windows信息
        if self.preview_manager.system_fingerprint:
            fp = self.preview_manager.system_fingerprint
            info_lines.append(f"Windows版本: {fp.windows_version}")
            info_lines.append(f"Windows构建: {fp.windows_build}")
        
        # Office信息
        office_info = self.preview_manager.get_office_info()
        if office_info["installed"]:
            info_lines.append(f"\nOffice版本: {office_info['version']}")
            info_lines.append(f"Office构建: {office_info['build']}")
            info_lines.append(f"Office版本: {office_info['edition']}")
            info_lines.append(f"架构: {office_info['architecture']}")
            info_lines.append(f"组件: {', '.join(office_info['components'])}")
            info_lines.append(f"支持预览: {'是' if office_info['has_preview'] else '否'}")
        else:
            info_lines.append("\nOffice: 未安装")
        
        # 预览处理器信息
        handlers = self.preview_manager.preview_handlers
        available_handlers = [h for h in handlers if h.is_available]
        
        info_lines.append(f"\n预览处理器: {len(available_handlers)}/{len(handlers)} 可用")
        info_lines.append(f"支持格式: {len(self.preview_manager.get_supported_extensions())} 种")
        
        # 显示信息
        QMessageBox.information(
            self,
            "系统信息",
            "\n".join(info_lines)
        )
    
    def _show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于文件管理器",
            "Windows Shell API 文件预览管理器\n\n"
            "支持 Office 2003-2024 及未来版本\n"
            "智能缓存，自动检测系统变化\n"
            "提供原生Windows预览体验\n\n"
            "© 2024 文件管理器"
        )
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        # 清理预览管理器
        self.preview_manager.cleanup()
        
        # 接受关闭事件
        event.accept()


# ============================================================================
# 主程序入口
# ============================================================================

def main():
    """主程序入口"""
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("FileManager")
    app.setOrganizationName("FileManager")
    
    # 创建主窗口
    window = FileManagerWindow()
    window.show()
    
    # 运行应用
    sys.exit(app.exec())


if __name__ == "__main__":
    main()