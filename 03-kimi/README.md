# Plugman - 本地插件管理器

Plugman 是一个功能强大的命令行工具，用于管理本地插件。它支持插件的安装、卸载、启用、禁用、版本检查、依赖解析、插件隔离加载，以及通过插件机制扩展子命令。

## 特性

- **插件管理**: 安装、卸载、启用、禁用插件
- **依赖解析**: 自动解析和验证插件依赖关系
- **版本控制**: 支持语义化版本控制 (SemVer)
- **隔离加载**: 插件在隔离环境中加载，避免冲突
- **命令扩展**: 插件可以注册自定义子命令
- **依赖树查看**: 可视化展示插件依赖关系

## 安装

```bash
# 克隆仓库
git clone <repository-url>
cd plugman

# 安装依赖
pip install -e .

# 或者使用 pip 直接安装
pip install .
```

## 快速开始

```bash
# 查看帮助
plugman --help

# 列出已安装的插件
plugman list

# 安装插件
plugman install ./my-plugin
plugman install https://example.com/plugin.zip

# 启用/禁用插件
plugman enable my-plugin
plugman disable my-plugin

# 查看插件信息
plugman info my-plugin

# 卸载插件
plugman uninstall my-plugin

# 检查更新
plugman check

# 查看依赖树
plugman tree my-plugin
```

## 插件开发

### 插件结构

一个基本的插件目录结构如下：

```
my-plugin/
├── plugin.json      # 插件清单文件
├── plugin.py        # 插件入口点
└── data/            # 插件数据目录（可选）
```

### plugin.json

```json
{
  "metadata": {
    "name": "my-plugin",
    "version": "1.0.0",
    "description": "My awesome plugin",
    "author": "Your Name",
    "email": "your@email.com",
    "url": "https://github.com/yourname/my-plugin",
    "license": "MIT",
    "tags": ["utility", "tools"],
    "entry_point": "plugin.py"
  },
  "dependencies": [
    {
      "name": "base-plugin",
      "version_constraint": ">=1.0.0",
      "optional": false
    }
  ]
}
```

### plugin.py

```python
"""My Plugin"""

class Plugin:
    """Plugin class - 必须包含 Plugin 类或 initialize/setup 函数"""
    
    def __init__(self, context=None):
        self.context = context
        if context:
            self.logger = context.logger
    
    def load(self):
        """Called when plugin is loaded"""
        pass
    
    def unload(self):
        """Called when plugin is unloaded"""
        pass
    
    def get_commands(self):
        """Return dict of command_name -> handler for CLI extension"""
        return {
            "my-cmd": self.handle_command
        }
    
    def handle_command(self, args):
        """Handle custom command"""
        print("Hello from my plugin!")
        return 0
```

### 版本约束

支持以下版本约束格式：

- `*` 或空 - 匹配任何版本
- `1.0.0` - 精确匹配
- `>1.0.0` - 大于
- `<1.0.0` - 小于
- `>=1.0.0` - 大于等于
- `<=1.0.0` - 小于等于
- `^1.0.0` - 兼容版本（不改变主版本号）
- `~1.0.0` - 近似版本（不改变次版本号）
- `>=1.0.0,<2.0.0` - 范围约束

## CLI 命令

### 核心命令

| 命令 | 描述 |
|------|------|
| `list` | 列出已安装的插件 |
| `install <source>` | 安装插件（支持本地路径或 URL） |
| `uninstall <name>` | 卸载插件 |
| `enable <name>` | 启用插件 |
| `disable <name>` | 禁用插件 |
| `info <name>` | 显示插件详细信息 |
| `check [name]` | 检查插件更新 |
| `tree <name>` | 显示插件依赖树 |
| `config` | 管理配置 |

### 配置管理

```bash
# 查看所有配置
plugman config list

# 获取配置项
plugman config get plugin_dir

# 设置配置项
plugman config set log_level DEBUG
```

### 全局选项

| 选项 | 描述 |
|------|------|
| `--version` | 显示版本信息 |
| `--config <path>` | 指定配置文件路径 |
| `--verbose, -v` | 启用详细输出 |

## 配置

配置文件位于 `~/.plugman/config.json`：

```json
{
  "plugin_dir": "~/.plugman/plugins",
  "data_dir": "~/.plugman/data",
  "log_level": "INFO",
  "auto_enable": true,
  "check_updates": true,
  "registry_url": ""
}
```

## 测试

```bash
# 运行所有测试
python -m unittest discover tests

# 运行特定测试
python -m unittest tests.test_version
python -m unittest tests.test_plugin
python -m unittest tests.test_dependency_resolver
python -m unittest tests.test_plugin_manager
```

## 项目结构

```
plugman/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── plugin.py              # 插件数据模型
│   ├── plugin_manager.py      # 插件管理器
│   ├── dependency_resolver.py # 依赖解析器
│   └── isolated_loader.py     # 隔离加载器
├── cli/
│   ├── __init__.py
│   ├── main.py                # CLI 入口
│   └── commands.py            # CLI 命令
├── utils/
│   ├── __init__.py
│   ├── version.py             # 版本工具
│   ├── config.py              # 配置管理
│   └── logger.py              # 日志工具
└── tests/                     # 测试文件
```

## 依赖

- Python >= 3.8
- 无第三方依赖（标准库实现）

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
