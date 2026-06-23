import time

import pywintypes
import win32clipboard
import win32con
from pynput.keyboard import Controller, Key

from one_dragon.utils.log_utils import log, mask_text


class PcClipboard:

    @staticmethod
    def copy_and_paste(text: str) -> None:
        """
        将给定的文本复制到剪贴板，然后再从剪贴板粘贴出来。

        :param text: 要复制到剪贴板的文本
        :return: 无
        """
        PcClipboard.copy_string(text)
        PcClipboard.paste_text()
        PcClipboard.empty_clipboard()

    @staticmethod
    def empty_clipboard() -> None:
        """
        清空剪贴板的内容。

        :return: 无
        """
        try:
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass

    @staticmethod
    def copy_string(text: str) -> None:
        """
        将给定的文本复制到剪贴板。

        :param text: 要复制到剪贴板的文本
        :return: 无
        """
        try:
            # （10%）
            log.info(*log_pt('Copy text to clipboard: %(p0)s', mask_text(text)))
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text, win32con.CF_UNICODETEXT)
            log.info(*log_nt('Copy text to clipboard succeeded'))
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass

    @staticmethod
    def paste_text() -> str:
        """
        从剪贴板粘贴文本，并模拟按下 Ctrl+V 组合键。

        :return: 从剪贴板获取的文本，如果获取失败则返回空字符串
        """
        keyboard = Controller()

        try:
            log.info(*log_nt('Paste text, find clipboard'))
            win32clipboard.OpenClipboard()
            data = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
            log.info(*log_pt('Paste text, obtained: %(p0)s', mask_text(data)))
        except pywintypes.error:
            data = ''
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass

        # pynput
        log.info(*log_nt('Paste text, press Ctrl+V'))
        log.debug(*log_nt('Paste text, press Ctrl'))
        with keyboard.pressed(Key.ctrl):
            time.sleep(0.2)
            log.debug(*log_nt('Paste text, press V'))
            keyboard.press('v')
            time.sleep(0.2)
            log.debug(*log_nt('Paste text, release V'))
            keyboard.release('v')

        return data
