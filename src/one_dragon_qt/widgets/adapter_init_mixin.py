from typing import Any

from PySide6.QtCore import QTimer

from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter


class AdapterInitMixin:
    """Provides unified initialization logic for widgets that depend on ``YamlConfigAdapter``."""

    adapter: YamlConfigAdapter | None
    _adapter_load_generation: int

    def __init__(self, *args, **kwargs) -> None:
        # Qt  C++ ， super().__init__，
        # "object.__init__() takes exactly one argument" 。
        # *args/**kwargs ，。
        self.adapter = None
        self._adapter_load_generation = 0

    def init_with_adapter(self, adapter: YamlConfigAdapter | None) -> None:
        """Bind the adapter and asynchronously sync initial values."""
        self.adapter = adapter
        self._adapter_load_generation += 1
        current_generation = self._adapter_load_generation

        if adapter is None:
            self._schedule_value_apply(self.default_adapter_value(), current_generation)
            return

        def load_value():
            try:
                value = self._get_adapter_value(adapter)
                self._schedule_value_apply(value, current_generation)
            except Exception:
                log.error(*log_nt('Load config item failed'), exc_info=True)

        QTimer.singleShot(0, load_value)

    def default_adapter_value(self) -> Any:
        """Default value used when there is no adapter."""
        return None

    def _get_adapter_value(self, adapter: YamlConfigAdapter) -> Any:
        return adapter.get_value()

    def _apply_adapter_value(self, value: Any) -> None:
        self._set_value_from_adapter(value)
        self._on_adapter_value_applied(value)

    def _set_value_from_adapter(self, value: Any) -> None:
        set_value = getattr(self, "setValue", None)
        if callable(set_value):
            set_value(value, emit_signal=False)
            return

        set_value = getattr(self, "set_value", None)
        if callable(set_value):
            set_value(value, emit_signal=False)
            return

        raise NotImplementedError(
            "使用 AdapterInitMixin 的类必须实现 setValue 或 set_value 方法，或重写 _set_value_from_adapter 方法。"
        )

    def _on_adapter_value_applied(self, value: Any) -> None:
        """Called after the value is applied, can be used to execute additional logic."""
        pass

    def _schedule_value_apply(self, value: Any, generation: int) -> None:
        def apply_value():
            if generation != self._adapter_load_generation:
                return
            self._apply_adapter_value(value)

        QTimer.singleShot(0, apply_value)
