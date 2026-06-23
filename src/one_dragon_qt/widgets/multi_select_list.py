from PySide6.QtGui import QMouseEvent
from qfluentwidgets import ListWidget


class MultiSelectListWidget(ListWidget):
    """
    Fix residual highlighting in qfluentwidgets ListWidget after deselecting in MultiSelection mode.

Root cause: In TableItemDelegate.setSelectedRows, the pressedRow of deselected rows is not cleared, causing the paint method to still draw the pressed background for that row.
    """

    def mouseReleaseEvent(self, e: QMouseEvent) -> None:
        super().mouseReleaseEvent(e)
        self.delegate.setPressedRow(-1)
        self.viewport().update()
