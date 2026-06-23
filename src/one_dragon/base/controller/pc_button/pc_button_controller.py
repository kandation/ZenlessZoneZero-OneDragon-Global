import contextlib
import time


class PcButtonController:

    def __init__(self) -> None:
        self.key_press_time: float = 0.02
        self.combo_press_time: float = 0.5

    def tap(self, key: str) -> None:
        """
        Press key
        """
        pass

    def tap_combo(self, keys: list[str]) -> None:
        """
        Press combo keys in sequence: first press modifier key and wait for wheel, then press action key, finally release all.

        Example ['xbox_lb', 'xbox_a']:
        1) Hold LB (don't release) → wait for combo_press_time (wheel appears)
        2) Hold A (don't release) → wait for key_press_time
        3) Release one by one
        """
        if not keys:
            return
        pressed: list[str] = []
        try:
            for i, key in enumerate(keys):
                if key is not None:
                    self.press(key, press_time=None)  # See code.
                    pressed.append(key)
                    if i < len(keys) - 1:
                        time.sleep(self.combo_press_time)
            time.sleep(self.key_press_time)
        finally:
            for key in reversed(pressed):
                with contextlib.suppress(Exception):
                    self.release(key)

    def press(self, key: str, press_time: float | None = None) -> None:
        """
        :param key: Key
        :param press_time: Duration to hold the key. If not provided, means don't release
        :return:
        """
        pass

    def reset(self) -> None:
        """
        Reset state
        """
        pass

    def release(self, key: str) -> None:
        """
        Release key
        """
        pass

    def set_key_press_time(self, key_press_time: float) -> None:
        self.key_press_time = key_press_time
