"""
Base class for virtual gamepad controllers — shared logic for Xbox / DS4.

Subclasses only need to provide a ``pad`` instance and call ``_register_*`` methods to register buttons;
the base class automatically builds the string dispatch for ``tap / press / release``.
"""

import time
from collections.abc import Callable

from one_dragon.base.controller.pc_button.pc_button_controller import PcButtonController


class VirtualGamepadController(PcButtonController):
    """
    Data-driven virtual gamepad controller.

    Internally maintains ``_key_bindings: dict[str, tuple[activate, deactivate]]``,
    where ``activate()`` sets the gamepad state to "pressed" and ``deactivate()`` resets it.
    ``pad.update()`` is called uniformly by the base class.
    """

    def __init__(self) -> None:
        PcButtonController.__init__(self)
        self.pad = None
        self._key_bindings: dict[str, tuple[Callable[[], None], Callable[[], None]]] = {}

    def _register_button(self, key: str, btn_const: int) -> None:
        """Register a regular button (press_button / release_button)."""
        self._key_bindings[key] = (
            lambda b=btn_const: self.pad.press_button(b),
            lambda b=btn_const: self.pad.release_button(b),
        )

    def _register_trigger(self, key: str, *, left: bool) -> None:
        """Register a trigger (left_trigger / right_trigger)."""
        trigger = 'left_trigger' if left else 'right_trigger'
        self._key_bindings[key] = (
            lambda t=trigger: getattr(self.pad, t)(value=255),
            lambda t=trigger: getattr(self.pad, t)(value=0),
        )

    def _register_stick(
        self, key: str, *, stick: str, x: float, y: float
    ) -> None:
        """
        Register a stick direction.

        Args:
            key: Button identifier
            stick: ``'left'`` or ``'right'``
            x: Deflection x
            y: Deflection y
        """
        fn_name = f'{stick}_joystick_float'
        self._key_bindings[key] = (
            lambda f=fn_name, _x=x, _y=y: getattr(self.pad, f)(_x, _y),
            lambda f=fn_name: getattr(self.pad, f)(0, 0),
        )

    def _do_action(
        self,
        activate: Callable[[], None],
        deactivate: Callable[[], None],
        *,
        press: bool,
        press_time: float | None,
    ) -> None:
        """Execute a button action, uniformly handling press duration and release logic."""
        activate()
        self.pad.update()

        if press:
            if press_time is None:  # See code.
                return
        else:
            if press_time is None:
                press_time = self.key_press_time

        time.sleep(max(self.key_press_time, press_time))
        deactivate()
        self.pad.update()

    def tap(self, key: str) -> None:
        if key is None:
            return
        activate, deactivate = self._key_bindings[key]
        self._do_action(activate, deactivate, press=False, press_time=None)

    def press(self, key: str, press_time: float | None = None) -> None:
        if key is None:
            return
        activate, deactivate = self._key_bindings[key]
        self._do_action(activate, deactivate, press=True, press_time=press_time)

    def release(self, key: str) -> None:
        if key is None:
            return
        _, deactivate = self._key_bindings[key]
        deactivate()
        self.pad.update()

    def reset(self) -> None:
        self.pad.reset()
        self.pad.update()
