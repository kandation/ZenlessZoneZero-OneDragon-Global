"""
Plugin module loading utilities

Provides shared utility functions for plugin-style file discovery and dynamic imports.
Used by both ApplicationFactoryManager and AppSettingManager.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

from one_dragon.base.operation.application.plugin_info import PluginSource
from one_dragon.utils.file_utils import find_src_dir


def resolve_module_name(
    file_path: Path,
    source: PluginSource,
    base_dir: Path,
) -> tuple[str, Path] | None:
    """
    Resolve dotted module name and module_root from file path and plugin source.

    Args:
        file_path: Absolute path to the .py file
        source: Plugin source
        base_dir: Scan root directory (ignored for BUILTIN, uses find_src_dir; used as-is for THIRD_PARTY)

    Returns:
        (module_name, module_root) or None (if resolution fails)
    """
    module_root = find_src_dir(file_path) if source == PluginSource.BUILTIN else base_dir
    if module_root is None:
        return None

    try:
        relative_path = file_path.relative_to(module_root)
    except ValueError:
        return None

    rel_parts = relative_path.parts
    module_name = ".".join([*rel_parts[:-1], file_path.stem])
    return module_name, module_root


def ensure_sys_path(directory: Path, added_paths: set[str] | None = None) -> None:
    """
    Ensure a directory is in sys.path (for third-party plugins).

    Args:
        directory: Directory to add
        added_paths: Optional set of already added paths for deduplication tracking
    """
    dir_str = str(directory.resolve())
    if dir_str not in sys.path:
        if added_paths is None or dir_str not in added_paths:
            sys.path.insert(0, dir_str)
            if added_paths is not None:
                added_paths.add(dir_str)


def import_module_from_file(
    file_path: Path,
    module_name: str,
    module_root: Path,
    *,
    reload: bool = False,
) -> ModuleType:
    """
    Import a module via spec_from_file_location, automatically handling intermediate packages.

    Args:
        file_path: Absolute path to the .py file
        module_name: Dotted module name
        module_root: Module root directory (parent of the top-level package)
        reload: If True, force reload an already existing module

    Returns:
        Imported module

    Raises:
        ImportError: Module import failed
    """
    if not reload and module_name in sys.modules:
        return sys.modules[module_name]

    # See code.
    _ensure_parent_packages(module_name, module_root)

    # See code.
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法创建模块 spec: {file_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise

    return module


def _ensure_parent_packages(module_name: str, module_root: Path) -> None:
    """Ensure all intermediate packages of module_name are registered in sys.modules."""
    parts = module_name.split(".")
    for i in range(len(parts) - 1):
        pkg_name = ".".join(parts[: i + 1])
        if pkg_name in sys.modules:
            continue

        pkg_dir = module_root / Path(*parts[: i + 1])
        init_file = pkg_dir / "__init__.py"
        if init_file.exists():
            spec = importlib.util.spec_from_file_location(
                pkg_name, init_file, submodule_search_locations=[str(pkg_dir)]
            )
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                sys.modules[pkg_name] = mod
                try:
                    spec.loader.exec_module(mod)
                except Exception:
                    sys.modules.pop(pkg_name, None)
                    raise
        else:
            # __init__.py
            ns_pkg = ModuleType(pkg_name)
            ns_pkg.__path__ = [str(pkg_dir)]
            ns_pkg.__package__ = pkg_name
            sys.modules[pkg_name] = ns_pkg
