import json
import os
from typing import Optional

from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log


class JsonOperator:

    def __init__(self, file_path: Optional[str] = None):
        """
        Operator for yml file
        :param file_path: Path to the yml file. If not provided, it is considered a mock for testing.
        """

        self.file_path: str = file_path
        """yml文件的路径"""

        self.data: dict = {}
        """存放数据的地方"""

        self.__read_from_file()

    def __read_from_file(self) -> None:
        """
        yml
        :return:
        """
        if self.file_path is None:
            return
        if not os.path.exists(self.file_path):
            return

        try:
            with open(self.file_path, 'r', encoding='utf-8') as file:
                self.data = json.load(file)
        except Exception:
            log.error(*log_pt('File read failed, using default %(p0)s', self.file_path), exc_info=True)
            return

        if self.data is None:
            self.data = {}

    def save(self):
        if self.file_path is None:
            return

        with open(self.file_path, 'w', encoding='utf-8') as file:
            json.dump(self.data, file, indent=2, ensure_ascii=False)

    def save_diy(self, text: str):
        """
        :param text: 
        :return:
        """
        if self.file_path is None:
            return

        with open(self.file_path, "w", encoding="utf-8") as file:
            file.write(text)

    def get(self, prop: str, value=None):
        return self.data.get(prop, value)

    def update(self, key: str, value, save: bool = True):
        if self.data is None:
            self.data = {}
        self.data[key] = value
        if save:
            self.save()

    def delete(self):
        """
        Delete the configuration file
        :return:
        """
        if os.path.exists(self.file_path):
            os.remove(self.file_path)
