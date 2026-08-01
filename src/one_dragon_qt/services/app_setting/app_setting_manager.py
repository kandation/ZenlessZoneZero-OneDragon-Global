"""
Application settings manager

Scans *_app_setting.py based on plugin directories discovered by factory_manager,
automatically builds app_id → setting callback mapping, and handles distribution and display of setting interfaces.

Supports two setting interface display modes:
- INTERFACE: Push into secondary setting interface (replaces main content, navigate with back button)
- FLYOUT: Create and display a Flyout each time via class method
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from one_dragon.base.operation.application.plugin_info import PluginSource
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon.utils.plugin_module_loader import (
    ensure_sys_path,
    import_module_from_file,
    resolve_module_name,
)
from one_dragon_qt.services.app_setting.app_setting_provider import (
    AppSettingProvider,
    GroupIdMixin,
    SettingType,
)

if TYPE_CHECKING:
    from one_dragon.base.operation.one_dragon_context import OneDragonContext
    from one_dragon_qt.view.setting.app_notify_setting_interface import (
        NotifySettingInterface,
    )
    from one_dragon_qt.widgets.base_interface import BaseInterface
    from one_dragon_qt.widgets.page_stack_wrapper import PageStackWrapper
    from one_dragon_qt.widgets.pivot_navi_interface import PivotNavigatorInterface


class AppSettingManager(QObject):
    """
    Application settings manager

    Responsible for scanning, registering, and distributing application setting interfaces.
    """

    ready = Signal()

    def __init__(self, ctx: OneDragonContext) -> None:
        super().__init__()
        self.ctx: OneDragonContext = ctx
        self._setting_module_suffix: str = "_app_setting"
        self._interface_cache: dict[tuple[int, type], BaseInterface] = {}
        self._notify_interface_cache: dict[int, NotifySettingInterface] = {}
        self._app_setting_map: dict[str, Callable[..., None]] = {}

    # ───  API ─────────────────────────────────────────

    def discover(self) -> None:
        """Execute settings provider scan and emit ready signal."""
        self._discover_providers()
        self.ready.emit()

    @property
    def settable_app_ids(self) -> set[str]:
        """Return the set of all registered app_ids for which settings exist."""
        return set(self._app_setting_map)

    def show_app_setting(
        self, app_id: str, parent: QWidget, group_id: str, target: QWidget,
    ) -> None:
        """Look up and invoke the corresponding settings callback by app_id."""
        handler = self._app_setting_map.get(app_id)
        if handler is not None:
            handler(parent=parent, group_id=group_id, target=target)

    def show_notify_setting(self, parent: QWidget) -> None:
        """Push into notification settings interface."""
        from one_dragon_qt.view.setting.app_notify_setting_interface import (
            NotifySettingInterface,
        )

        pivot_navi = self._find_pivot_navigator(parent)
        if pivot_navi is None:
            return

        cache_key = id(pivot_navi)
        if cache_key not in self._notify_interface_cache:
            self._notify_interface_cache[cache_key] = NotifySettingInterface(self.ctx)

        instance = self._notify_interface_cache[cache_key]
        self._push_setting_interface(pivot_navi, instance, parent)

    def show_app_notify_setting(
        self,
        app_id: str,
        parent: QWidget,
        target: QWidget,
    ) -> None:
        """Display the application notification settings Flyout."""
        from one_dragon_qt.widgets.app_setting.app_notify_setting_flyout import (
            AppNotifySettingFlyout,
        )

        app_name = self.ctx.notify_config.app_map.get(app_id, app_id)
        AppNotifySettingFlyout.show_flyout(
            ctx=self.ctx,
            app_id=app_id,
            app_name=app_name,
            target=target,
            parent=parent,
        )

    # ───  ──────────────────────────────────────

    def _discover_providers(self) -> None:
        """Scan *_app_setting.py in factory_manager.plugin_infos and register."""
        fm = self.ctx.factory_manager
        seen_app_ids: set[str] = set()

        base_dirs: dict[PluginSource, Path] = {}
        for plugin_dir, source in fm.plugin_dirs:
            base_dirs[source] = plugin_dir

        for info in fm.plugin_infos:
            if info.plugin_dir is None or not info.plugin_dir.is_dir():
                continue
            base_dir = base_dirs.get(info.source)
            if base_dir is None:
                continue

            for setting_file in info.plugin_dir.iterdir():
                if (
                    not setting_file.is_file()
                    or setting_file.suffix != '.py'
                    or not setting_file.stem.endswith(self._setting_module_suffix)
                ):
                    continue
                self._try_register_provider(setting_file, info.source, base_dir, seen_app_ids)

        log.info(*log_pt('Found %(p0)s app settings providers', len(self._app_setting_map)))

    def _try_register_provider(
        self,
        setting_file: Path,
        source: PluginSource,
        base_dir: Path,
        seen_app_ids: set[str],
    ) -> None:
        """Attempt to load and register a single provider file."""
        try:
            provider = self._load_provider(setting_file, source, base_dir)
        except Exception:
            log.warning(*log_pt('Load app settings file failed: %(p0)s', setting_file), exc_info=True)
            return
        if provider is None:
            return
        if provider.app_id in seen_app_ids:
            log.warning(*log_pt("Duplicate app setting app_id '%(p0)s', skip: %(p1)s", provider.app_id, setting_file))
            return

        seen_app_ids.add(provider.app_id)
        if provider.setting_type == SettingType.INTERFACE:
            self._app_setting_map[provider.app_id] = self._make_interface_handler(provider.get_setting_cls)
        elif provider.setting_type == SettingType.FLYOUT:
            self._app_setting_map[provider.app_id] = self._make_flyout_handler(provider.get_setting_cls)

    @staticmethod
    def _load_provider(
        setting_file: Path, source: PluginSource, base_dir: Path,
    ) -> AppSettingProvider | None:
        """Dynamically import the setting file and find the single AppSettingProvider subclass."""
        result = resolve_module_name(setting_file, source, base_dir)
        if result is None:
            log.warning(*log_pt('Cannot parse module path: %(p0)s', setting_file))
            return None

        module_name, module_root = result
        if source == PluginSource.THIRD_PARTY:
            ensure_sys_path(base_dir)

        module = import_module_from_file(setting_file, module_name, module_root)

        found: list[type[AppSettingProvider]] = []
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, AppSettingProvider)
                and attr is not AppSettingProvider
                and getattr(attr, "__module__", None) == module_name
            ):
                found.append(attr)

        if len(found) == 0:
            return None
        if len(found) > 1:
            names = [cls.__name__ for cls in found]
            log.warning(*log_pt('Found multiple AppSettingProvider in module %(p0)s: %(p1)s, using first only', module_name, names))
        return found[0]()

    # ─── UI  ──────────────────────────────────────────

    def _make_interface_handler(self, get_cls: Callable[[], type]) -> Callable[..., None]:
        """Create a setting callback for INTERFACE mode (push into secondary interface)."""

        def handler(parent: QWidget, group_id: str, target: QWidget) -> None:
            self._push_interface(get_cls(), parent, group_id)

        return handler

    def _make_flyout_handler(self, get_cls: Callable[[], type]) -> Callable[..., None]:
        """Create a setting callback for FLYOUT mode (display as popup)."""

        def handler(parent: QWidget, group_id: str, target: QWidget) -> None:
            self._show_flyout(get_cls(), parent, group_id, target)

        return handler

    def _push_interface(
        self,
        interface_cls: type,
        parent: QWidget,
        group_id: str,
    ) -> None:
        """Push into the secondary setting interface within the parent PivotNavigatorInterface."""
        pivot_navi = self._find_pivot_navigator(parent)
        if pivot_navi is None:
            return

        cache_key = (id(pivot_navi), interface_cls)
        if cache_key not in self._interface_cache:
            self._interface_cache[cache_key] = interface_cls(self.ctx)

        instance = self._interface_cache[cache_key]
        if isinstance(instance, GroupIdMixin):
            instance.group_id = group_id
        for iface in getattr(instance, 'sub_interfaces', []):
            if isinstance(iface, GroupIdMixin):
                iface.group_id = group_id
        self._push_setting_interface(pivot_navi, instance, parent)

    def _push_setting_interface(
        self,
        pivot_navi: PivotNavigatorInterface,
        instance: BaseInterface,
        parent: QWidget,
    ) -> None:
        wrapper = self._find_page_stack_wrapper(parent)
        pivot_navi.push_setting_interface(instance.nav_text, instance, target_wrapper=wrapper)
        self._sync_back_navigation(parent)

    @staticmethod
    def _find_page_stack_wrapper(widget: QWidget) -> PageStackWrapper | None:
        from one_dragon_qt.widgets.page_stack_wrapper import PageStackWrapper

        current: QWidget | None = widget
        while current is not None:
            if isinstance(current, PageStackWrapper):
                return current
            current = current.parent()
        return None

    @staticmethod
    def _sync_back_navigation(widget: QWidget) -> None:
        from one_dragon_qt.windows.main_app_window_base import MainAppWindowBase

        window = widget.window()
        if isinstance(window, MainAppWindowBase):
            window.sync_back_navigation_state()

    def _show_flyout(
        self,
        flyout_cls: Any,
        parent: QWidget,
        group_id: str,
        target: QWidget,
    ) -> None:
        """Display a Flyout-style settings popup (instantiates a new instance each time)."""
        flyout_cls.show_flyout(ctx=self.ctx, group_id=group_id, target=target, parent=parent)

    @staticmethod
    def _find_pivot_navigator(widget: QWidget) -> PivotNavigatorInterface | None:
        """Traverse up the parent chain to find the nearest PivotNavigatorInterface."""
        from one_dragon_qt.widgets.pivot_navi_interface import PivotNavigatorInterface

        current = widget
        while current is not None:
            if isinstance(current, PivotNavigatorInterface):
                return current
            current = current.parent()
        return None
