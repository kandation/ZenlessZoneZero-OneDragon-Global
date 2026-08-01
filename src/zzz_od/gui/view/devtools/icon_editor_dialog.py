from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
                               QTableWidgetItem, QPushButton, QHeaderView, QAbstractItemView, QLabel, QMessageBox)
from qfluentwidgets import FluentIcon, PushButton

from zzz_od.application.world_patrol.world_patrol_area import WorldPatrolLargeMapIcon
from one_dragon.utils.i18_utils import gt


class IconEditorDialog(QDialog):
    """Icon editor dialog"""
    
    icon_selected = Signal(int)  # See code.
    icons_saved = Signal(list)   # See code.
    
    def __init__(self, icon_list: list[WorldPatrolLargeMapIcon], parent=None):
        super().__init__(parent)
        self.original_icon_list = icon_list
        self.current_icon_list = []
        self.selected_row = -1
        
        self.setWindowTitle('图标编辑器')
        self.setModal(False)  # ，
        self.resize(700, 500)

        # See code.
        self.setWindowIcon(FluentIcon.EDIT.icon())
        
        self._init_ui()
        self._load_data()
        
    def _init_ui(self):
        """UI"""
        layout = QVBoxLayout(self)
        
        # See code.
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(['图标名称', '模板ID', 'X坐标', 'Y坐标', '传送X', '传送Y'])
        
        # See code.
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        
        # See code.
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # See code.
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        
        # See code.
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        
        layout.addWidget(self.table)

        # See code.
        self.status_label = QLabel('提示：点击表格行可在主窗口地图上高亮对应图标位置；选中行后可设置传送坐标或删除图标')
        self.status_label.setStyleSheet("color: #666; font-size: 12px; padding: 5px;")
        layout.addWidget(self.status_label)

        # See code.
        button_layout = QHBoxLayout()

        self.set_tp_pos_btn = PushButton('设置传送坐标', self)
        self.set_tp_pos_btn.setIcon(FluentIcon.GLOBE)
        self.set_tp_pos_btn.setToolTip('将主窗口当前计算坐标设置为选中图标的传送坐标')
        self.set_tp_pos_btn.clicked.connect(self._on_set_tp_pos_clicked)
        self.set_tp_pos_btn.setEnabled(False)  # See code.

        self.delete_btn = PushButton('删除图标', self)
        self.delete_btn.setIcon(FluentIcon.DELETE)
        self.delete_btn.setToolTip('删除选中的图标')
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        self.delete_btn.setEnabled(False)  # See code.

        self.save_btn = PushButton('保存', self)
        self.save_btn.setIcon(FluentIcon.SAVE)
        self.save_btn.setToolTip('保存图标名称修改')
        self.save_btn.clicked.connect(self._on_save_clicked)

        self.cancel_btn = PushButton('取消', self)
        self.cancel_btn.setIcon(FluentIcon.CANCEL)
        self.cancel_btn.setToolTip('取消修改并关闭')
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)

        button_layout.addWidget(self.set_tp_pos_btn)
        button_layout.addWidget(self.delete_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
    def _load_data(self):
        """Load data into table"""
        # See code.
        self.current_icon_list = [
            WorldPatrolLargeMapIcon(
                icon_name=icon.icon_name,
                template_id=icon.template_id,
                lm_pos=[icon.lm_pos.x, icon.lm_pos.y],
                tp_pos=[icon.tp_pos.x, icon.tp_pos.y] if icon.tp_pos else None,
            )
            for icon in self.original_icon_list
        ]
        
        self.table.setRowCount(len(self.current_icon_list))
        
        for row, icon in enumerate(self.current_icon_list):
            # -
            name_item = QTableWidgetItem(icon.icon_name)
            name_item.setFlags(name_item.flags() | Qt.ItemIsEditable)
            self.table.setItem(row, 0, name_item)
            
            # ID -
            template_item = QTableWidgetItem(icon.template_id)
            template_item.setFlags(template_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 1, template_item)
            
            # X -
            x_item = QTableWidgetItem(str(icon.lm_pos.x))
            x_item.setFlags(x_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 2, x_item)
            
            # Y -
            y_item = QTableWidgetItem(str(icon.lm_pos.y))
            y_item.setFlags(y_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 3, y_item)

            # X -
            tp_x_item = QTableWidgetItem(str(icon.tp_pos.x) if icon.tp_pos else '')
            tp_x_item.setFlags(tp_x_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 4, tp_x_item)

            # Y -
            tp_y_item = QTableWidgetItem(str(icon.tp_pos.y) if icon.tp_pos else '')
            tp_y_item.setFlags(tp_y_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 5, tp_y_item)
            
        # See code.
        self.table.itemChanged.connect(self._on_item_changed)

    def _reload_table_data(self):
        """Reload table data"""
        # ，
        self.table.itemChanged.disconnect()

        # See code.
        self.table.setRowCount(0)

        # See code.
        self.table.setRowCount(len(self.current_icon_list))

        # See code.
        for row, icon in enumerate(self.current_icon_list):
            # -
            name_item = QTableWidgetItem(icon.icon_name)
            name_item.setFlags(name_item.flags() | Qt.ItemIsEditable)
            self.table.setItem(row, 0, name_item)

            # ID -
            template_item = QTableWidgetItem(icon.template_id)
            template_item.setFlags(template_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 1, template_item)

            # X -
            x_item = QTableWidgetItem(str(icon.lm_pos.x))
            x_item.setFlags(x_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 2, x_item)

            # Y -
            y_item = QTableWidgetItem(str(icon.lm_pos.y))
            y_item.setFlags(y_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 3, y_item)

            # X -
            tp_x_item = QTableWidgetItem(str(icon.tp_pos.x) if icon.tp_pos else '')
            tp_x_item.setFlags(tp_x_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 4, tp_x_item)

            # Y -
            tp_y_item = QTableWidgetItem(str(icon.tp_pos.y) if icon.tp_pos else '')
            tp_y_item.setFlags(tp_y_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 5, tp_y_item)

        # See code.
        self.table.itemChanged.connect(self._on_item_changed)
        
    def _on_selection_changed(self):
        """Handle selection change"""
        selected_items = self.table.selectedItems()
        if selected_items:
            self.selected_row = selected_items[0].row()
            self.set_tp_pos_btn.setEnabled(True)  # See code.
            self.delete_btn.setEnabled(True)  # See code.
            self.icon_selected.emit(self.selected_row)
        else:
            self.selected_row = -1
            self.set_tp_pos_btn.setEnabled(False)  # See code.
            self.delete_btn.setEnabled(False)  # See code.
            
    def _on_item_changed(self, item):
        """Handle item change"""
        if item.column() == 0:  # See code.
            row = item.row()
            if 0 <= row < len(self.current_icon_list):
                self.current_icon_list[row].icon_name = item.text()
                
    def _on_save_clicked(self):
        """Save button clicked"""
        self.icons_saved.emit(self.current_icon_list)
        self.accept()
        
    def _on_cancel_clicked(self):
        """Cancel button clicked"""
        self.reject()

    def _on_delete_clicked(self):
        """Delete button clicked"""
        if self.selected_row >= 0 and self.selected_row < len(self.current_icon_list):
            # See code.
            icon = self.current_icon_list[self.selected_row]
            reply = QMessageBox.question(
                self,
                '确认删除',
                f'确定要删除图标 "{icon.icon_name}" ({icon.template_id}) 吗？\n此操作不可撤销。',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                # See code.
                del self.current_icon_list[self.selected_row]

                # See code.
                self._reload_table_data()

                # See code.
                self.selected_row = -1
                self.set_tp_pos_btn.setEnabled(False)
                self.delete_btn.setEnabled(False)

                # See code.
                self.icons_saved.emit(self.current_icon_list)

    def _on_set_tp_pos_clicked(self):
        """Set teleport coordinates button clicked"""
        if self.selected_row >= 0:
            # See code.
            if hasattr(self.parent(), 'get_current_calculated_pos'):
                pos = self.parent().get_current_calculated_pos()
                if pos is not None:
                    self.set_tp_pos_for_selected_icon(pos)
                else:
                    # See code.
                    print(gt('No calculation coordinates available'))
            else:
                print(gt('Cannot get main window coordinates'))

    def set_tp_pos_for_selected_icon(self, pos):
        """Set teleport coordinates for selected icon"""
        if 0 <= self.selected_row < len(self.current_icon_list):
            icon = self.current_icon_list[self.selected_row]
            icon.tp_pos = pos

            # See code.
            tp_x_item = QTableWidgetItem(str(pos.x))
            tp_y_item = QTableWidgetItem(str(pos.y))
            self.table.setItem(self.selected_row, 4, tp_x_item)
            self.table.setItem(self.selected_row, 5, tp_y_item)

            # See code.
            tp_x_item.setFlags(tp_x_item.flags() & ~Qt.ItemIsEditable)
            tp_y_item.setFlags(tp_y_item.flags() & ~Qt.ItemIsEditable)

    def highlight_icon(self, row: int):
        """Highlight icon at specified row"""
        if 0 <= row < self.table.rowCount():
            self.table.selectRow(row)
            self.table.scrollToItem(self.table.item(row, 0))
