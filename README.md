# 📁 Open Assistant Manager

<div align="center">

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PySide6](https://img.shields.io/badge/PySide6-6.0+-green.svg)](https://wiki.qt.io/Qt_for_Python)

一个现代化的文件管理器，采用树状结构展示，支持多种文件格式预览、搜索和管理功能。

[功能介绍](#功能特性) • [安装指南](#安装指南) • [使用说明](#使用说明) • [开发文档](TECHNICAL_DOCUMENTATION.md)

</div>

---

## 🌟 项目简介

Open Assistant Manager 是一个功能强大的现代化文件管理器，专为提升文件管理效率而设计。项目采用PySide6框架开发，提供直观的树状文件浏览界面，支持丰富的文件预览功能，是您日常文件管理的理想助手。

### 核心特性

- **🌲 树状文件结构** - 直观展示文件系统，支持无限层级目录
- **👁️ 多格式预览** - 支持图片、PDF、文本、代码、Markdown等格式
- **🔍 智能搜索** - 实时搜索，支持正则表达式和高级过滤
- **⚡ 高性能** - 虚拟化加载，大目录快速响应
- **🎨 现代界面** - 深色主题，响应式设计
- **🔧 高度可配置** - 灵活的设置选项，满足个性化需求

---

## 🚀 功能特性

### 📂 文件树管理
- **智能加载**: 虚拟化目录加载，仅在需要时读取子目录
- **实时状态**: 目录修改时间、文件数量等实时更新
- **快速导航**: 键盘快捷键支持，文件树快速定位
- **状态缓存**: 智能缓存目录状态，启动快速响应

### 👁️ 文件预览系统
支持多种文件格式的实时预览：

#### 图片格式
- **位图**: PNG, JPG, JPEG, GIF, BMP, ICO
- **矢量图**: WebP, TIFF
- **特性**: 自适应缩放，窗口自适应，鼠标滚轮缩放

#### 文档格式
- **PDF**: 页面导航，缩放控制，全屏阅读
- **文本**: UTF-8编码支持，语法高亮显示

#### 代码文件
- **语言支持**: Python, JavaScript, Java, C++, C#, Go, Rust等20+种语言
- **功能**: 语法高亮，行号显示，代码折叠
- **样式**: Consolas字体，等宽显示

#### Markdown
- **渲染**: 实时Markdown到HTML转换
- **样式**: 优雅的Markdown样式显示
- **功能**: 标题、列表、链接、代码块支持

### 🔍 搜索功能
- **实时搜索**: 输入时即时显示搜索结果
- **正则表达式**: 支持高级正则表达式搜索
- **文件过滤**: 按文件类型、大小、时间过滤
- **搜索历史**: 自动保存搜索历史，便于重复使用

### ⚡ 性能优化
- **虚拟化**: 仅加载可见内容，大目录秒级响应
- **缓存系统**: 智能缓存目录结构和文件元数据
- **异步加载**: 后台线程处理耗时操作
- **内存管理**: 智能内存使用，避免内存泄漏

---

## 📦 安装指南

### 系统要求
- **操作系统**: Windows 10/11 (主要支持)
- **Python**: 3.8 或更高版本
- **内存**: 建议 4GB 以上
- **存储**: 100MB 可用空间

### 快速安装

#### 方式一：直接运行（推荐）
```bash
# 1. 克隆项目
git clone https://github.com/blueplus666/Open_Assistant_Manager.git

# 2. 进入项目目录
cd Open_Assistant_Manager

# 3. 安装依赖
pip install -r requirements.txt

# 4. 运行应用
python main.py
```

#### 方式二：虚拟环境
```bash
# 1. 创建虚拟环境
python -m venv venv

# 2. 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 运行应用
python main.py
```

### 依赖包说明
```
PySide6>=6.0.0          # GUI框架
PyYAML>=6.0             # 配置文件处理
psutil>=5.8.0           # 系统信息
watchdog>=2.1.0         # 文件监控
```

---

## 📖 使用说明

### 启动应用
```bash
python main.py
```

### 主界面布局
```
┌─────────────────────────────────────────┐
│ 文件  编辑  视图  工具  帮助            │
├─────────────────────────────────────────┤
│ [新建] [搜索] [刷新] [设置]             │
├─────────────┬───────────────────────────┤
│             │                           │
│   文件树     │        预览区域           │
│             │                           │
│   📁 项目    │    ┌─────────────────┐    │
│   ├── 📁 src │    │   文件内容预览   │    │
│   ├── 📁 docs│    │                 │    │
│   └── 📄 README.md │               │    │
│             │    └─────────────────┘    │
│             │                           │
├─────────────┴───────────────────────────┤
│ 状态: 准备就绪 | 文档: 10KB             │
└─────────────────────────────────────────┘
```

### 基本操作

#### 1. 文件树导航
- **展开/折叠目录**: 双击或点击箭头
- **选择文件**: 单击文件
- **多选**: Ctrl+点击 (未实现)
- **上下文菜单**: 右键点击

#### 2. 文件预览
- **查看预览**: 选择文件后自动显示预览
- **缩放图片**: 鼠标滚轮或缩放按钮
- **导航PDF**: 使用工具栏按钮
- **查看代码**: 语法高亮自动应用

#### 3. 搜索功能
- **快速搜索**: 点击搜索框或按Ctrl+F
- **实时搜索**: 输入时显示结果
- **高级搜索**: 使用正则表达式
- **文件过滤**: 点击过滤器按钮

### 快捷键
| 快捷键 | 功能 |
|--------|------|
| `Ctrl+F` | 打开搜索 |
| `F5` | 刷新当前目录 |
| `Delete` | 删除选中文件 |
| `Ctrl+A` | 全选 |
| `Ctrl+C` | 复制 |
| `Ctrl+V` | 粘贴 |
| `F11` | 全屏模式 |

---

## ⚙️ 配置说明

### 配置文件
主配置文件位于 `data/config.yaml`

```yaml
# 界面设置
ui:
  theme: "dark"        # light, dark, auto
  language: "zh_CN"    # 界面语言
  layout: "split"      # single, split, tabs

# 预览设置
preview:
  default_viewer: "built_in"  # 内置预览器
  cache_size: 100             # 缓存大小(MB)
  image_quality: "high"       # 图片质量: low, medium, high

# 搜索设置
search:
  index_all_files: false      # 索引所有文件
  include_hidden: false       # 包含隐藏文件
  file_types: [".txt", ".py", ".js", ".md"]  # 搜索文件类型

# 快捷键设置
shortcuts:
  "Ctrl+F": "search"
  "F5": "refresh"
  "Delete": "delete"
```

### 界面主题
- **深色主题** (默认): 适合长时间使用
- **浅色主题**: 明亮环境使用
- **自动主题**: 根据系统设置切换

### 预览设置
- **图片质量**: 控制预览图片的渲染质量
- **缓存大小**: 设置预览缓存的最大内存占用
- **默认预览器**: 选择内置或外部预览器

---

## 🛠️ 开发者指南

### 开发环境设置
```bash
# 1. 克隆项目
git clone https://github.com/blueplus666/Open_Assistant_Manager.git

# 2. 创建开发环境
python -m venv dev-env
dev-env\Scripts\activate  # Windows
# 或
source dev-env/bin/activate  # Linux/Mac

# 3. 安装开发依赖
pip install -r requirements-dev.txt

# 4. 运行测试
pytest

# 5. 代码格式化
black .
flake8 .
```

### 项目结构
```
Open_Assistant_Manager/
├── controllers/          # 控制器
│   ├── main_controller.py
│   └── tree_controller.py
├── models/               # 数据模型
│   ├── tree_model.py
│   ├── file_node.py
│   └── config_manager.py
├── services/             # 业务服务
│   ├── preview_manager.py
│   ├── image_preview_service.py
│   └── search_service.py
├── views/                # 用户界面
│   ├── main_window.py
│   └── widgets/
├── utils/                # 工具类
├── resources/            # 资源文件
└── docs/                 # 文档
```

### 扩展开发
项目采用插件化设计，支持扩展开发：

#### 添加新的预览格式
```python
# 1. 创建预览服务类
class MyFormatPreviewService:
    def can_handle(self, file_path: str) -> bool:
        return file_path.endswith('.myformat')
    
    def load_file(self, file_path: str) -> QWidget:
        return MyFormatPreviewWidget(file_path)

# 2. 注册到预览管理器
preview_manager.register_service('myformat', MyFormatPreviewService())
```

#### 自定义主题
```python
# 1. 创建主题数据
my_theme = {
    'background': '#2d2d2d',
    'text': '#ffffff',
    'accent': '#0078d4'
}

# 2. 注册主题
theme_manager.register_theme('my_theme', my_theme)
```

---

## 🐛 故障排除

### 常见问题

#### 1. 应用启动失败
**症状**: 运行 `python main.py` 时报错
**解决方案**:
```bash
# 检查Python版本
python --version  # 应该 >= 3.8

# 重新安装依赖
pip install -r requirements.txt --force-reinstall

# 检查PySide6安装
pip show PySide6
```

#### 2. 文件树加载缓慢
**症状**: 大目录需要很长时间才能显示
**解决方案**:
1. 在设置中启用"虚拟加载模式"
2. 减少缓存大小设置
3. 检查是否有网络驱动器映射

#### 3. 预览功能异常
**症状**: 文件预览显示空白或错误
**解决方案**:
1. 检查文件是否损坏
2. 确认文件格式是否支持
3. 查看预览服务日志

#### 4. 搜索功能问题
**症状**: 搜索无结果或搜索很慢
**解决方案**:
1. 检查搜索路径设置
2. 确认文件索引已启用
3. 调整搜索过滤器设置

### 调试模式
启用调试模式获取详细日志：
```bash
# Linux/Mac
DEBUG=1 python main.py

# Windows
set DEBUG=1
python main.py
```

调试模式下会输出详细的操作日志，便于问题定位。

### 日志文件
应用运行日志保存在：
- **Windows**: `%APPDATA%/OpenAssistantManager/logs/app.log`
- **Linux/Mac**: `~/.config/OpenAssistantManager/logs/app.log`

---

## 📈 性能基准

### 系统要求 vs 性能表现

| 文件数量 | 加载时间 | 内存使用 | 推荐配置 |
|---------|---------|----------|----------|
| < 1,000 | < 1秒 | < 50MB | 基础配置 |
| 1,000-10,000 | 1-3秒 | 50-200MB | 标准配置 |
| 10,000-50,000 | 3-10秒 | 200-500MB | 高性能配置 |
| > 50,000 | > 10秒 | > 500MB | 专业配置 |

### 优化建议
1. **启用虚拟加载**: 大目录建议启用虚拟加载模式
2. **调整缓存大小**: 根据系统内存调整缓存设置
3. **定期清理**: 定期清理缓存目录
4. **关闭索引**: 对于超大目录，可以关闭全文索引

---

## 📋 版本历史

### v1.0.0 (当前版本) - 2024-01-05
- ✅ 基础文件树管理功能
- ✅ 多格式文件预览 (图片、PDF、文本、代码、Markdown)
- ✅ 实时搜索功能
- ✅ 配置管理系统
- ✅ 缓存系统
- ✅ 异步加载机制
- ✅ 拖拽支持
- ✅ 深色主题界面

### v1.1.0 (计划中)
- 🔲 Office文件预览支持 (Word, Excel, PowerPoint)
- 🔲 插件系统
- 🔲 多标签页支持
- 🔲 云存储集成
- 🔲 自动更新机制
- 🔲 国际化支持

---

## 🤝 贡献指南

我们欢迎所有形式的贡献！无论是bug报告、功能建议、文档改进还是代码贡献。

### 贡献方式
1. **报告Bug**: 通过Issues报告发现的问题
2. **提出功能**: 通过Issues提出新功能建议
3. **改进文档**: 完善用户手册和API文档
4. **代码贡献**: 提交Pull Request

### 贡献流程
1. **Fork项目** → 创建个人仓库副本
2. **创建分支** → `git checkout -b feature/your-feature`
3. **编写代码** → 遵循项目编码规范
4. **编写测试** → 确保新功能有相应测试
5. **提交代码** → `git commit -m "Add feature description"`
6. **推送分支** → `git push origin feature/your-feature`
7. **创建PR** → 在GitHub上创建Pull Request

### 代码规范
- **Python风格**: 遵循PEP 8规范
- **类型提示**: 所有函数必须有类型注解
- **文档字符串**: 使用Google风格的docstring
- **测试覆盖**: 新功能必须包含测试用例

---

## 📄 许可证

本项目采用 MIT 许可证。详情请参见 [LICENSE](LICENSE) 文件。

```
MIT License

Copyright (c) 2024 blueplus666

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

## 📞 联系方式

### 项目信息
- **项目主页**: [https://github.com/blueplus666/Open_Assistant_Manager](https://github.com/blueplus666/Open_Assistant_Manager)
- **问题跟踪**: [https://github.com/blueplus666/Open_Assistant_Manager/issues](https://github.com/blueplus666/Open_Assistant_Manager/issues)
- **功能讨论**: [https://github.com/blueplus666/Open_Assistant_Manager/discussions](https://github.com/blueplus666/Open_Assistant_Manager/discussions)

### 开发者
- **作者**: blueplus666
- **邮箱**: blueplus666@example.com
- **GitHub**: [@blueplus666](https://github.com/blueplus666)

### 社区支持
- **技术交流**: [GitHub Discussions](https://github.com/blueplus666/Open_Assistant_Manager/discussions)
- **Bug报告**: [GitHub Issues](https://github.com/blueplus666/Open_Assistant_Manager/issues)
- **Wiki**: [项目Wiki](https://github.com/blueplus666/Open_Assistant_Manager/wiki)

---

<div align="center">

**⭐ 如果这个项目对您有帮助，请给我们一个Star！**

[⭐ Star this project](https://github.com/blueplus666/Open_Assistant_Manager)

---

*Built with ❤️ using PySide6*

</div>
