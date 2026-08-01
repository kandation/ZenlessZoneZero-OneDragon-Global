from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, 
                               QTableWidgetItem, QPushButton, QHeaderView, 
                               QComboBox, QLineEdit, QSpinBox, QMessageBox)
from qfluentwidgets import FluentIcon

from one_dragon.utils.i18_utils import gt
from zzz_od.application.world_patrol.world_patrol_route import WorldPatrolOperation, WorldPatrolOpType
from one_dragon.i18n import Lng


class RouteOperationEditorDialog(QDialog):
    """Route operation editor dialog"""
    
    operations_updated = Signal(list)  # See code.
    
    def __init__(self, op_list: list[WorldPatrolOperation], parent=None):
        super().__init__(parent)
        self.original_op_list = op_list
        self.current_op_list = []
        
        self.setWindowTitle(gt(Lng.OP_K_62AB1F560A))
        self.setModal(True)  # See code.
        self.resize(800, 600)
        
        # See code.
        self.setWindowIcon(FluentIcon.EDIT.icon())
        
        self._init_ui()
        self._load_data()
        
    def _init_ui(self):
        """UI"""
        layout = QVBoxLayout(self)
        
        # See code.
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            gt(Lng.OP_K_FAAADC447B), gt(Lng.OP_K_DE9CC3DD82), gt(Lng.OP_K_3812515D1B), gt(Lng.OP_K_EEDA260C6A),
        ])
        
        # See code.
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 80)
        self.table.setColumnWidth(1, 120)
        
        layout.addWidget(self.table)
        
        # See code.
        button_layout = QHBoxLayout()
        
        self.add_btn = QPushButton(gt(Lng.OP_K_84A2F40385))
        self.add_btn.clicked.connect(self._on_add_clicked)
        button_layout.addWidget(self.add_btn)
        
        self.delete_btn = QPushButton(gt(Lng.OP_K_CD0B9ACA27))
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        button_layout.addWidget(self.delete_btn)
        
        self.move_up_btn = QPushButton(gt(Lng.OP_K_315EACD193))
        self.move_up_btn.clicked.connect(self._on_move_up_clicked)
        button_layout.addWidget(self.move_up_btn)
        
        self.move_down_btn = QPushButton(gt(Lng.OP_K_17ACD250DA))
        self.move_down_btn.clicked.connect(self._on_move_down_clicked)
        button_layout.addWidget(self.move_down_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # /
        confirm_layout = QHBoxLayout()
        confirm_layout.addStretch()
        
        self.save_btn = QPushButton(gt(Lng.UI_SAVE))
        self.save_btn.clicked.connect(self._on_save_clicked)
        confirm_layout.addWidget(self.save_btn)
        
        self.cancel_btn = QPushButton(gt(Lng.UI_CANCEL))
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        confirm_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(confirm_layout)
        
    def _load_data(self):
        """Load data into table"""
        # See code.
        self.current_op_list = []
        for op in self.original_op_list:
            new_op = WorldPatrolOperation(op.op_type, op.data.copy())
            self.current_op_list.append(new_op)
        
        self._refresh_table()
        
    def _refresh_table(self):
        """Refresh table display"""
        self.table.setRowCount(len(self.current_op_list))
        
        for i, op in enumerate(self.current_op_list):
            # （）
            index_item = QTableWidgetItem(str(i))
            index_item.setFlags(index_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 0, index_item)
            
            # See code.
            op_type_combo = QComboBox()
            op_type_combo.addItems([WorldPatrolOpType.MOVE])  # MOVE
            op_type_combo.setCurrentText(op.op_type)
            op_type_combo.currentTextChanged.connect(lambda text, row=i: self._on_op_type_changed(row, text))
            self.table.setCellWidget(i, 1, op_type_combo)
            
            # 1（x）
            data1_item = QTableWidgetItem(op.data[0] if len(op.data) > 0 else '')
            self.table.setItem(i, 2, data1_item)
            
            # 2（y）
            data2_item = QTableWidgetItem(op.data[1] if len(op.data) > 1 else '')
            self.table.setItem(i, 3, data2_item)
        
        # See code.
        self.table.itemChanged.connect(self._on_item_changed)
        
    def _on_op_type_changed(self, row: int, op_type: str):
        """Operation type changed"""
        if 0 <= row < len(self.current_op_list):
            self.current_op_list[row].op_type = op_type
            
    def _on_item_changed(self, item: QTableWidgetItem):
        """Table item changed"""
        row = item.row()
        col = item.column()
        
        if 0 <= row < len(self.current_op_list):
            if col == 2:  # 1
                if len(self.current_op_list[row].data) == 0:
                    self.current_op_list[row].data = ['', '']
                self.current_op_list[row].data[0] = item.text()
            elif col == 3:  # 2
                if len(self.current_op_list[row].data) < 2:
                    self.current_op_list[row].data = [
                        self.current_op_list[row].data[0] if len(self.current_op_list[row].data) > 0 else '',
                        ''
                    ]
                self.current_op_list[row].data[1] = item.text()
                
    def _on_add_clicked(self):
        """Add operation"""
        new_op = WorldPatrolOperation(WorldPatrolOpType.MOVE, ['0', '0'])
        self.current_op_list.append(new_op)
        self._refresh_table()
        
    def _on_delete_clicked(self):
        """Delete selected operation"""
        current_row = self.table.currentRow()
        if 0 <= current_row < len(self.current_op_list):
            reply = QMessageBox.question(self, '确认删除', 
                                       f'确定要删除第{current_row}个操作吗？',
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                del self.current_op_list[current_row]
                self._refresh_table()
                
    def _on_move_up_clicked(self):
        """Move operation up"""
        current_row = self.table.currentRow()
        if current_row > 0:
            # See code.
            self.current_op_list[current_row], self.current_op_list[current_row - 1] = \
                self.current_op_list[current_row - 1], self.current_op_list[current_row]
            self._refresh_table()
            self.table.setCurrentCell(current_row - 1, 0)
            
    def _on_move_down_clicked(self):
        """Move operation down"""
        current_row = self.table.currentRow()
        if 0 <= current_row < len(self.current_op_list) - 1:
            # See code.
            self.current_op_list[current_row], self.current_op_list[current_row + 1] = \
                self.current_op_list[current_row + 1], self.current_op_list[current_row]
            self._refresh_table()
            self.table.setCurrentCell(current_row + 1, 0)
            
    def _on_save_clicked(self):
        """Save button clicked"""
        # See code.
        for i, op in enumerate(self.current_op_list):
            if len(op.data) < 2:
                QMessageBox.warning(self, '数据错误', f'第{i}个操作的数据不完整')
                return
            try:
                # See code.
                float(op.data[0])
                float(op.data[1])
            except ValueError:
                QMessageBox.warning(self, '数据错误', f'第{i}个操作的坐标数据必须是数字')
                return
        
        self.operations_updated.emit(self.current_op_list)
        self.accept()
        
    def _on_cancel_clicked(self):
        """Cancel button clicked"""
        self.reject()
