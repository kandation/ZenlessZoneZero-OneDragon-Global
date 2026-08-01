"""
Application factory manager

Provides a plugin-based application registration mechanism, supporting dynamic discovery and refresh of application factories.

Supports two plugin sources:
- BUILTIN: Built-in plugins, located in src/zzz_od/application directory
- THIRD_PARTY: Third-party plugins, located in plugins directory at project root
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from one_dragon.base.operation.application.application_factory import ApplicationFactory
from one_dragon.base.operation.application.plugin_info import (
    PluginInfo,
    PluginSource,
)
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon.utils.plugin_module_loader import (
    ensure_sys_path,
    import_module_from_file,
    resolve_module_name,
)
from one_dragon.i18n import Lng

if TYPE_CHECKING:
    from one_dragon.base.operation.one_dragon_context import OneDragonContext


class ApplicationFactoryManager:
    """
    Application factory manager

    Responsible for scanning, loading and refreshing application factories, providing a plugin-based application registration mechanism.
    """

    def __init__(self, ctx: OneDragonContext, plugin_dirs: list[tuple[Path, PluginSource]]):
        """
        Initialize application factory manager

        Args:
            ctx: OneDragon context
            plugin_dirs: List of plugin directories, each item is a (path, source) tuple
        """
        self.ctx: OneDragonContext = ctx
        self._plugin_dirs: list[tuple[Path, PluginSource]] = plugin_dirs
        self._factory_module_suffix: str = "_factory"
        self._const_module_suffix: str = "_const"
        self._plugin_infos: dict[str, PluginInfo] = {}  # {app_id: PluginInfo}
        self._scan_failures: list[tuple[Path, str]] = []  # See code.
        self._added_sys_paths: set[str] = set()  # sys.path

    @property
    def plugin_dirs(self) -> list[tuple[Path, PluginSource]]:
        """Get plugin directory list"""
        return self._plugin_dirs

    @property
    def plugin_infos(self) -> list[PluginInfo]:
        """Get all loaded plugin info"""
        return list(self._plugin_infos.values())

    @property
    def third_party_plugins(self) -> list[PluginInfo]:
        """Get third-party plugins"""
        return [p for p in self._plugin_infos.values() if p.is_third_party]

    def get_plugin_info(self, app_id: str) -> PluginInfo | None:
        """Get plugin information by app_id"""
        return self._plugin_infos.get(app_id)

    @property
    def scan_failures(self) -> list[tuple[Path, str]]:
        """Get failure records of the last scan"""
        return self._scan_failures

    def discover_factories(
        self,
        reload_modules: bool = False
    ) -> tuple[list[ApplicationFactory], list[ApplicationFactory]]:
        """
        Discover all application factories

        Scan all plugin directories to automatically discover and load application factory classes.

        Args:
            reload_modules: Whether to reload already loaded modules

        Returns:
            tuple[list[ApplicationFactory], list[ApplicationFactory]]:
                (non-default group factory list, default group factory list)
        """
        non_default_factories: list[ApplicationFactory] = []
        default_factories: list[ApplicationFactory] = []

        # See code.
        self._plugin_infos.clear()
        self._scan_failures.clear()

        for plugin_dir, source in self._plugin_dirs:
            if not plugin_dir.is_dir():
                continue
            non_default, default = self._scan_directory(plugin_dir, reload_modules, source)
            non_default_factories.extend(non_default)
            default_factories.extend(default)

        default_factories.sort(
            key=lambda factory: (
                factory.priority is None,
                factory.priority if factory.priority is not None else 0,
                factory.app_id,
            )
        )

        log.info(
            gt(Lng.OP_K_D5A27D4963)
            % (len(non_default_factories), len(default_factories), len(self._scan_failures))
        )
        return non_default_factories, default_factories

    def _scan_directory(
        self,
        directory: Path,
        reload_modules: bool = False,
        source: PluginSource = PluginSource.BUILTIN
    ) -> tuple[list[ApplicationFactory], list[ApplicationFactory]]:
        """
        Args:
            directory: 
            reload_modules: 
            source: 

        Returns:
            tuple: (, )
        """
        non_default_factories: list[ApplicationFactory] = []
        default_factories: list[ApplicationFactory] = []

        # .py ，
        factory_files: list[Path] = []
        const_files: list[Path] = []
        for f in directory.rglob("*.py"):
            if f.stem.endswith(self._factory_module_suffix):
                factory_files.append(f)
            elif f.stem.endswith(self._const_module_suffix):
                const_files.append(f)

        # factory  const
        conflict_dirs: set[Path] = set()
        for files, label in [
            (factory_files, '工厂'),
            (const_files, '常量'),
        ]:
            dir_to_files: dict[Path, list[Path]] = {}
            for f in files:
                dir_to_files.setdefault(f.parent, []).append(f)
            for parent_dir, grouped in dir_to_files.items():
                if len(grouped) > 1:
                    conflict_dirs.add(parent_dir)
                    names = ', '.join(f.name for f in grouped)
                    error_msg = f"同一目录下存在多个{label}文件: {names}"
                    for f in grouped:
                        self._scan_failures.append((f, error_msg))
                    log.warning(*log_pt('Multiple %(p1)s files found in directory %(p0)s, skipped: %(p2)s', parent_dir, label, names))

        for factory_file in factory_files:
            if factory_file.parent in conflict_dirs:
                continue
            try:
                result = self._load_factory_from_file(factory_file, reload_modules, source, directory)
                if result is None:
                    self._scan_failures.append((factory_file, "No ApplicationFactory subclass found"))
                    continue

                factory, is_default = result
                if is_default:
                    default_factories.append(factory)
                else:
                    non_default_factories.append(factory)
            except Exception as e:
                error_msg = f"{type(e).__name__}: {str(e)}"
                self._scan_failures.append((factory_file, error_msg))
                log.warning(*log_pt('Load factory file %(p0)s failed: %(p1)s', factory_file, error_msg))

        return non_default_factories, default_factories

    def _load_factory_from_file(
        self,
        factory_file: Path,
        reload_modules: bool = False,
        source: PluginSource = PluginSource.BUILTIN,
        base_dir: Path | None = None
    ) -> tuple[ApplicationFactory, bool] | None:
        """
        Load factory class from file

        Each factory module should contain only one subclass of ApplicationFactory.
        Uniformly use spec_from_file_location to load all types of plugins.
        For THIRD_PARTY plugins, add the plugins directory to sys.path to support relative imports.

        Args:
            factory_file: Path to the factory file
            reload_modules: Whether to reload modules
            source: Plugin origin
            base_dir: Scan root directory (passed by _scan_directory)

        Returns:
            tuple[ApplicationFactory, bool] | None:
                (factory instance, whether it belongs to the default group), returns None if no factory class found

        Raises:
            ImportError: Module import failure
            Other exceptions: Other errors during factory loading or instantiation
        """
        # 1.  module_name  module_root
        if base_dir is None:
            raise ImportError(f"缺少 base_dir: {factory_file}")
        result = resolve_module_name(factory_file, source, base_dir)
        if result is None:
            raise ImportError(f"无法解析模块路径: {factory_file}")
        module_name, module_root = result

        # 2. ：
        try:
            relative_path = factory_file.relative_to(module_root)
        except ValueError as e:
            raise ImportError(f"无法计算相对路径: {factory_file}") from e
        rel_parts = relative_path.parts
        if source == PluginSource.THIRD_PARTY and len(rel_parts) < 2:
            raise ImportError(
                f"第三方插件不能直接放在 plugins 根目录: {factory_file.name}，"
                f"请放在子目录中（如 plugins/my_plugin/{factory_file.name}）"
            )

        # 3. THIRD_PARTY ： plugins  sys.path
        if source == PluginSource.THIRD_PARTY:
            ensure_sys_path(module_root, self._added_sys_paths)

        # 4. /
        if module_name in sys.modules:
            if reload_modules:
                unload_prefix = self._get_unload_prefix(module_name, source, rel_parts)
                if unload_prefix:
                    self._unload_plugin_modules(unload_prefix)
                module = import_module_from_file(factory_file, module_name, module_root, reload=True)
            else:
                module = sys.modules[module_name]
        else:
            module = import_module_from_file(factory_file, module_name, module_root)

        # 5. （）
        factory_result = self._find_factory_in_module(
            module, module_name, factory_file, source
        )

        return factory_result

    def _get_unload_prefix(
        self,
        module_name: str,
        source: PluginSource,
        rel_parts: tuple[str, ...]
    ) -> str | None:
        """
        Get the module prefix to unload during hot update

        - THIRD_PARTY: Unload the entire plugin package (e.g., my_plugin and all its submodules)
        - BUILTIN: Only unload modules under the current application directory (e.g., modules under zzz_od.application.xxx)

        Args:
            module_name: Full module name
            source: Plugin origin
            rel_parts: Relative path parts (path segments after module_root)

        Returns:
            str | None: Module prefix to be unloaded
        """
        if source == PluginSource.THIRD_PARTY:
            # ：（）
            return rel_parts[0] if rel_parts else None
        else:
            # BUILTIN:  factory
            # zzz_od.application.xxx.xxx_factory -> zzz_od.application.xxx
            parent, _, _ = module_name.rpartition('.')
            return parent or None

    def _unload_plugin_modules(self, pkg_name: str) -> None:
        """
        Args:
            pkg_name:
        """
        modules_to_remove = [
            name for name in sys.modules
            if name == pkg_name or name.startswith(f"{pkg_name}.")
        ]
        for name in modules_to_remove:
            del sys.modules[name]
        log.debug(*log_pt('Uninstall plugin module: %(p0)s', modules_to_remove))

    def _find_factory_in_module(
        self,
        module: ModuleType,
        module_name: str,
        factory_file: Path,
        source: PluginSource
    ) -> tuple[ApplicationFactory, bool] | None:
        """
        Find factory class in module

        Each factory module should contain only one subclass of ApplicationFactory.
        Exceptions during instantiation propagate upward, and the caller records them in failures.

        Args:
            module: Loaded module
            module_name: Module name
            factory_file: Path to the factory file
            source: Plugin origin

        Returns:
            tuple | None: (factory instance, whether it belongs to the default group), returns None if no factory class found

        Raises:
            Exception: Factory instantiation or metadata reading failure
        """
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, ApplicationFactory)
                and attr is not ApplicationFactory
                and hasattr(attr, '__module__')
                and attr.__module__ == module_name
            ):
                factory = attr(self.ctx)
                is_default = factory.default_group
                self._register_plugin_metadata(
                    factory, factory_file, module_name, source
                )
                log.debug(*log_pt('Load factory: %(p0)s (default_group=%(p1)s)', attr_name, is_default))
                return factory, is_default

        return None

    def _register_plugin_metadata(
        self,
        factory: ApplicationFactory,
        factory_file: Path,
        factory_module_name: str,
        source: PluginSource
    ) -> PluginInfo:
        """
        Validate and register plugin metadata

        Read plugin metadata from the factory object and the corresponding const module,
        validate required fields and APP_ID uniqueness, then register to _plugin_infos.

        Args:
            factory: Factory instance
            factory_file: Path to the factory file
            factory_module_name: Factory module name
            source: Plugin origin (determined by the caller based on the scan directory)

        Returns:
            PluginInfo: Plugin information
        """
        # factory
        plugin_info = PluginInfo(
            app_id=factory.app_id,
            app_name=factory.app_name,
            default_group=factory.default_group,
            source=source,
            plugin_dir=factory_file.parent,
            factory_module=factory_module_name,
        )

        # factory  const
        const_file = None
        for f in factory_file.parent.iterdir():
            if f.is_file() and f.suffix == '.py' and f.stem.endswith(self._const_module_suffix):
                const_file = f
                break

        if const_file is None:
            raise ImportError(f"插件 {factory.app_id} 缺少 *{self._const_module_suffix}.py 文件")

        # factory  + const
        package_prefix, _, _ = factory_module_name.rpartition('.')
        const_module_name = f"{package_prefix}.{const_file.stem}" if package_prefix else const_file.stem

        if const_module_name in sys.modules:
            const_module = sys.modules[const_module_name]
        else:
            try:
                const_module = importlib.import_module(const_module_name)
            except (ImportError, ModuleNotFoundError) as e:
                raise ImportError(f"插件 {factory.app_id} 缺少必需的元数据模块 {const_module_name}") from e

        plugin_info.const_module = const_module_name

        # APP_ID
        if factory.app_id in self._plugin_infos:
            existing = self._plugin_infos[factory.app_id]
            raise ImportError(
                f"重复的 APP_ID '{factory.app_id}'，"
                f"当前模块 {const_module_name}，"
                f"首次注册于 {existing.const_module}"
            )

        # See code.
        plugin_info.author = getattr(const_module, 'PLUGIN_AUTHOR', '')
        plugin_info.homepage = getattr(const_module, 'PLUGIN_HOMEPAGE', '')
        plugin_info.version = getattr(const_module, 'PLUGIN_VERSION', '')
        plugin_info.description = getattr(const_module, 'PLUGIN_DESCRIPTION', '')

        # （）
        self._plugin_infos[plugin_info.app_id] = plugin_info

        return plugin_info
