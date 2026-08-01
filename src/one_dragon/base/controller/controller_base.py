import time

from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point


class ScreenshotWithTime:

    def __init__(self, screenshot: MatLike, create_time: float):
        self.image: MatLike = screenshot
        self.create_time: float = create_time


class ControllerBase:

    def __init__(self,
                 screenshot_alive_seconds: float = 5,
                 max_screenshot_cnt: int = 0):
        """
        Definition of the base controller
        """
        self.screenshot_history: list[ScreenshotWithTime] = []
        self.screenshot_alive_seconds: float = screenshot_alive_seconds  # See code.
        self.max_screenshot_cnt: int = max_screenshot_cnt  # See code.

    def init_before_context_run(self) -> bool:
        """
        Initialization before run
        :return:
        """
        return False

    def cleanup_after_app_shutdown(self) -> None:
        """
        Clean up resources
        """
        pass

    @property
    def is_game_window_ready(self) -> bool:
        """
        Whether the game window is ready
        :return:
        """
        return False

    def click(self, pos: Point = None, press_time: float = 0, pc_alt: bool = False, gamepad_key: str | None = None) -> bool:
        """
        Click position
        :param pos: Click position (x,y) coordinates in the game window under default resolution
        :param press_time: If greater than 0, long press for several seconds
        :param pc_alt: Only useful on PC, use ALT key to click (foreground mode only)
        :param gamepad_key: In background mode, the action name to replace click with gamepad button
        :return: Return False if not in window area, no click
        """
        pass

    def screenshot(self, independent: bool = False) -> tuple[float, MatLike | None]:
        """
        Take a screenshot and store it in memory
        """
        self.before_screenshot()
        screenshot_time = time.time()
        screen = self.get_screenshot(independent)
        if screen is None:
            return screenshot_time, None
        fix_screen = self.fill_uid_black(screen)

        if self.max_screenshot_cnt > 0:
            self.screenshot_history.append(ScreenshotWithTime(fix_screen, screenshot_time))
            while len(self.screenshot_history) > self.max_screenshot_cnt:
                self.screenshot_history.pop(0)

            while (len(self.screenshot_history) > 0
                and screenshot_time - self.screenshot_history[0].create_time > self.screenshot_alive_seconds):
                self.screenshot_history.pop(0)

        return screenshot_time, fix_screen

    def before_screenshot(self) -> None:
        """
        Operations before taking screenshot, implemented by subclasses
        """
        pass

    def get_screenshot(self, independent: bool = False) -> MatLike:
        """
        Screenshot. If the resolution differs from default, scale it.
        Implemented by subclasses to perform the actual screenshot.
        :return: Screenshot scaled to default resolution
        """
        pass

    def fill_uid_black(self, screen: MatLike) -> MatLike:
        """
        UID
        """
        return screen

    def scroll(self, down: int, pos: Point | None = None):
        """
        :param down: 
        :param pos:  
        :return:
        """
        pass

    def drag_to(self, end: Point, start: Point | None = None, duration: float = 0.5):
        """
        :param end: 
        :param start: 
        :param duration: 
        :return:
        """
        pass

    def close_game(self):
        """
        Close the game
        :return:
        """
        pass

    def input_str(self, to_input: str, interval: float = 0.1):
        """
        :param to_input: 
        :param interval:  
        :return:
        """
        pass

    def delete_all_input(self):
        """
        Delete all input text
        :return:
        """
        pass
