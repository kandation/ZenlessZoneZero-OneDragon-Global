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
        Copy the given text to the clipboard, then paste from the clipboard.

        :param text: Text to copy to clipboard
        :return: None
        """
        PcClipboard.copy_string(text)
        PcClipboard.paste_text()
        PcClipboard.empty_clipboard()

    @staticmethod
    def empty_clipboard() -> None:
        """
        Clear the clipboard content.

        :return: None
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
        Copy the given text to the clipboard.

        :param text: Text to copy to clipboard
        :return: None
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
        Paste text from the clipboard, simulating pressing Ctrl+V.

        :return: Text from clipboard, or empty string on failure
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
