#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Office文件预览测试脚本
基于win32 API和窗口嵌入技术实现完美预览
参考技术: Qt窗口内嵌Office, pywin32 COM接口
"""

import sys
import os
import time
import threading
from pathlib import Path

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                                QHBoxLayout, QPushButton, QLabel, QFileDialog,
                                QFrame, QMessageBox, QStatusBar, QProgressBar,
                                QScrollArea)
from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class OfficePreviewWorker(QObject):
    """Office预览工作类"""
    
    finished = Signal(bool)
    error = Signal(str)
    status = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.office_app = None
        self.office_doc = None
        self.hwnd = None
        self.file_path = None
        
    def preview_file(self, file_path: str) -> bool:
        """预览Office文件"""
        self.file_path = file_path
        ext = os.path.splitext(file_path)[1].lower()
        
        try:
            import pythoncom
            import win32com.client as win32
            import win32gui
            import win32con
            import win32process
            
            pythoncom.CoInitialize()
            
            if ext in ['.doc', '.docx']:
                return self._preview_word(file_path, win32)
            elif ext in ['.xls', '.xlsx']:
                return self._preview_excel(file_path, win32)
            elif ext in ['.ppt', '.pptx']:
                return self._preview_powerpoint(file_path, win32)
            else:
                self.error.emit(f"不支持的文件类型: {ext}")
                return False
                
        except Exception as e:
            self.error.emit(str(e))
            return False
        finally:
            try:
                pythoncom.CoUninitialize()
            except:
                pass
    
    def _preview_word(self, file_path: str, win32):
        """预览Word文档"""
        self.status.emit("正在启动Word...")
        
        try:
            word = win32.Dispatch("Word.Application")
            word.Visible = True
            word.DisplayAlerts = False
            self.office_app = word
            
            self.status.emit("正在打开文档...")
            abs_path = os.path.abspath(file_path)
            doc = word.Documents.Open(abs_path, ReadOnly=True, AddToRecentFiles=False)
            self.office_doc = doc
            
            self.status.emit("正在查找窗口...")
            self.hwnd = self._find_word_window(word)
            
            if self.hwnd:
                self.finished.emit(True)
                return True
            else:
                self.error.emit("无法找到Word窗口")
                return False
                
        except Exception as e:
            self.error.emit(f"Word预览失败: {str(e)}")
            return False
    
    def _preview_excel(self, file_path: str, win32):
        """预览Excel工作表"""
        self.status.emit("正在启动Excel...")
        
        try:
            excel = win32.Dispatch("Excel.Application")
            excel.Visible = True
            excel.DisplayAlerts = False
            self.office_app = excel
            
            self.status.emit("正在打开工作簿...")
            abs_path = os.path.abspath(file_path)
            workbook = excel.Workbooks.Open(abs_path, ReadOnly=True, UpdateLinks=False)
            self.office_doc = workbook
            
            self.status.emit("正在查找窗口...")
            self.hwnd = self._find_excel_window(excel)
            
            if self.hwnd:
                self.finished.emit(True)
                return True
            else:
                self.error.emit("无法找到Excel窗口")
                return False
                
        except Exception as e:
            self.error.emit(f"Excel预览失败: {str(e)}")
            return False
    
    def _preview_powerpoint(self, file_path: str, win32):
        """预览PowerPoint演示"""
        self.status.emit("正在启动PowerPoint...")
        
        try:
            ppt = win32.Dispatch("PowerPoint.Application")
            ppt.Visible = True
            self.office_app = ppt
            
            self.status.emit("正在打开演示文稿...")
            abs_path = os.path.abspath(file_path)
            presentation = ppt.Presentations.Open(abs_path, ReadOnly=True, Untitled=False)
            self.office_doc = presentation
            
            self.status.emit("正在查找窗口...")
            self.hwnd = self._find_ppt_window(ppt)
            
            if self.hwnd:
                self.finished.emit(True)
                return True
            else:
                self.error.emit("无法找到PowerPoint窗口")
                return False
                
        except Exception as e:
            self.error.emit(f"PowerPoint预览失败: {str(e)}")
            return False
    
    def _find_word_window(self, word_app):
        """查找Word窗口"""
        for _ in range(50):
            try:
                if hasattr(word_app, 'ActiveWindow') and word_app.ActiveWindow:
                    return word_app.ActiveWindow.Hwnd
            except:
                pass
            
            def enum_callback(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    if 'Word' in title or title.endswith('.docx') or title.endswith('.doc'):
                        windows.append(hwnd)
                return True
            
            windows = []
            win32gui.EnumWindows(enum_callback, windows)
            
            for hwnd in windows:
                try:
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    if self.office_app and hasattr(self.office_app, '_oleobj_'):
                        pass
                    return hwnd
                except:
                    continue
            
            time.sleep(0.1)
        
        return None
    
    def _find_excel_window(self, excel_app):
        """查找Excel窗口"""
        for _ in range(50):
            try:
                if hasattr(excel_app, 'ActiveWindow') and excel_app.ActiveWindow:
                    return excel_app.ActiveWindow.Hwnd
            except:
                pass
            
            def enum_callback(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    if 'Excel' in title or title.endswith('.xlsx') or title.endswith('.xls'):
                        windows.append(hwnd)
                return True
            
            windows = []
            win32gui.EnumWindows(enum_callback, windows)
            
            for hwnd in windows:
                try:
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    return hwnd
                except:
                    continue
            
            time.sleep(0.1)
        
        return None
    
    def _find_ppt_window(self, ppt_app):
        """查找PowerPoint窗口"""
        for _ in range(50):
            try:
                if hasattr(ppt_app, 'ActiveWindow') and ppt_app.ActiveWindow:
                    return ppt_app.ActiveWindow.Hwnd
            except:
                pass
            
            def enum_callback(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    if 'PowerPoint' in title or title.endswith('.pptx') or title.endswith('.ppt'):
                        windows.append(hwnd)
                return True
            
            windows = []
            win32gui.EnumWindows(enum_callback, windows)
            
            for hwnd in windows:
                try:
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    return hwnd
                except:
                    continue
            
            time.sleep(0.1)
        
        return None
    
    def cleanup(self):
        """清理资源"""
        try:
            if self.office_doc:
                try:
                    self.office_doc.Close(False)
                except:
                    pass
                self.office_doc = None
            
            if self.office_app:
                try:
                    self.office_app.Quit()
                except:
                    pass
                self.office_app = None
        except:
            pass


class NativePreviewWidget(QWidget):
    """原生预览控件 - 用于Office文件"""

    preview_loaded = Signal(str)
    preview_error = Signal(str)
    preview_status = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._worker = None
        self._worker_thread = None
        self._current_file = None
        self._office_hwnd = None

    def _setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #1E1E1E;
                border: none;
            }
        """)

        self.content = QLabel("选择Office文件进行预览")
        self.content.setStyleSheet("""
            QLabel {
                background-color: #1E1E1E;
                color: #CCCCCC;
                font-size: 14px;
            }
        """)
        self.content.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.scroll_area.setWidget(self.content)
        self.layout.addWidget(self.scroll_area)

    def _start_worker_thread(self):
        """启动工作线程"""
        self._worker_thread = threading.Thread(target=self._worker_loop)
        self._worker_thread.daemon = True
        self._worker_thread.start()

    def _worker_loop(self):
        """工作线程主循环"""
        import pythoncom
        pythoncom.CoInitialize()
        
        while True:
            time.sleep(0.1)
        
        pythoncom.CoUninitialize()

    def load_file(self, file_path: str) -> bool:
        ext = os.path.splitext(file_path)[1].lower()

        office_exts = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
        if ext in office_exts:
            self._current_file = file_path
            self._start_office_preview(file_path, ext)
            return True
        elif ext == '.pdf':
            return self._show_message("PDF预览", file_path)
        else:
            self.content.setText(f"不支持的文件类型: {ext}")
            return False

    def _start_office_preview(self, file_path: str, ext: str):
        """启动Office预览"""
        self.content.setText(f"正在加载{self._get_office_name(ext)}...")
        
        self._worker = OfficePreviewWorker()
        self._worker.status.connect(self._on_status)
        self._worker.finished.connect(self._on_preview_finished)
        self._worker.error.connect(self._on_preview_error)
        
        QTimer.singleShot(100, lambda: self._worker.preview_file(file_path))

    def _on_status(self, message: str):
        """状态更新"""
        self.content.setText(message)
        self.preview_status.emit(message)

    def _on_preview_finished(self, success: bool):
        """预览完成"""
        if success and self._worker and self._worker.hwnd:
            self._office_hwnd = self._worker.hwnd
            if self._embed_office_window():
                self.content.setText("预览加载成功!")
                self.preview_loaded.emit(self._current_file)
                return
        
        self._on_preview_error("窗口嵌入失败")

    def _on_preview_error(self, error_msg: str):
        """预览错误"""
        print(f"[NativePreview] 预览错误: {error_msg}")
        self.content.setText(f"预览失败: {error_msg}")
        self.preview_error.emit(error_msg)
        self._cleanup_worker()

    def _embed_office_window(self) -> bool:
        """嵌入Office窗口"""
        if not self._office_hwnd:
            return False
        
        try:
            import win32gui
            import win32con
            
            hwnd_qt = int(self.winId())
            
            win32gui.SetParent(self._office_hwnd, hwnd_qt)
            
            style = win32gui.GetWindowLong(self._office_hwnd, win32con.GWL_STYLE)
            style = style & ~win32con.WS_CAPTION & ~win32con.WS_SYSMENU & ~win32con.WS_THICKFRAME
            style = style | win32con.WS_CHILD | win32con.WS_VISIBLE
            win32gui.SetWindowLong(self._office_hwnd, win32con.GWL_STYLE, style)
            
            rect = self.rect()
            win32gui.SetWindowPos(self._office_hwnd, None, 0, 0, rect.width(), rect.height(),
                                 win32con.SWP_NOZORDER | win32con.SWP_FRAMECHANGED)
            
            return True
            
        except Exception as e:
            print(f"[NativePreview] 嵌入窗口失败: {e}")
            return False

    def _resize_embedded_window(self):
        """调整嵌入窗口大小"""
        if self._office_hwnd:
            try:
                import win32gui
                import win32con
                
                rect = self.rect()
                win32gui.SetWindowPos(self._office_hwnd, None, 0, 0, rect.width(), rect.height(),
                                     win32con.SWP_NOZORDER | win32con.SWP_FRAMECHANGED)
            except:
                pass

    def _get_office_name(self, ext: str) -> str:
        if ext in ['.doc', '.docx']:
            return "Microsoft Word"
        elif ext in ['.xls', '.xlsx']:
            return "Microsoft Excel"
        elif ext in ['.ppt', '.pptx']:
            return "Microsoft PowerPoint"
        return "Office"

    def _show_message(self, title: str, file_path: str):
        """显示消息"""
        file_name = os.path.basename(file_path)
        self.content.setText(f"📄\n\n{title}\n\n文件: {file_name}")
        return True

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._resize_embedded_window()

    def cleanup(self):
        self._cleanup_worker()

    def _cleanup_worker(self):
        if self._worker:
            self._worker.cleanup()
            self._worker = None
        self._office_hwnd = None

    def close(self):
        self.cleanup()


class OfficePreviewTestWindow(QMainWindow):
    """Office预览测试窗口"""

    def __init__(self):
        super().__init__()
        self.current_file = None
        self.test_results = {}
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("Office文件预览测试工具")
        self.setMinimumSize(1000, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        title_label = QLabel("Office文件预览测试")
        title_label.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 20px;
                font-weight: bold;
                padding: 10px;
                background-color: #0078D4;
                border-radius: 5px;
            }
        """)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)

        control_frame = QFrame()
        control_frame.setStyleSheet("""
            QFrame {
                background-color: #3d3d3d;
                border-radius: 5px;
            }
        """)
        control_layout = QHBoxLayout(control_frame)
        control_layout.setContentsMargins(10, 10, 10, 10)
        control_layout.setSpacing(10)

        self.select_btn = QPushButton("选择Office文件")
        self.select_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078D4;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                border-radius: 4px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #106EBE;
            }
        """)
        self.select_btn.clicked.connect(self._select_file)
        control_layout.addWidget(self.select_btn)

        self.test_all_btn = QPushButton("测试所有文件")
        self.test_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #28A745;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                border-radius: 4px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.test_all_btn.clicked.connect(self._test_all_files)
        control_layout.addWidget(self.test_all_btn)

        self.clear_btn = QPushButton("清除结果")
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #6C757D;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                border-radius: 4px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #5A6268;
            }
        """)
        self.clear_btn.clicked.connect(self._clear_results)
        control_layout.addWidget(self.clear_btn)

        control_layout.addStretch()

        main_layout.addWidget(control_frame)

        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #2d2d2d;
                border-radius: 4px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #0078D4;
                border-radius: 4px;
            }
        """)
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.file_info_label = QLabel("未选择文件")
        self.file_info_label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 12px;
                padding: 8px;
                background-color: #2d2d2d;
                border-radius: 4px;
            }
        """)
        main_layout.addWidget(self.file_info_label)

        self.preview_widget = NativePreviewWidget()
        self.preview_widget.setStyleSheet("""
            NativePreviewWidget {
                background-color: #1E1E1E;
                border: 2px solid #3d3d3d;
                border-radius: 4px;
            }
        """)
        self.preview_widget.preview_loaded.connect(self._on_preview_loaded)
        self.preview_widget.preview_error.connect(self._on_preview_error)
        self.preview_widget.preview_status.connect(self._on_preview_status)
        main_layout.addWidget(self.preview_widget)

        self.results_frame = QFrame()
        self.results_frame.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border-radius: 4px;
            }
        """)
        results_layout = QVBoxLayout(self.results_frame)
        results_layout.setContentsMargins(10, 10, 10, 10)

        results_title = QLabel("测试结果:")
        results_title.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 14px;
                font-weight: bold;
            }
        """)
        results_layout.addWidget(results_title)

        self.results_label = QLabel("暂无测试结果")
        self.results_label.setStyleSheet("""
            QLabel {
                color: #CCCCCC;
                font-size: 12px;
            }
        """)
        self.results_label.setTextFormat(Qt.TextFormat.RichText)
        results_layout.addWidget(self.results_label)

        main_layout.addWidget(self.results_frame)

        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background-color: #0078D4;
                color: white;
                font-size: 12px;
            }
        """)
        self.status_bar.showMessage("就绪 - 请选择Office文件进行预览测试")
        self.setStatusBar(self.status_bar)

    def _select_file(self):
        file_filter = "Office文件 (*.doc *.docx *.xls *.xlsx *.ppt *.pptx);;Word文档 (*.doc *.docx);;Excel表格 (*.xls *.xlsx);;PowerPoint演示 (*.ppt *.pptx);;所有文件 (*.*)"
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择Office文件",
            "",
            file_filter
        )

        if file_path:
            self.current_file = file_path
            file_name = os.path.basename(file_path)
            
            self.file_info_label.setText(f"正在测试: {file_name}")
            self.status_bar.showMessage(f"正在加载: {file_name}...")
            
            success = self.preview_widget.load_file(file_path)
            
            if not success:
                self.status_bar.showMessage(f"预览加载失败: {file_name}")

    def _test_all_files(self):
        test_dir = Path(__file__).parent / "test_files"

        if not test_dir.exists():
            QMessageBox.warning(
                self,
                "警告",
                f"测试文件目录不存在: {test_dir}\n请先运行 create_test_office_files.py 创建测试文件"
            )
            return

        test_files = []
        for ext in ['*.docx', '*.xlsx', '*.pptx', '*.doc', '*.xls', '*.ppt']:
            test_files.extend(test_dir.glob(ext))

        if not test_files:
            QMessageBox.warning(
                self,
                "警告",
                f"在 {test_dir} 中未找到测试文件\n请先运行 create_test_office_files.py 创建测试文件"
            )
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(test_files))
        self.progress_bar.setValue(0)

        self.test_results = {}

        for i, test_file in enumerate(test_files, 1):
            file_name = test_file.name
            self.file_info_label.setText(f"正在测试 ({i}/{len(test_files)}): {file_name}")
            self.status_bar.showMessage(f"正在加载: {file_name}...")
            
            self.test_results[file_name] = {
                'path': str(test_file),
                'status': '测试中',
                'message': ''
            }
            
            self._update_results_display()

            success = self.preview_widget.load_file(str(test_file))

            if success:
                self.test_results[file_name]['status'] = '成功'
                self.test_results[file_name]['message'] = '预览已启动'
            else:
                self.test_results[file_name]['status'] = '失败'
                self.test_results[file_name]['message'] = '预览加载失败'

            self._update_results_display()
            QTimer.singleShot(1000, lambda: None)

        self.progress_bar.setVisible(False)
        self._show_test_summary()

    def _show_test_summary(self):
        success_count = sum(1 for r in self.test_results.values() if r['status'] == '成功')
        total_count = len(self.test_results)

        summary = f"""
        <h3>测试完成!</h3>
        <p>总计: {total_count} 个文件</p>
        <p>成功: <span style='color: #28A745;'>{success_count} 个</span></p>
        <p>失败: <span style='color: #DC3545;'>{total_count - success_count} 个</span></p>
        """

        self.results_label.setText(summary)
        self.status_bar.showMessage(f"测试完成: {success_count}/{total_count} 成功")

    def _update_results_display(self):
        if not self.test_results:
            self.results_label.setText("暂无测试结果")
            return

        html = "<ul>"
        for file_name, result in self.test_results.items():
            status_icon = "✓" if result['status'] == '成功' else "✗" if result['status'] == '失败' else "⏳"
            status_color = "#28A745" if result['status'] == '成功' else "#DC3545" if result['status'] == '失败' else "#FFC107"
            
            html += f"""
            <li>
                <span style='color: {status_color}; font-weight: bold;'>{status_icon}</span>
                <strong>{file_name}</strong>
                <br/>
                <span style='color: #999999; font-size: 11px;'>状态: {result['status']} | {result['message']}</span>
            </li>
            """
        html += "</ul>"

        self.results_label.setText(html)

    def _clear_results(self):
        self.test_results = {}
        self.current_file = None
        self.file_info_label.setText("未选择文件")
        self.results_label.setText("暂无测试结果")
        self.status_bar.showMessage("结果已清除")

        self.preview_widget.cleanup()

    def _on_preview_loaded(self, file_path: str):
        file_name = os.path.basename(file_path)
        self.status_bar.showMessage(f"预览加载成功: {file_name}")
        
        if file_name in self.test_results:
            self.test_results[file_name]['status'] = '成功'
            self.test_results[file_name]['message'] = '预览已显示'
            self._update_results_display()

    def _on_preview_error(self, error_msg: str):
        self.status_bar.showMessage(f"预览错误: {error_msg}")
        
        if self.current_file:
            file_name = os.path.basename(self.current_file)
            if file_name in self.test_results:
                self.test_results[file_name]['status'] = '失败'
                self.test_results[file_name]['message'] = error_msg
                self._update_results_display()

    def _on_preview_status(self, message: str):
        if self.current_file:
            file_name = os.path.basename(self.current_file)
            if file_name in self.test_results:
                self.test_results[file_name]['message'] = message
                self._update_results_display()

    def closeEvent(self, event):
        self.preview_widget.cleanup()
        super().closeEvent(event)


def main():
    print("=" * 70)
    print("Office文件预览测试工具")
    print("=" * 70)
    print()
    print("特点:")
    print("  - 基于win32 API和窗口嵌入技术")
    print("  - 支持Word、Excel、PowerPoint预览")
    print("  - 使用COM接口调用Office应用")
    print()
    print("支持的Office文件类型:")
    print("  - Word文档: .doc, .docx")
    print("  - Excel表格: .xls, .xlsx")
    print("  - PowerPoint演示: .ppt, .pptx")
    print()
    print("技术参考:")
    print("  - Office窗口类名: OpusApp(XLMAIN,PPTFrameClass)")
    print("  - 使用SetParent进行窗口嵌入")
    print("  - 使用EnumWindows查找窗口")
    print()
    print("=" * 70)
    print()

    app = QApplication(sys.argv)
    app.setStyle("windows")

    window = OfficePreviewTestWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
