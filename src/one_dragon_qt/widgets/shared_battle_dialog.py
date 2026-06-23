import glob
import os
import requests
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QVBoxLayout,
    QHBoxLayout,
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QSpacerItem,
    QSizePolicy,
    QTableWidgetItem,
)
from dataclasses import dataclass
from qfluentwidgets import FluentIcon, SimpleCardWidget, PushButton, ToolButton, LineEdit, Dialog, TableWidget
from qframelesswindow import FramelessDialog

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.services.styles_manager import OdQtStyleSheet
from one_dragon.i18n import Lng

BASE_URL = "http://116.205.232.21"
COLUMN_HEADERS = ["配置名称", "上传者", "上传时间"]
CONFIG_FOLDER = "config/auto_battle"


@dataclass
class BattleInfo:
    id: int
    battle_name: str
    battle_url: str
    creation_name: str
    creation_date: str


class SharedConfigDialog(FramelessDialog):
    def __init__(self, parent=None):
        """
        TODO 改造成资源下载
        @param parent:
        """
        FramelessDialog.__init__(self, parent)
        self.setWindowTitle(gt(Lng.UI_K_B902B1BF85))
        self.resize(800, 600)

        self.init_ui()
        QTimer.singleShot(0, self.load_data_from_api)  # See code.
        self.load_local_configs()  # See code.

    def init_ui(self):
        self.widget = SimpleCardWidget()
        layout = QVBoxLayout(self.widget)

        self.setLayout(layout)

        # See code.
        search_layout = QHBoxLayout()
        self.search_bar = LineEdit()
        self.search_bar.setPlaceholderText(gt(Lng.UI_K_65F471319A))
        self.search_bar.textChanged.connect(self.filter_table)
        search_layout.addWidget(QLabel(f"{gt(Lng.UI_K_E5F71FC31E)}: "))
        search_layout.addWidget(self.search_bar)
        search_layout.addItem(
            QSpacerItem(40, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        )
        layout.addLayout(search_layout)

        # See code.
        self.online_table_widget = TableWidget(self)
        self.online_table_widget.setColumnCount(3)
        self.online_table_widget.setHorizontalHeaderLabels(COLUMN_HEADERS)
        self.online_table_widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.online_table_widget.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        # See code.
        layout.addWidget(QLabel(gt(Lng.UI_K_127A84E4D1)))
        layout.addWidget(self.online_table_widget)

        # See code.
        self.local_table_widget = TableWidget(self)
        self.local_table_widget.setColumnCount(2)
        self.local_table_widget.setHorizontalHeaderLabels([gt(Lng.UI_CONFIGURATION_NAME), gt(Lng.UI_K_2B6BC0F293)])
        self.local_table_widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.local_table_widget.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.local_table_widget.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Fixed
        )

        # See code.
        self.local_table_widget.setColumnWidth(1, 80)

        # See code.
        layout.addWidget(QLabel(gt(Lng.UI_K_A9F5CDD203)))
        layout.addWidget(self.local_table_widget)

        # See code.
        button_layout = QHBoxLayout()
        self.download_button = PushButton(text=gt(Lng.UI_K_F26EF91424))
        self.download_button.clicked.connect(self.on_download_clicked)
        self.cancel_button = PushButton(text=gt(Lng.UI_CANCEL))
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.download_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)

        OdQtStyleSheet.SHARED_BATTLE_DIALOG.apply(self)

    def find_project_root(self, start_path, marker="src"):
        current_path = os.path.abspath(start_path)
        while True:
            if os.path.exists(os.path.join(current_path, marker)):
                return current_path
            if current_path == os.path.dirname(current_path):
                raise FileNotFoundError(f"无法找到包含 {marker} 的项目根目录")
            current_path = os.path.dirname(current_path)

    def save_downloaded_file(self, file_name, data, base_folder):
        save_path = os.path.join(base_folder, CONFIG_FOLDER)
        os.makedirs(save_path, exist_ok=True)
        file_path = os.path.join(save_path, file_name)

        if os.path.exists(file_path):
            w = Dialog(
                title=gt(Lng.UI_K_DE88D67AFA),
                content=f"{file_name} {gt(Lng.UI_K_8A946DE047)}",
                parent=self,
            )
            if w.exec():
                with open(file_path, "wb") as f:
                    f.write(data)
                return file_path
            else:
                return None
        else:
            with open(file_path, "wb") as f:
                f.write(data)
            return file_path

    def load_data_from_api(self):
        try:
            response = requests.post(f"{BASE_URL}/getBattleInfo")
            response.raise_for_status()
            json_data = response.json()

            if not json_data.get("data"):
                self.show_error(gt(Lng.UI_K_1050991FEF), gt(Lng.UI_K_C031965E90))
                return

            data = [
                BattleInfo(
                    battle_name=item["battle_name"],
                    creation_name=item["creation_name"],
                    creation_date=item["creation_date"],
                    battle_url=item["battle_url"],
                    id=item["id"],
                )
                for item in json_data["data"]
            ]

            self.populate_online_table(data)
        except requests.RequestException as e:
            self.show_error(gt(Lng.UI_K_FBECD9E3D4), f"{gt(Lng.UI_K_5BFFF9A428)}: {str(e)}")
        except Exception as e:
            self.show_error(gt(Lng.UI_K_974E748456), f"{gt(Lng.UI_K_CD9664D732)}: {str(e)}")

    def populate_online_table(self, data: list[BattleInfo]):
        self.online_table_widget.setRowCount(0)  # See code.

        for item in data:
            row_position = self.online_table_widget.rowCount()
            self.online_table_widget.insertRow(row_position)

            # QTableWidgetItem， ID
            widget = QTableWidgetItem(item.battle_name)
            widget.setData(Qt.ItemDataRole.UserRole, item.id)

            # See code.
            self.online_table_widget.setItem(row_position, 0, widget)
            self.online_table_widget.setItem(
                row_position, 1, QTableWidgetItem(item.creation_name)
            )
            self.online_table_widget.setItem(
                row_position, 2, QTableWidgetItem(item.creation_date)
            )

    def on_download_clicked(self):
        indexes = self.online_table_widget.selectedIndexes()
        if not indexes:
            w = Dialog(title=gt(Lng.UI_NOT_SELECTED), content=gt(Lng.UI_PLEASE_SELECT_A_CONFIGURATION_TO_DOWNLOAD), parent=self)
            w.cancelButton.hide()
            w.buttonLayout.insertStretch(1)
            w.exec()
            return

        selected_row = indexes[0].row()
        battle_id = self.online_table_widget.item(selected_row, 0).data(
            Qt.ItemDataRole.UserRole
        )
        battle_name = self.online_table_widget.item(selected_row, 0).text()

        if battle_id is None:
            self.show_error(gt(Lng.UI_ERROR), gt(Lng.UI_DOWNLOAD_LINK_CANNOT_BE_CONSTRUCTED_BATTLE_ID_IS))
            return

        battle_url = f"{BASE_URL}/downloadBattleInfo/{battle_id}"

        try:
            response = requests.get(battle_url, stream=True)
            response.raise_for_status()

            project_root = self.find_project_root(__file__)
            file_path = self.save_downloaded_file(
                f"{battle_name}.yml", response.content, project_root
            )

            if file_path:
                w = Dialog(
                    title=gt(Lng.OP_SUCCESS), content=f"{gt(Lng.UI_FILE_HAS_BEEN_DOWNLOADED_AND_SAVED_TO)} {file_path}", parent=self
                )
                w.cancelButton.hide()
                w.buttonLayout.insertStretch(1)
                w.exec()
                self.load_local_configs()
        except requests.RequestException as e:
            self.show_error(gt(Lng.UI_DOWNLOAD_FAILED), f"{gt(Lng.UI_ERROR_OCCURRED_DURING_DOWNLOAD)}: {str(e)}")

    def load_local_configs(self):
        project_root = self.find_project_root(__file__)
        config_path = os.path.join(project_root, CONFIG_FOLDER)
        os.makedirs(config_path, exist_ok=True)

        local_files = glob.glob(os.path.join(config_path, "*.yml"))
        self.local_table_widget.setRowCount(0)  # See code.

        for file_path in local_files:
            file_name = os.path.basename(file_path)
            is_sample = file_name.endswith(".sample.yml")

            if not is_sample:
                row_position = self.local_table_widget.rowCount()
                self.local_table_widget.insertRow(row_position)

                # See code.
                self.local_table_widget.setItem(
                    row_position, 0, QTableWidgetItem(file_name)
                )

                # See code.
                delete_button = ToolButton(FluentIcon.DELETE)
                delete_button.setFixedSize(60, 30)
                delete_button.clicked.connect(
                    lambda checked, path=file_path: self.delete_local_config(path)
                )

                # See code.
                self.local_table_widget.setCellWidget(row_position, 1, delete_button)

    def delete_local_config(self, file_path):
        if os.path.exists(file_path):
            os.remove(file_path)
            self.load_local_configs()  # See code.
            self.show_error(gt(Lng.OP_SUCCESS), gt(Lng.UI_K_4A46129391))
        else:
            self.show_error(gt(Lng.UI_ERROR), gt(Lng.UI_K_D9523E347C))

    def filter_table(self, text: str):
        for i in range(self.online_table_widget.rowCount()):
            item = self.online_table_widget.item(i, 0)
            if item and text.lower() in item.text().lower():
                self.online_table_widget.showRow(i)
            else:
                self.online_table_widget.hideRow(i)

    def show_error(self, title: str, content: str):
        w = Dialog(title=title, content=content, parent=self)
        w.cancelButton.hide()
        w.buttonLayout.insertStretch(1)
        w.exec()
