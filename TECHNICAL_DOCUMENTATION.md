# Open Assistant Manager - 技术文档

## 项目概述

Open Assistant Manager 是一个基于PySide6开发的现代化文件管理器，采用树状结构展示文件系统，提供强大的文件预览、搜索和管理功能。项目采用MVC架构设计，代码结构清晰，扩展性良好。

## 技术架构

### 核心框架
- **GUI框架**: PySide6 (Qt for Python)
- **架构模式**: MVC (Model-View-Controller)
- **开发语言**: Python 3.8+
- **操作系统**: Windows 10/11 (主要)

### 项目结构

```
Open_Assistant_Manager/
├── controllers/           # 控制器层
│   ├── main_controller.py      # 主控制器
│   └── tree_controller.py      # 树控制器
├── models/                # 数据模型层
│   ├── tree_model.py           # 树模型
│   ├── file_node.py            # 文件节点模型
│   ├── config_manager.py       # 配置管理器
│   └── cache_manager.py        # 缓存管理器
├── services/              # 服务层
│   ├── preview_manager.py      # 预览管理器
│   ├── image_preview_service.py # 图片预览服务
│   ├── pdf_preview_service.py  # PDF预览服务
│   ├── code_preview_service.py # 代码预览服务
│   ├── markdown_preview_service.py # Markdown预览服务
│   ├── search_service.py       # 搜索服务
│   ├── async_loader.py         # 异步加载器
│   └── drag_drop_service.py    # 拖拽服务
├── views/                 # 视图层
│   ├── main_window.py          # 主窗口
│   ├── dialogs/                # 对话框
│   └── widgets/                # 自定义控件
├── utils/                 # 工具类
│   ├── file_utils.py           # 文件工具
│   ├── icon_provider.py        # 图标提供者
│   └── app_initializer.py      # 应用初始化器
├── resources/             # 资源文件
│   ├── styles/                 # 样式表
│   └── icons/                  # 图标资源
├── data/                  # 数据文件
│   ├── config.yaml            # 配置文件
│   └── state.json             # 状态文件
└── docs/                  # 文档
```

## 核心功能模块

### 1. 文件树管理

#### TreeModel (models/tree_model.py)
- **功能**: 管理文件系统的树状结构
- **特性**:
  - 异步加载目录内容
  - 虚拟加载（仅加载可见节点）
  - 实时状态缓存
  - 智能排序和过滤

#### FileNode (models/file_node.py)
- **功能**: 封装单个文件/目录的信息
- **属性**:
  - 文件名、大小、修改时间
  - 文件类型和图标
  - 权限和属性
  - 子节点集合

#### TreeController (controllers/tree_controller.py)
- **功能**: 控制文件树的交互逻辑
- **职责**:
  - 文件选择处理
  - 上下文菜单
  - 键盘快捷键
  - 拖拽操作

### 2. 预览系统

#### PreviewManager (services/preview_manager.py)
- **功能**: 统一管理所有预览服务
- **架构**: 插件化设计，支持动态扩展
- **预览类型**:
  - 图片预览 (.png, .jpg, .jpeg, .gif, .bmp, .webp, .ico)
  - PDF预览 (.pdf)
  - 代码预览 (.py, .js, .java, .cpp, .h, .cs, .go, .rs等)
  - 文本预览 (.txt, .log, .csv, .json, .xml, .yaml等)
  - Markdown预览 (.md, .markdown)

#### 预览服务实现
```python
# 图片预览服务
class ImagePreviewService:
    def load_file(self, file_path) -> QWidget
    def get_preview(self, image_data) -> QPixmap

# PDF预览服务  
class PDFPreviewService:
    def load_file(self, file_path) -> QWidget
    def get_page_count(self) -> int
    def render_page(self, page_number) -> QImage

# 代码预览服务
class CodePreviewService:
    def load_file(self, file_path) -> QWidget
    def get_syntax_highlighting(self) -> str
    def get_line_numbers(self) -> bool
```

### 3. 搜索功能

#### SearchService (services/search_service.py)
- **功能**: 提供全文搜索功能
- **特性**:
  - 实时搜索（输入时即时结果）
  - 正则表达式支持
  - 文件类型过滤
  - 搜索结果高亮显示
  - 搜索历史记录

#### 搜索算法
```python
def search_files(self, query: str, directory: str = None) -> List[SearchResult]:
    """
    搜索算法：
    1. 获取目标目录下的所有文件
    2. 应用文件类型过滤器
    3. 执行文件名匹配
    4. 执行文件内容搜索（可选）
    5. 返回排序结果
    """
```

### 4. 缓存系统

#### CacheManager (models/cache_manager.py)
- **功能**: 管理应用缓存数据
- **缓存内容**:
  - 目录结构缓存
  - 文件元数据缓存
  - 预览图像缓存
  - 搜索结果缓存
- **策略**:
  - LRU (Least Recently Used) 算法
  - 内存使用限制
  - 自动清理过期数据

#### 缓存实现
```python
class CacheManager:
    def __init__(self, max_size: int = 100 * 1024 * 1024):  # 100MB
        self._cache = {}
        self._access_order = []
        self._max_size = max_size
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存项"""
        if key in self._cache:
            # 更新访问顺序
            self._update_access_order(key)
            return self._cache[key]
        return None
    
    def set(self, key: str, value: Any, size: int = 0):
        """设置缓存项"""
        # 检查内存限制
        if self._get_total_size() + size > self._max_size:
            self._evict_lru()
        
        self._cache[key] = value
        self._access_order.append(key)
```

### 5. 异步加载

#### AsyncLoader (services/async_loader.py)
- **功能**: 管理后台异步操作
- **支持操作**:
  - 目录扫描
  - 文件预览生成
  - 搜索任务
  - 缓存预加载
- **并发控制**: 
  - 线程池管理
  - 任务优先级队列
  - 进度回调机制

#### 异步加载示例
```python
class AsyncLoader:
    def load_directory_async(self, path: str, callback: Callable):
        """异步加载目录"""
        def worker():
            try:
                # 扫描目录
                nodes = self._scan_directory(path)
                # 加载图标
                for node in nodes:
                    node.icon = self._load_icon_async(node.path)
                # 回调结果
                callback(nodes)
            except Exception as e:
                callback([], error=str(e))
        
        self._executor.submit(worker)
```

### 6. 配置管理

#### ConfigManager (models/config_manager.py)
- **功能**: 管理应用配置
- **配置类型**:
  - 界面设置（主题、布局、语言）
  - 预览设置（默认预览器、缓存大小）
  - 搜索设置（索引范围、文件类型）
  - 快捷键设置

#### 配置文件结构 (data/config.yaml)
```yaml
ui:
  theme: "dark"  # light, dark, auto
  language: "zh_CN"
  layout: "split"  # single, split, tabs
  
preview:
  default_viewer: "built_in"
  cache_size: 100  # MB
  image_quality: "high"  # low, medium, high
  
search:
  index_all_files: false
  include_hidden: false
  file_types: [".txt", ".py", ".js", ".md"]
  
shortcuts:
  "Ctrl+F": "search"
  "F5": "refresh"
  "Delete": "delete"
```

## 用户界面设计

### 主窗口布局
```
┌─────────────────────────────────────────────┐
│ 菜单栏 [文件] [编辑] [视图] [工具] [帮助]   │
├─────────────────────────────────────────────┤
│ 工具栏 [新建] [搜索] [刷新] [设置]         │
├──────────────┬──────────────────────────────┤
│              │                             │
│   文件树     │        预览区域              │
│              │                             │
│   [目录]     │    ┌─────────────────────┐  │
│   ├── 文件1  │    │   文件内容预览       │  │
│   ├── 文件2  │    │                     │  │
│   └── 文件3  │    └─────────────────────┘  │
│              │                             │
├──────────────┴──────────────────────────────┤
│ 状态栏 [文件数] [选中文件] [进度]           │
└─────────────────────────────────────────────┘
```

### 自定义控件

#### ScrollablePreviewWidget (views/widgets/scrollable_preview_widget.py)
- **功能**: 可滚动的预览容器
- **特性**:
  - 动态大小调整
  - 平滑滚动
  - 预览缩放支持
  - 快捷键导航

#### PreviewToolbar (views/widgets/preview_toolbar.py)
- **功能**: 预览工具栏
- **功能按钮**:
  - 缩放控制 (放大/缩小/适合窗口)
  - 全屏模式
  - 打印预览
  - 另存为

#### SearchBar (views/widgets/search_bar.py)
- **功能**: 搜索输入框
- **特性**:
  - 自动补全
  - 搜索历史
  - 实时搜索
  - 高级过滤器

## 性能优化

### 1. 虚拟化加载
```python
class VirtualTreeModel(QAbstractItemModel):
    """虚拟树模型 - 只加载可见节点"""
    
    def __init__(self):
        self.visible_nodes = []  # 只存储可见节点
        self.node_cache = {}     # 节点缓存
    
    def data(self, index, role):
        if not index.isValid():
            return None
        
        node_id = index.internalId()
        if node_id not in self.node_cache:
            self.node_cache[node_id] = self._load_node(node_id)
        
        return self.node_cache[node_id]
```

### 2. 内存管理
- **对象池**: 重用预览控件对象
- **弱引用**: 避免循环引用导致的内存泄漏
- **及时清理**: 自动释放不用的资源

### 3. 缓存策略
- **多级缓存**: 内存 → 磁盘 → 网络
- **智能预加载**: 预测用户需求，提前加载
- **缓存失效**: 基于时间和访问频率的自动清理

## 扩展性设计

### 1. 插件系统
```python
class PluginManager:
    """插件管理器"""
    
    def __init__(self):
        self._plugins = {}
    
    def register_plugin(self, name: str, plugin: BasePlugin):
        """注册插件"""
        self._plugins[name] = plugin
    
    def get_plugin(self, name: str) -> Optional[BasePlugin]:
        """获取插件"""
        return self._plugins.get(name)

class BasePlugin:
    """插件基类"""
    
    def get_name(self) -> str:
        raise NotImplementedError
    
    def get_version(self) -> str:
        raise NotImplementedError
    
    def get_description(self) -> str:
        raise NotImplementedError
    
    def on_install(self):
        pass
    
    def on_uninstall(self):
        pass
```

### 2. 预览扩展
```python
class CustomPreviewService:
    """自定义预览服务"""
    
    def can_handle(self, file_path: str) -> bool:
        """判断是否能处理此文件"""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in ['.custom', '.special']
    
    def load_file(self, file_path: str) -> QWidget:
        """加载并返回预览控件"""
        return CustomPreviewWidget(file_path)
```

### 3. 主题系统
```python
class ThemeManager:
    """主题管理器"""
    
    def __init__(self):
        self._themes = {}
        self._current_theme = None
    
    def register_theme(self, name: str, theme_data: dict):
        """注册主题"""
        self._themes[name] = theme_data
    
    def apply_theme(self, name: str):
        """应用主题"""
        if name in self._themes:
            self._current_theme = name
            self._apply_style_sheet(self._themes[name])
```

## 开发规范

### 1. 代码规范
- **PEP 8**: Python代码风格规范
- **类型提示**: 所有函数和方法必须有类型注解
- **文档字符串**: 使用Google风格的docstring
- **单元测试**: 核心功能必须覆盖测试

### 2. 架构原则
- **单一职责**: 每个类只有一个责任
- **开放封闭**: 对扩展开放，对修改封闭
- **依赖倒置**: 依赖抽象而不是具体实现
- **接口隔离**: 客户端不应该依赖不需要的接口

### 3. 错误处理
```python
def safe_operation(func):
    """安全操作装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except FileNotFoundError:
            logger.warning(f"文件不存在: {args[0]}")
            return None
        except PermissionError:
            logger.warning(f"权限不足: {args[0]}")
            return None
        except Exception as e:
            logger.error(f"操作失败: {e}")
            return None
    return wrapper
```

## 部署和分发

### 1. 依赖管理
```bash
# requirements.txt
PySide6>=6.0.0
PyYAML>=6.0
psutil>=5.8.0
watchdog>=2.1.0

# 开发依赖
pytest>=6.0.0
pytest-cov>=2.10.0
black>=21.0.0
flake8>=3.8.0
```

### 2. 打包配置 (PyInstaller)
```python
# build.spec
block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('resources', 'resources'),
        ('data', 'data'),
    ],
    hiddenimports=[
        'PySide6.QtCore',
        'PySide6.QtWidgets',
        'PySide6.QtGui',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
```

### 3. 安装程序
- **NSIS**: Windows安装程序
- **MSI**: Microsoft Installer包
- **Squirrel**: 自动更新支持

## 测试策略

### 1. 单元测试
```python
class TestTreeModel(unittest.TestCase):
    def setUp(self):
        self.model = TreeModel()
        self.temp_dir = tempfile.mkdtemp()
    
    def test_add_node(self):
        """测试添加节点"""
        node = FileNode("test.txt", self.temp_dir)
        result = self.model.add_node(node)
        self.assertTrue(result)
        self.assertIn(node, self.model.nodes)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
```

### 2. 集成测试
```python
class TestFileManagerIntegration(unittest.TestCase):
    def test_full_workflow(self):
        """测试完整工作流程"""
        # 1. 启动应用
        app = create_test_app()
        
        # 2. 创建测试文件
        test_files = self.create_test_files()
        
        # 3. 验证文件加载
        self.verify_file_loading(app, test_files)
        
        # 4. 验证预览功能
        self.verify_preview_functionality(app, test_files)
        
        # 5. 验证搜索功能
        self.verify_search_functionality(app)
```

### 3. 性能测试
```python
class PerformanceTest(unittest.TestCase):
    def test_large_directory_loading(self):
        """测试大目录加载性能"""
        start_time = time.time()
        
        # 创建包含10000个文件的大目录
        large_dir = self.create_large_directory(10000)
        
        # 加载并测量时间
        model = TreeModel()
        model.load_directory(large_dir)
        
        load_time = time.time() - start_time
        
        # 验证性能要求 (5秒内完成)
        self.assertLess(load_time, 5.0)
```

## 故障排除

### 1. 常见问题

#### 应用启动失败
```
问题: 应用程序无法启动
原因: 依赖库缺失或版本不兼容
解决: 
1. 检查Python版本 (>=3.8)
2. 重新安装依赖: pip install -r requirements.txt
3. 检查PySide6版本兼容性
```

#### 文件树加载缓慢
```
问题: 目录树加载很慢
原因: 目录包含大量文件或网络路径
解决:
1. 启用虚拟加载模式
2. 调整缓存设置
3. 使用异步加载
```

#### 预览功能异常
```
问题: 文件预览显示异常
原因: 文件格式不支持或预览服务错误
解决:
1. 检查文件类型支持列表
2. 查看预览服务日志
3. 重新安装预览依赖
```

### 2. 调试技巧

#### 启用调试模式
```python
# 设置环境变量
os.environ['DEBUG'] = '1'

# 或在代码中启用
if os.getenv('DEBUG'):
    import logging
    logging.basicConfig(level=logging.DEBUG)
```

#### 日志分析
```python
# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
```

#### 性能分析
```python
import cProfile

def profile_function(func):
    def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        result = func(*args, **kwargs)
        profiler.disable()
        profiler.print_stats()
        return result
    return wrapper
```

## 贡献指南

### 1. 开发环境设置
```bash
# 1. 克隆仓库
git clone https://github.com/blueplus666/Open_Assistant_Manager.git

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 安装开发依赖
pip install -r requirements-dev.txt

# 5. 运行测试
pytest tests/

# 6. 启动应用
python main.py
```

### 2. 代码贡献流程
1. **Fork项目** → 创建个人分支
2. **创建功能分支** → `git checkout -b feature/new-feature`
3. **编写代码** → 遵循代码规范
4. **编写测试** → 确保测试覆盖率
5. **提交代码** → `git commit -m "Add new feature"`
6. **推送分支** → `git push origin feature/new-feature`
7. **创建PR** → 提供详细描述

### 3. 代码审查清单
- [ ] 代码符合PEP 8规范
- [ ] 包含适当的类型提示
- [ ] 编写了文档字符串
- [ ] 添加了单元测试
- [ ] 性能影响最小化
- [ ] 错误处理完善
- [ ] 日志记录适当

## 版本历史

### v1.0.0 (当前版本)
- ✅ 基础文件树管理
- ✅ 文件预览功能 (图片、PDF、文本、代码、Markdown)
- ✅ 搜索功能
- ✅ 配置管理
- ✅ 缓存系统
- ✅ 异步加载
- ✅ 拖拽支持

### v1.1.0 (计划中)
- 🔲 Office文件预览支持
- 🔲 插件系统
- 🔲 主题系统
- 🔲 多标签页支持
- 🔲 云存储集成
- 🔲 自动更新机制

## 许可证

本项目采用 MIT 许可证。详情请参见 [LICENSE](LICENSE) 文件。

## 联系信息

- **项目主页**: https://github.com/blueplus666/Open_Assistant_Manager
- **问题反馈**: https://github.com/blueplus666/Open_Assistant_Manager/issues
- **功能请求**: https://github.com/blueplus666/Open_Assistant_Manager/discussions
- **邮箱**: blueplus666@example.com

---

*本文档将随着项目发展持续更新*
