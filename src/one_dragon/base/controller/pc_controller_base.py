import contextlib
import ctypes
import time
from functools import lru_cache

import pyautogui
import win32api
import win32con
import win32gui
from cv2.typing import MatLike
from pynput import keyboard

from one_dragon.base.controller.controller_base import ControllerBase
from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.controller.pc_button.ds4_button_controller import (
    Ds4ButtonController,
)
from one_dragon.base.controller.pc_button.keyboard_mouse_controller import (
    KeyboardMouseController,
)
from one_dragon.base.controller.pc_button.pc_button_controller import PcButtonController
from one_dragon.base.controller.pc_button.xbox_button_controller import (
    XboxButtonController,
)
from one_dragon.base.controller.pc_game_window import PcGameWindow
from one_dragon.base.controller.pc_screenshot.pc_screenshot_controller import (
    PcScreenshotController,
)
from one_dragon.base.geometry.point import Point
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log


class PcControllerBase(ControllerBase):

    MOUSEEVENTF_MOVE = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004

    def __init__(self,
                 screenshot_method: str,
                 standard_width: int = 1920,
                 standard_height: int = 1080):
        ControllerBase.__init__(self)
        self.standard_width: int = standard_width
        self.standard_height: int = standard_height
        self.game_win: PcGameWindow = PcGameWindow(standard_width, standard_height)

        self.keyboard_controller: KeyboardMouseController = KeyboardMouseController()
        self.xbox_controller: XboxButtonController | None = None
        self.ds4_controller: Ds4ButtonController | None = None

        self.btn_controller: PcButtonController = self.keyboard_controller
        self.screenshot_controller: PcScreenshotController = PcScreenshotController(self.game_win, standard_width, standard_height)
        self.screenshot_method: str = screenshot_method
        self.background_mode: bool = False
        self.mouse_flash_duration: float = 0.05  # See code.
        self.gamepad_action_keys: dict[str, list[str]] = {}
        self._game_input_mode: str = 'keyboard_mouse'  # See code.

    def init_game_win(self) -> bool:
        """
        Initialize game window related content.
        Returns:
            Whether initialization was successful
        """
        self.game_win.init_win()
        if self.is_game_window_ready:
            self.screenshot_controller.init_screenshot(self.screenshot_method)
            return True
        else:
            return False

    def init_before_context_run(self) -> bool:
        pyautogui.PAUSE = 0.001  # pyautogui, ,
        pyautogui.FAILSAFE = False  # Fail-Safe,
        self.init_game_win()
        if not self.background_mode:
            self.game_win.active()
        return True

    def cleanup_after_app_shutdown(self) -> None:
        """
        Clean up resources
        """
        self.btn_controller.reset()
        self.screenshot_controller.cleanup()

    def active_window(self) -> None:
        """
        Bring window to foreground
        """
        self.game_win.init_win()
        if not self.background_mode:
            self.game_win.active()

    def set_window_title(self, new_title: str) -> None:
        """
        Set the window title.

        Args:
            new_title: New window title
        """
        self.game_win.update_win_title(new_title)

    def enable_xbox(self):
        if pc_button_utils.is_vgamepad_installed():
            if self.xbox_controller is None:
                self.xbox_controller = XboxButtonController()
            self.btn_controller = self.xbox_controller
            self.btn_controller.reset()

    def enable_ds4(self):
        if pc_button_utils.is_vgamepad_installed():
            if self.ds4_controller is None:
                self.ds4_controller = Ds4ButtonController()
            self.btn_controller = self.ds4_controller
            self.btn_controller.reset()

    def enable_keyboard(self):
        self.btn_controller = self.keyboard_controller

    def btn_tap(self, key: str) -> None:
        """Key tap. In background mode, send WM_ACTIVATE first, then ensure gamepad input mode."""
        if self.background_mode:
            self._send_activate()
            self._ensure_gamepad_mode()
        self.btn_controller.tap(key)

    def btn_press(self, key: str, press_time: float | None = None) -> None:
        """Press and hold a key. In background mode, send WM_ACTIVATE first, then ensure gamepad input mode."""
        if self.background_mode:
            self._send_activate()
            self._ensure_gamepad_mode()
        self.btn_controller.press(key, press_time)

    def btn_release(self, key: str) -> None:
        """Release a key."""
        self.btn_controller.release(key)

    @property
    def is_game_window_ready(self) -> bool:
        """Whether the game window is ready."""
        return self.game_win.is_win_valid

    def close_game(self) -> None:
        win = self.game_win.get_win()
        if win is None:
            return
        try:
            win.close()
            log.info(*log_nt('Close game succeeded'))
        except Exception:
            log.error(*log_nt('Close game failed'), exc_info=True)

    def get_screenshot(self, independent: bool = False) -> MatLike | None:
        if self.is_game_window_ready:
            # See code.
            if not independent and self.screenshot_controller.active_strategy_name is None:
                self.screenshot_controller.init_screenshot(self.screenshot_method)
            return self.screenshot_controller.get_screenshot(independent)
        else:
            raise RuntimeError('游戏窗口未就绪')

    def enable_foreground_mode(self) -> None:
        """
        ():
        -  → pyautogui
        -  →  (pynput)
        """
        self.background_mode = False
        self._game_input_mode = 'keyboard_mouse'
        self.enable_keyboard()
        log.info(*log_nt('Enabled foreground mode: pyautogui click + keyboard'))

    def enable_background_mode(self, gamepad_type: str = 'xbox') -> None:
        """
        Enable background mode:
        - Mouse click → PostMessage (WM_ACTIVATE + PostMessage)
        - Key operations → virtual gamepad (vgamepad)
        - gamepad_key scenario → gamepad button replacement
        Requires prior installation of ViGEmBus driver and vgamepad package.

        Args:
            gamepad_type: 'xbox' or 'ds4'
        """
        if not pc_button_utils.is_vgamepad_installed():
            log.error(*log_nt('Failed to enable background mode: vgamepad/ViGEmBus not detected'))
            self.background_mode = False
            self._game_input_mode = 'keyboard_mouse'
            self.enable_keyboard()
            return

        self.background_mode = True
        if gamepad_type == 'ds4':
            self.enable_ds4()
            log.info(*log_nt('Enabled background mode: PostMessage click + DS4 controller'))
        else:
            self.enable_xbox()
            log.info(*log_nt('Enabled background mode: PostMessage click + Xbox controller'))

    def _ensure_mouse_mode(self) -> bool:
        """
        Ensure the game is in keyboard-mouse input mode.

        The game uses Raw Input to detect device type, and only handles mouse input when the window is in the foreground.
        Therefore, it is necessary to briefly bring the game window to the foreground, send a mouse move, and then bring it back.
        """
        if self._game_input_mode == 'keyboard_mouse':
            return True

        hwnd = self.game_win.get_hwnd()
        if hwnd is None:
            return False

        user32 = ctypes.windll.user32
        prev_hwnd = win32gui.GetForegroundWindow()

        if not self.game_win.active():
            return False
        time.sleep(self.mouse_flash_duration)

        # mouse_event ， Raw Input
        user32.mouse_event(self.MOUSEEVENTF_MOVE, 2, 0, 0, 0)
        time.sleep(self.mouse_flash_duration)

        # See code.
        if prev_hwnd and prev_hwnd != hwnd:
            with contextlib.suppress(Exception):
                win32gui.SetForegroundWindow(prev_hwnd)
        time.sleep(0.1)
        self._game_input_mode = 'keyboard_mouse'

        return True

    def _ensure_gamepad_mode(self) -> None:
        """Ensure the game is in gamepad input mode. If currently in keyboard-mouse mode, send one gamepad key press to let the game switch."""
        if self._game_input_mode == 'gamepad':
            return
        self.btn_controller.tap(self._get_switch_gamepad_key())
        time.sleep(0.1)
        self._game_input_mode = 'gamepad'

    def _get_switch_gamepad_key(self) -> str:
        """Get the key used to switch to gamepad mode (using the right stick push up, which is least likely to cause side effects)."""
        if isinstance(self.btn_controller, Ds4ButtonController):
            return 'ds4_rs_up'
        return 'xbox_rs_up'

    def _send_activate(self) -> bool:
        """
        Send WM_ACTIVATE (WA_ACTIVE) to the game window.

        Makes the game think it is activated, without actually changing the foreground window.
        Must be called before background PostMessage clicks.

        Returns:
            Whether successful
        """
        hwnd = self.game_win.get_hwnd()
        if hwnd is None:
            log.error(*log_nt('Game window not ready, cannot send WM_ACTIVATE'))
            return False
        try:
            win32gui.SendMessage(hwnd, win32con.WM_ACTIVATE, win32con.WA_ACTIVE, 0)
            time.sleep(0.01)
            return True
        except Exception:
            log.error(*log_nt('Failed to send WM_ACTIVATE'), exc_info=True)
            return False

    def _set_cursor_to(self, hwnd: int, cx: int, cy: int) -> None:
        """Move the physical cursor to the screen position corresponding to the window client area coordinates (cx, cy)."""
        screen_x, screen_y = win32gui.ClientToScreen(hwnd, (cx, cy))
        win32api.SetCursorPos((screen_x, screen_y))

    def click(self, pos: Point = None, press_time: float = 0.1, pc_alt: bool = False,
              gamepad_key: str | None = None) -> bool:
        """
        Click at a position.

        Args:
            pos: Position in the game (x,y)
            press_time: If greater than 0, hold for that many seconds
            pc_alt: Only useful on PC, uses ALT key to click
            gamepad_key: In background mode, action name to replace click with gamepad button press

        Returns:
            Does not click if outside window area, returns False
        """
        if self.background_mode:
            if gamepad_key:
                return self._gamepad_click(gamepad_key)
            return self._background_click(pos, press_time)

        return self._foreground_click(pos, press_time, pc_alt)

    def _foreground_click(self, pos: Point | None, press_time: float = 0.1, pc_alt: bool = False) -> bool:
        """
        Foreground click: click via pyautogui, optionally use ALT to release cursor.

        Args:
            pos: Position in game (x,y). None uses current mouse position.
            press_time: Long press if greater than 0.
            pc_alt: Whether to hold ALT before clicking.

        Returns:
            Whether successful.
        """
        click_pos: Point
        if pos is not None:
            click_pos: Point = self.game_win.game2win_pos(pos)
            if click_pos is None:
                log.error(*log_nt('Clicked non-game window area (%(p0)s)', p0=pos))
                return False
        else:
            click_pos = get_current_mouse_pos()

        if pc_alt:
            self.keyboard_controller.keyboard.press(keyboard.Key.alt)
            time.sleep(0.2)
        win_click(click_pos, press_time=press_time)
        if pc_alt:
            self.keyboard_controller.keyboard.release(keyboard.Key.alt)
        return True

    def _gamepad_click(self, gamepad_key: str | None) -> bool:
        """
        Background mode: use gamepad button to replace click.

        Only in background mode and when gamepad_key is not empty.
        gamepad_key is an action name from GamepadActionEnum (e.g. 'compendium'),
        parsed into actual key list via self.gamepad_action_keys (e.g. ['xbox_lb', 'xbox_a']).

        Args:
            gamepad_key: Stored value of GamepadActionEnum (action name), parsed by controller into actual keys.

        Returns:
            True if replaced by gamepad, False otherwise.
        """
        if not self.background_mode or not gamepad_key:
            return False

        raw_keys = self.gamepad_action_keys.get(gamepad_key, [])
        if not raw_keys:
            log.error(*log_pt('Background mode: no controller key mapping found for action %(p0)s', gamepad_key))
            return False

        self._ensure_gamepad_mode()
        self._send_activate()

        try:
            if len(raw_keys) == 1:
                self.btn_controller.tap(raw_keys[0])
            else:
                self.btn_controller.tap_combo(raw_keys)
            return True
        except KeyError:
            log.error(*log_pt('Background mode: action %(p0)s contains unregistered controller key %(p1)s', gamepad_key, raw_keys), exc_info=True)
            return False

    def _background_click(self, pos: Point | None, press_time: float = 0) -> bool:
        """
        Background click: use SetCursorPos to move cursor, then PostMessage WM_LBUTTONDOWN/UP.

        Args:
            pos: Position in game (x,y). None does not move cursor.
            press_time: Long press if greater than 0.

        Returns:
            Whether successful.
        """
        if not self._ensure_mouse_mode():
            log.error(*log_nt('Cannot switch to keyboard-mouse mode, background click failed'))
            return False

        hwnd = self.game_win.get_hwnd()
        if hwnd is None:
            log.error(*log_nt('Game window not ready, cannot click in background'))
            return False

        if pos is not None:
            scaled_pos = self.game_win.get_scaled_game_pos(pos)
            if scaled_pos is None:
                log.error(*log_nt('Clicked non-game window area (%(p0)s)', p0=pos))
                return False
            self._set_cursor_to(hwnd, int(scaled_pos.x), int(scaled_pos.y))
            time.sleep(0.01)

        try:
            win32gui.SendMessage(hwnd, win32con.WM_ACTIVATE, win32con.WA_ACTIVE, 0)
            time.sleep(0.01)

            win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, 0)
            if press_time > 0:
                time.sleep(press_time)
            else:
                time.sleep(0.02)

            win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, 0)
            return True
        except Exception:
            log.error(*log_nt('Background click failed'), exc_info=True)
            return False

    def drag_to(self, start: Point, end: Point, duration: float = 0.5) -> None:
        """
        Hold and drag.

        Args:
            end: Destination point for drag.
            start: Starting point for drag.
            duration: Duration of drag.
        """
        if self.background_mode:
            return self._background_drag(start, end, duration)

        return self._foreground_drag(start, end, duration)

    def _foreground_drag(self, start: Point, end: Point, duration: float = 0.5) -> None:
        """
        Foreground drag: hold and drag via pyautogui.

        Args:
            start: Start point (game coordinates).
            end: End point (game coordinates).
            duration: Duration of drag.
        """
        from_pos = self.game_win.game2win_pos(start)
        if from_pos is None:
            log.error(*log_nt('Drag start not in game window (%(p0)s)', p0=start))
            return

        to_pos = self.game_win.game2win_pos(end)
        if to_pos is None:
            log.error(*log_nt('Drag end not in game window (%(p0)s)', p0=end))
            return
        drag_mouse(from_pos, to_pos, duration=duration)

    def _background_drag(self, start: Point, end: Point, duration: float = 0.5) -> None:
        """
        Background drag: use SetCursorPos to move cursor, with PostMessage WM_LBUTTONDOWN/UP.

        Args:
            start: Start point (game coordinates).
            end: End point (game coordinates).
            duration: Duration of drag.

        Returns:
            Whether successful.
        """
        if not self._ensure_mouse_mode():
            log.error(*log_nt('Cannot switch to keyboard-mouse mode, background drag failed'))
            return

        hwnd = self.game_win.get_hwnd()
        if hwnd is None:
            log.error(*log_nt('Game window not ready, cannot drag in background'))
            return

        # See code.
        scaled_start = self.game_win.get_scaled_game_pos(start)
        if scaled_start is None:
            log.error(*log_nt('Drag start not in game window (%(p0)s)', p0=start))
            return
        sx, sy = int(scaled_start.x), int(scaled_start.y)

        # See code.
        scaled_end = self.game_win.get_scaled_game_pos(end)
        if scaled_end is None:
            log.error(*log_nt('Drag end not in game window (%(p0)s)', p0=end))
            return
        ex, ey = int(scaled_end.x), int(scaled_end.y)

        try:
            win32gui.SendMessage(hwnd, win32con.WM_ACTIVATE, win32con.WA_ACTIVE, 0)
            time.sleep(0.01)

            # See code.
            self._set_cursor_to(hwnd, sx, sy)
            time.sleep(0.01)
            win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, 0)
            time.sleep(0.02)

            # See code.
            steps = max(int(duration / 0.02), 5)
            for i in range(1, steps + 1):
                t = i / steps
                cx = int(sx + (ex - sx) * t)
                cy = int(sy + (ey - sy) * t)
                self._set_cursor_to(hwnd, cx, cy)
                time.sleep(duration / steps)

            # See code.
            win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, 0)
        except Exception:
            log.error(*log_nt('Background drag failed'), exc_info=True)

    def scroll(self, down: int, pos: Point = None) -> None:
        """
        Scroll down.

        Args:
            down: Negative for scrolling up.
            pos: Scroll position, coordinates in the game window at default resolution.
        """
        if pos is None:
            pos = get_current_mouse_pos()
        win_pos = self.game_win.game2win_pos(pos)
        if win_pos is None:
            log.error(*log_nt('Scroll position not in game window area (%(p0)s)', p0=pos))
            return
        win_scroll(down, win_pos)

    def input_str(self, to_input: str, interval: float = 0.1) -> None:
        """
        Input text. The input box must be selected beforehand.

        Args:
            to_input: Text to input.
        """
        self.keyboard_controller.keyboard.type(to_input)

    def mouse_move(self, game_pos: Point) -> None:
        """
        Move mouse to specified position
        """
        win_pos = self.game_win.game2win_pos(game_pos)
        if win_pos is not None:
            pyautogui.moveTo(win_pos.x, win_pos.y)
            time.sleep(0.1)  # pyautogui 0.1s, ,

    @property
    def center_point(self) -> Point:
        return Point(self.standard_width // 2, self.standard_height // 2)


def win_click(pos: Point = None, press_time: float = 0.1, primary: bool = True):
    """
    Click the mouse.

    Args:
        pos: Screen coordinates
        press_time: Hold duration
        primary: Whether to click the primary mouse button (usually left)
    """
    btn = pyautogui.PRIMARY if primary else pyautogui.SECONDARY
    if pos is None:
        pos = get_current_mouse_pos()

    pyautogui.moveTo(pos.x, pos.y)
    pyautogui.mouseDown(button=btn)
    time.sleep(max(0.001, press_time))
    pyautogui.mouseUp(button=btn)


def win_scroll(clicks: int, pos: Point = None):
    """
    Scroll down.

    Args:
        clicks: Negative for scroll up
        pos: Scroll position; if omitted, use current mouse position
    """
    if pos is not None:
        pyautogui.moveTo(pos.x, pos.y)
    d = 2000 if get_mouse_sensitivity() <= 10 else 1000
    pyautogui.scroll(-d * clicks, pos.x, pos.y)


@lru_cache
def get_mouse_sensitivity():
    """Get mouse sensitivity."""
    user32 = ctypes.windll.user32
    speed = ctypes.c_int()
    user32.SystemParametersInfoA(0x0070, 0, ctypes.byref(speed), 0)
    return speed.value


def drag_mouse(start: Point, end: Point, duration: float = 0.5):
    """
    Drag the screen by holding the left mouse button.

    Args:
        start: Starting position
        end: Drag target position
        duration: Duration in seconds to drag the mouse to the target position
    """
    pyautogui.moveTo(start.x, start.y)  # See code.
    pyautogui.dragTo(end.x, end.y, duration=duration)


def get_current_mouse_pos() -> Point:
    """Get the current mouse coordinates."""
    pos = pyautogui.position()
    return Point(pos.x, pos.y)
