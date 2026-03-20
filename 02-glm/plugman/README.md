# Plugman

一个功能完整的本地插件管理器，支持插件安装、卸载、启用、禁用、版本检查、依赖解析、插件隔离加载，以及通过插件机制扩展子命令。

## 特性

- **插件生命周期管理**: 安装、卸载、启用、禁用插件
- **依赖解析**: 自动解析插件依赖关系，检测冲突
- **版本检查**: 支持语义化版本比较和约束检查
- **插件隔离**: 支持隔离模式加载插件，避免模块冲突
- **子命令扩展**: 插件可以注册自己的 CLI 子命令
- **状态持久化**: 插件状态自动保存和恢复
- **多种配置格式**: 支持 YAML、JSON、TOML 格式的插件清单

## 安装

```bash
# 从源码安装
cd plugman
pip install -e .

# 安装开发依赖
pip install -e ".[dev]"
```

## 快速开始

### 基本命令

```bash
# 查看帮助
plugman --help

# 查看版本
plugman --version

# 安装插件
plugman install /path/to/plugin

# 安装并启用插件
plugman install -e /path/to/plugin

# 列出所有插件
plugman list

# 列出所有已启用的插件
plugman list --state enabled

# 查看插件详情
plugman info plugin-name

# 启用插件
plugman enable plugin-name

# 禁用插件
plugman disable plugin-name

# 卸载插件
plugman uninstall plugin-name

# 强制卸载（忽略依赖）
plugman uninstall -f plugin-name

# 检查所有插件状态
plugman check

# 检查特定插件
plugman check plugin-name
```

## 创建插件

### 插件目录结构

```
my-plugin/
├── plugin.yaml      # 或 plugin.json 或 pyproject.toml
├── main.py          # 插件主模块
└── ...
```

### 插件清单 (plugin.yaml)

```yaml
name: my-plugin
version: "1.0.0"
description: My awesome plugin
author: Your Name
entry_point: main.py:main
keywords:
  - example
  - plugin
dependencies:
  - click>=8.0.0
  - requests>=2.0.0
```

### 插件入口点

插件入口点格式为 `module_path:object_name`，其中 `object_name` 应该是一个 Click 命令对象：

```python
# main.py
import click

@click.command()
@click.option("--name", default="World", help="Name to greet")
def main(name: str):
    """My plugin command."""
    click.echo(f"Hello, {name}!")
```

### 安装示例插件

项目包含两个示例插件：

```bash
# 安装 hello 插件
plugman install examples/plugins/hello

# 安装 echo 插件
plugman install examples/plugins/echo

# 启用插件后，可以使用子命令
plugman enable hello
plugman hello --name "Plugman"

plugman enable echo
plugman echo "Hello Plugin" --uppercase
```

## 插件隔离

Plugman 支持隔离模式加载插件，每个插件在独立的模块命名空间中运行，避免不同插件之间的模块冲突：

```bash
# 以隔离模式安装（默认）
plugman install /path/to/plugin --isolated

# 以非隔离模式安装
plugman install /path/to/plugin --no-isolated
```

## 依赖管理

### 依赖声明

在 `plugin.yaml` 中声明依赖：

```yaml
dependencies:
  - click>=8.0.0
  - requests>=2.0.0,<3.0.0
  - pyyaml
```

### 版本约束

支持以下版本约束格式：

- `package>=1.0.0` - 大于等于
- `package>1.0.0` - 大于
- `package<=1.0.0` - 小于等于
- `package<1.0.0` - 小于
- `package==1.0.0` - 精确匹配
- `package!=1.0.0` - 不等于
- `package~=1.2.0` - 兼容版本（>=1.2.0, <1.3.0）

### 依赖冲突检测

```bash
# 检查插件依赖状态
plugman check plugin-name

# 查看插件详细信息（包含依赖）
plugman info plugin-name
```

## API 使用

```python
from pathlib import Path
from plugman.core.manager import PluginManager

# 创建管理器
manager = PluginManager(plugins_dir=Path("~/.plugman/plugins"))

# 安装插件
plugin = manager.install(Path("/path/to/plugin"), enable=True)

# 获取插件
plugin = manager.get_plugin("my-plugin")

# 列出插件
plugins = manager.list_plugins()
enabled_plugins = manager.list_plugins(state=PluginState.ENABLED)

# 启用/禁用
manager.enable("my-plugin")
manager.disable("my-plugin")

# 卸载
manager.uninstall("my-plugin")

# 检查依赖冲突
conflicts = manager.check_dependencies("my-plugin")

# 获取插件命令
command = manager.get_command("my-plugin")
```

## 项目结构

```
plugman/
├── plugman/
│   ├── __init__.py
│   ├── cli.py              # CLI 入口
│   ├── core/
│   │   ├── __init__.py
│   │   ├── plugin.py       # 插件数据结构
│   │   ├── manager.py      # 插件管理器
│   │   ├── loader.py       # 插件加载器
│   │   ├── dependency.py   # 依赖解析
│   │   └── version.py      # 版本检查
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── install.py
│   │   ├── uninstall.py
│   │   ├── enable.py
│   │   ├── disable.py
│   │   ├── list.py
│   │   ├── info.py
│   │   └── check.py
│   └── utils/
│       ├── __init__.py
│       ├── console.py
│       └── formatting.py
├── examples/
│   └── plugins/
│       ├── hello/
│       │   ├── plugin.yaml
│       │   └── hello.py
│       └── echo/
│           ├── plugin.yaml
│           └── echo.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_core.py
│   ├── test_loader.py
│   ├── test_manager.py
│   └── test_cli.py
├── pyproject.toml
└── README.md
```

## 运行测试

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行所有测试
pytest

# 运行测试并显示覆盖率
pytest --cov=plugman

# 运行特定测试文件
pytest tests/test_core.py
```

## 许可证

MIT License
