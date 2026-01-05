#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
from PySide6.QtWidgets import QApplication

# 导入资源文件
import resources_rc

from utils.app_initializer import AppInitializer


def main():
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 初始化应用程序
    initializer = AppInitializer()
    config_manager = initializer.initialize(app)
    
    # 设置应用程序样式
    app.setStyle("windows")  # 保证连接线正常显示
    
    # 主控制器
    from controllers.main_controller import MainController
    controller = MainController(initializer)
    
    # 主窗口
    from views.main_window import MainWindow
    main_window = MainWindow(controller)
    
    # 恢复窗口状态
    state = config_manager.load_state()
    if state.get('window_state'):
        # 可以在这里恢复窗口大小和位置
        pass
    
    # 显示主窗口
    main_window.show()
    main_window.raise_()
    main_window.activateWindow()
    
    # 运行应用程序
    result = app.exec()
    
    # 清理资源
    initializer.cleanup()
    
    return result


if __name__ == "__main__":
    try:
        result = main()
        sys.exit(result)
    except Exception as e:
        print(f"应用程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)