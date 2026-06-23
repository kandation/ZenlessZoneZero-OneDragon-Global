import json

from PySide6.QtCore import QRect, QRegularExpression, QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QIcon,
    QKeyEvent,
    QSyntaxHighlighter,
    QTextCharFormat,
)
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    Action,
    BodyLabel,
    FluentIcon,
    FluentIconBase,
    MessageBoxBase,
    PlainTextEdit,
    RoundMenu,
    SubtitleLabel,
    ToolButton,
    ToolTipFilter,
    ToolTipPosition,
    isDarkTheme,
)

from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.utils.layout_utils import IconSize, Margins
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase
from one_dragon.i18n import Lng


class TemplateVariables:
    """Template variables configuration class"""

    VARIABLES = [
        {"key": "$title", "name": "标题变量", "icon": FluentIcon.TAG},
        {"key": "$content", "name": "内容变量", "icon": FluentIcon.DOCUMENT},
        {"key": "$image", "name": "图片变量", "icon": FluentIcon.PHOTO},
        {"key": "$timestamp", "name": "时间戳 (2024-12-19 15:30:45)", "icon": FluentIcon.CALENDAR},
        {"key": "$iso_timestamp", "name": "ISO时间戳 (2024-12-19T15:30:45)", "icon": FluentIcon.CALENDAR},
        {"key": "$unix_timestamp", "name": "Unix时间戳 (1703004645)", "icon": FluentIcon.CALENDAR},
    ]

    @classmethod
    def get_variables(cls):
        """Get all variable configurations"""
        return cls.VARIABLES


class TemplateVariableMenu(RoundMenu):
    """Template variable selection menu"""

    # See code.
    variable_selected = Signal(str)  # See code.
    template_requested = Signal()    # See code.

    def __init__(self, parent=None, editor=None):
        super().__init__(parent=parent)
        self.editor = editor
        self._setup_menu()

    def _setup_menu(self):
        """Set up menu items"""
        # See code.
        variables = TemplateVariables.get_variables()

        # See code.
        for var_config in variables:
            action = Action(
                var_config["icon"],
                f"{var_config['key']} - {gt(var_config['name'])}",
                self
            )
            # ：
            action.triggered.connect(lambda checked=None, v=var_config['key']: self.variable_selected.emit(v))
            self.addAction(action)

        # See code.
        self.addSeparator()

        # See code.
        full_template_action = Action(
            FluentIcon.CODE,
            gt(Lng.UI_K_2DD255CC58),
            self
        )
        full_template_action.triggered.connect(lambda: self.template_requested.emit())
        self.addAction(full_template_action)

    def get_template_content(self) -> str:
        """Get full template content for use by parent component"""
        return '{\n  "title": "$title",\n  "content": "$content",\n  "image": "$image"\n}'


class LineNumberArea(QWidget):
    """Line number area"""

    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.line_labels = []  # BodyLabel

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.update_line_numbers(event)

    def update_line_numbers(self, event):
        """BodyLabel"""
        # See code.
        for label in self.line_labels:
            label.deleteLater()
        self.line_labels.clear()

        # See code.
        block = self.editor.firstVisibleBlock()
        block_number = block.blockNumber()
        top = int(self.editor.blockBoundingGeometry(block).translated(self.editor.contentOffset()).top())
        bottom = top + int(self.editor.blockBoundingRect(block).height())
        line_height = self.editor.fontMetrics().height()

        y_offset = 0
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                # BodyLabel
                line_label = BodyLabel(str(block_number + 1), self)
                line_label.setAlignment(Qt.AlignmentFlag.AlignRight)

                # See code.
                label_width = self.editor.line_number_area_width() - 3
                line_label.setGeometry(0, top, label_width, line_height)
                line_label.show()

                self.line_labels.append(line_label)

            block = block.next()
            top = bottom
            bottom = top + int(self.editor.blockBoundingRect(block).height())
            block_number += 1


class CodeEditor(PlainTextEdit):
    """A code editor supporting line numbers and tab indentation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(800, 400)

        self.line_number_area = LineNumberArea(self)

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)

        self.update_line_number_area_width(0)

        # tab4
        self.setTabStopDistance(40)

    def refresh_theme(self):
        """Refresh theme-related display"""
        self.line_number_area.update()
        # ，
        if hasattr(self, 'document') and self.document():
            highlighter = self.document().syntaxHighlighter()
            if highlighter and hasattr(highlighter, 'update_colors'):
                highlighter.update_colors()
                highlighter.rehighlight()

    def line_number_area_width(self):
        """Calculate line number area width"""
        digits = 1
        max_num = max(1, self.blockCount())
        while max_num >= 10:
            max_num //= 10
            digits += 1
        space = 3 + self.fontMetrics().horizontalAdvance('9') * digits
        return space

    def update_line_number_area_width(self, newBlockCount):
        """Update line number area width"""
        self.setViewportMargins(self.line_number_area_width(), 0, 4, 0)

    def update_line_number_area(self, rect, dy):
        """Update line number area"""
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())

        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, e):
        """Resize event"""
        super().resizeEvent(e)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def keyPressEvent(self, e: QKeyEvent):
        """Handles key press events, supporting tab indentation."""
        if e.key() == Qt.Key.Key_Tab:
            cursor = self.textCursor()

            # See code.
            if cursor.hasSelection():
                # ，
                start = cursor.selectionStart()
                end = cursor.selectionEnd()

                # See code.
                cursor.setPosition(start)
                start_block = cursor.blockNumber()

                # See code.
                cursor.setPosition(end)
                end_block = cursor.blockNumber()

                # See code.
                cursor.beginEditBlock()

                # See code.
                for block_num in range(start_block, end_block + 1):
                    cursor.setPosition(self.document().findBlockByNumber(block_num).position())
                    cursor.insertText("    ")  # 4

                cursor.endEditBlock()

                # See code.
                cursor.setPosition(start)
                cursor.setPosition(end + (end_block - start_block + 1) * 4, cursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
                return
            else:
                # 4
                cursor.insertText("    ")
                return

        elif e.key() == Qt.Key.Key_Backtab:
            cursor = self.textCursor()

            # See code.
            if cursor.hasSelection():
                # ，
                start = cursor.selectionStart()
                end = cursor.selectionEnd()

                # See code.
                cursor.setPosition(start)
                start_block = cursor.blockNumber()

                # See code.
                cursor.setPosition(end)
                end_block = cursor.blockNumber()

                # See code.
                cursor.beginEditBlock()

                removed_chars = 0
                # See code.
                for block_num in range(start_block, end_block + 1):
                    block = self.document().findBlockByNumber(block_num)
                    cursor.setPosition(block.position())
                    cursor.setPosition(block.position() + min(4, block.length() - 1), cursor.MoveMode.KeepAnchor)
                    text = cursor.selectedText()

                    # See code.
                    spaces_to_remove = 0
                    for char in text:
                        if char == ' ' and spaces_to_remove < 4:
                            spaces_to_remove += 1
                        else:
                            break

                    if spaces_to_remove > 0:
                        cursor.setPosition(block.position())
                        cursor.setPosition(block.position() + spaces_to_remove, cursor.MoveMode.KeepAnchor)
                        cursor.removeSelectedText()
                        removed_chars += spaces_to_remove

                cursor.endEditBlock()

                # See code.
                cursor.setPosition(start)
                cursor.setPosition(max(start, end - removed_chars), cursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
                return
            else:
                # See code.
                cursor.select(cursor.SelectionType.LineUnderCursor)
                text = cursor.selectedText()
                if text.startswith("    "):
                    # 4
                    cursor.insertText(text[4:])
                    return

        super().keyPressEvent(e)


class JsonEditorMixin:
    """Mixin class for JSON editor functionality, providing common operation methods."""

    def _format_json(self):
        """JSON"""
        try:
            current_text = self.editor.toPlainText().strip()
            if current_text:
                # JSON
                parsed_json = json.loads(current_text)
                formatted_json = json.dumps(parsed_json, indent=4, ensure_ascii=False)
                self.editor.setPlainText(formatted_json)
        except json.JSONDecodeError:
            # JSON，
            pass
        except Exception:
            log.error(*log_nt('Failed to format JSON'), exc_info=True)

    def _compact_json(self, text: str) -> str:
        """Compacts JSON content by removing spaces and newlines."""
        try:
            if text.strip():
                parsed_json = json.loads(text)
                return json.dumps(parsed_json, separators=(',', ':'), ensure_ascii=False)
            return text
        except json.JSONDecodeError:
            # JSON，
            return text
        except Exception:
            log.error(*log_nt('JSON minification failed'), exc_info=True)
            return text

    def _is_compact_json(self, text: str) -> bool:
        """Checks if JSON is in compact format (no extra spaces or newlines)."""
        try:
            if not text.strip():
                return False
            parsed_json = json.loads(text)
            compact_json = json.dumps(parsed_json, separators=(',', ':'), ensure_ascii=False)
            return text.strip() == compact_json
        except json.JSONDecodeError:
            return False
        except Exception:
            return False

    def _show_template_menu(self):
        """Show template variable menu"""
        # See code.
        button_pos = self.template_btn.mapToGlobal(self.template_btn.rect().bottomLeft())
        # ， exec()
        self.template_menu.popup(button_pos)

    def _insert_variable(self, variable: str):
        """Insert variable at cursor position"""
        self.editor.insertPlainText(variable)

    def _insert_template(self):
        """Insert full template"""
        template_content = self.template_menu.get_template_content()
        self.editor.insertPlainText(template_content)

    def _create_template_menu_and_button(self, button_layout):
        """Common method to create template button and menu"""
        # See code.
        self.template_btn = ToolButton(FluentIcon.TAG, self)
        self.template_btn.clicked.connect(self._show_template_menu)

        # tooltip
        self.template_btn.setToolTip(gt(Lng.UI_K_B3E42B847B))
        self.template_btn.installEventFilter(ToolTipFilter(self.template_btn, showDelay=500, position=ToolTipPosition.TOP))

        # ，
        parent_widget = self.parent_widget if hasattr(self, 'parent_widget') and self.parent_widget else self
        self.template_menu = TemplateVariableMenu(parent=parent_widget, editor=self.editor)

        # See code.
        self.template_menu.variable_selected.connect(self._insert_variable)
        self.template_menu.template_requested.connect(self._insert_template)

        button_layout.addWidget(self.template_btn)


class BaseCodeEditorDialog(MessageBoxBase):
    """Base class for code editor dialog, providing basic layout with editor, title, and buttons."""

    def __init__(self, parent=None, title: str = "代码编辑器",
                 placeholder: str = "", initial_code: str = ""):
        super().__init__(parent)

        self._title_layout = QHBoxLayout()
        self.titleLabel = SubtitleLabel(gt(title))
        self._title_layout.addWidget(self.titleLabel)
        self._title_layout.addStretch()
        self.viewLayout.addLayout(self._title_layout)

        self.editor = CodeEditor(self)
        if placeholder:
            self.editor.setPlaceholderText(placeholder)
        self.editor.setMinimumSize(600, 400)
        if initial_code:
            self.editor.setPlainText(initial_code)

        # _setup_editor_layout
        self._setup_editor_layout()

        self.viewLayout.addSpacing(16)
        self.yesButton.setText(gt(Lng.UI_OK))
        self.cancelButton.setText(gt(Lng.UI_CANCEL))

    def _setup_editor_layout(self) -> None:
        """Subclasses override this method to set up the highlighter and editor layout."""
        self.viewLayout.addWidget(self.editor)

    def get_text(self) -> str:
        return self.editor.toPlainText()


class JsonCodeEditorDialog(BaseCodeEditorDialog, JsonEditorMixin):
    """JSON code editor dialog."""

    def __init__(self, parent=None, title: str = "代码编辑器", adapter=None):
        self.adapter = adapter
        super().__init__(parent=parent, title=title,
                         placeholder=gt(Lng.UI_K_186EF58900))
        if self.adapter is not None:
            # ，
            value = self.adapter.get_value()
            # JSON，
            if self._is_compact_json(value):
                try:
                    parsed_json = json.loads(value)
                    formatted_json = json.dumps(parsed_json, indent=4, ensure_ascii=False)
                    self.editor.setPlainText(formatted_json)
                except (json.JSONDecodeError, TypeError):
                    self.editor.setPlainText(value)
            else:
                self.editor.setPlainText(value)
            self.editor.textChanged.connect(self._on_text_changed)

    def _setup_editor_layout(self) -> None:
        self.highlighter = JsonHighlighter(self.editor.document())

        editor_layout = QHBoxLayout()
        editor_layout.addWidget(self.editor)

        # See code.
        button_layout = QVBoxLayout()
        button_layout.setContentsMargins(8, 0, 0, 0)
        button_layout.setSpacing(4)

        self.format_btn = ToolButton(FluentIcon.CODE, self)
        self.format_btn.clicked.connect(self._format_json)
        button_layout.addWidget(self.format_btn)

        # See code.
        self._create_template_menu_and_button(button_layout)
        button_layout.addStretch()

        editor_layout.addLayout(button_layout)

        # See code.
        editor_widget = QWidget()
        editor_widget.setLayout(editor_layout)
        self.viewLayout.addWidget(editor_widget)

    def _on_text_changed(self):
        if self.adapter is not None:
            val = self.editor.toPlainText()
            # JSON
            compact_val = self._compact_json(val)
            self.adapter.set_value(compact_val)


class PythonCodeEditorDialog(BaseCodeEditorDialog):
    """Python code editor dialog."""

    def __init__(self, parent=None, title: str = "Python 脚本编辑器",
                 initial_code: str = "", script_path: str = ""):
        self._script_path = script_path
        super().__init__(parent=parent, title=title,
                         placeholder=gt('Enter Python script'),
                         initial_code=initial_code)
        self.yesButton.setText(gt(Lng.UI_SAVE))
        self.cancelButton.setText(gt(Lng.UI_CANCEL))

        if script_path:
            from qfluentwidgets import PushButton
            self.external_edit_btn = PushButton(FluentIcon.EDIT, '外部编辑')
            self.external_edit_btn.clicked.connect(self._on_external_edit)
            # ，
            self.buttonLayout.insertWidget(0, self.external_edit_btn)
            self.buttonLayout.insertStretch(1)

    def _setup_editor_layout(self) -> None:
        self.highlighter = PythonHighlighter(self.editor.document())
        self.viewLayout.addWidget(self.editor)

    def _on_external_edit(self) -> None:
        if not self._script_path:
            return
        # See code.
        with open(self._script_path, 'w', encoding='utf-8') as f:
            f.write(self.editor.toPlainText())
        if QDesktopServices.openUrl(QUrl.fromLocalFile(self._script_path)):
            self.reject()
        else:
            log.error(*log_nt('Failed to open external editor: %(p0)s', p0=self._script_path))

    def get_code(self) -> str:
        return self.editor.toPlainText()


class JsonHighlighter(QSyntaxHighlighter):
    """JSON"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_theme_is_dark = isDarkTheme()
        self.update_colors()

    def update_colors(self):
        """Update colors according to theme"""
        self.highlighting_rules = []

        if isDarkTheme():
            keyword_color = "#d19ad1"
            key_color = "#9cdcfe"
            string_color = "#ce9178"
            number_color = "#b5cea8"
        else:
            keyword_color = "#c586c0"
            key_color = "#9cdcfe"
            string_color = "#ce9178"
            number_color = "#b5cea8"

        # (true, false, null)
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor(keyword_color))
        keywords = ["\\btrue\\b", "\\bfalse\\b", "\\bnull\\b"]
        for word in keywords:
            pattern = QRegularExpression(word)
            self.highlighting_rules.append((pattern, keyword_format))

        # (，)
        key_format = QTextCharFormat()
        key_format.setForeground(QColor(key_color))
        self.highlighting_rules.append((QRegularExpression('\".*?\"(?=\\s*:)'), key_format))

        # See code.
        string_format = QTextCharFormat()
        string_format.setForeground(QColor(string_color))
        self.highlighting_rules.append((QRegularExpression('\".*?\"'), string_format))

        # See code.
        number_format = QTextCharFormat()
        number_format.setForeground(QColor(number_color))
        self.highlighting_rules.append((QRegularExpression("\\b-?[0-9]+(\\.[0-9]+)?([eE][-+]?[0-9]+)?\\b"), number_format))

    def highlightBlock(self, text):
        # See code.
        current_theme_is_dark = isDarkTheme()
        if current_theme_is_dark != self._current_theme_is_dark:
            self._current_theme_is_dark = current_theme_is_dark
            self.update_colors()

        for pattern, format in self.highlighting_rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                match = it.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)


class PythonHighlighter(QSyntaxHighlighter):
    """Python syntax highlighter."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_theme_is_dark = isDarkTheme()
        self.update_colors()

    def update_colors(self):
        """Update colors according to theme"""
        self.highlighting_rules = []

        if isDarkTheme():
            keyword_color = "#569cd6"
            builtin_color = "#4ec9b0"
            string_color = "#ce9178"
            comment_color = "#6a9955"
            number_color = "#b5cea8"
            decorator_color = "#d7ba7d"
        else:
            keyword_color = "#0000ff"
            builtin_color = "#267f99"
            string_color = "#a31515"
            comment_color = "#008000"
            number_color = "#098658"
            decorator_color = "#795e26"

        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor(keyword_color))
        keywords = [
            'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await',
            'break', 'class', 'continue', 'def', 'del', 'elif', 'else', 'except',
            'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is',
            'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return',
            'try', 'while', 'with', 'yield',
        ]
        for word in keywords:
            self.highlighting_rules.append(
                (QRegularExpression(f'\\b{word}\\b'), keyword_format)
            )

        builtin_format = QTextCharFormat()
        builtin_format.setForeground(QColor(builtin_color))
        builtins_list = [
            'print', 'len', 'range', 'int', 'str', 'float', 'list', 'dict',
            'set', 'tuple', 'bool', 'type', 'isinstance', 'open', 'input',
            'map', 'filter', 'zip', 'enumerate', 'sorted', 'reversed',
            'abs', 'max', 'min', 'sum', 'any', 'all', 'super', 'self',
        ]
        for word in builtins_list:
            self.highlighting_rules.append(
                (QRegularExpression(f'\\b{word}\\b'), builtin_format)
            )

        decorator_format = QTextCharFormat()
        decorator_format.setForeground(QColor(decorator_color))
        self.highlighting_rules.append(
            (QRegularExpression(r'@\w+'), decorator_format)
        )

        number_format = QTextCharFormat()
        number_format.setForeground(QColor(number_color))
        self.highlighting_rules.append(
            (QRegularExpression(r'\b-?[0-9]+(\.[0-9]+)?([eE][-+]?[0-9]+)?\b'), number_format)
        )

        string_format = QTextCharFormat()
        string_format.setForeground(QColor(string_color))
        self.highlighting_rules.append(
            (QRegularExpression(r"'[^']*'"), string_format)
        )
        self.highlighting_rules.append(
            (QRegularExpression(r'"[^"]*"'), string_format)
        )

        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor(comment_color))
        self.highlighting_rules.append(
            (QRegularExpression(r'#.*$'), comment_format)
        )

    def highlightBlock(self, text):
        current_theme_is_dark = isDarkTheme()
        if current_theme_is_dark != self._current_theme_is_dark:
            self._current_theme_is_dark = current_theme_is_dark
            self.update_colors()

        for pattern, fmt in self.highlighting_rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                match = it.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), fmt)


class CodeEditorSettingCard(SettingCardBase, AdapterInitMixin, JsonEditorMixin):
    """Setting card with code editor"""

    value_changed = Signal(str)

    def __init__(self,
                 icon: str | QIcon | FluentIconBase, title: str, content: str | None = None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 parent=None):

        SettingCardBase.__init__(
            self,
            icon=icon,
            title=title,
            content=content,
            icon_size=icon_size,
            margins=margins,
            parent=parent
        )
        AdapterInitMixin.__init__(self)

        self.parent_widget = parent

        # See code.
        self.editor = PlainTextEdit(self)
        self.editor.setPlaceholderText("请输入 JSON 格式的请求体")
        self.highlighter = JsonHighlighter(self.editor.document())

        # See code.
        button_layout = QVBoxLayout()
        button_layout.setContentsMargins(16, 16, 16, 16)
        button_layout.setSpacing(4)

        # See code.
        self.pop_btn = ToolButton(FluentIcon.LINK, self)
        self.pop_btn.clicked.connect(self._pop_editor)
        button_layout.addWidget(self.pop_btn)

        # See code.
        self.format_btn = ToolButton(FluentIcon.CODE, self)
        self.format_btn.clicked.connect(self._format_json)
        button_layout.addWidget(self.format_btn)

        # See code.
        self._create_template_menu_and_button(button_layout)

        # See code.
        editor_horizontal_layout = QHBoxLayout()
        editor_horizontal_layout.addWidget(self.editor)
        editor_horizontal_layout.addLayout(button_layout)

        # See code.
        editor_with_spacing_layout = QVBoxLayout()
        editor_with_spacing_layout.setContentsMargins(0, 16, 0, 16)
        editor_with_spacing_layout.addLayout(editor_horizontal_layout)

        # widget
        editor_container = QWidget()
        editor_container.setLayout(editor_with_spacing_layout)

        self.hBoxLayout.addWidget(editor_container)
        self.editor.textChanged.connect(self._on_text_changed)

        self.setFixedHeight(self.sizeHint().height())

    def _on_text_changed(self):
        val = self.editor.toPlainText()

        if self.adapter is not None:
            # JSON
            compact_val = self._compact_json(val)
            self.adapter.set_value(compact_val)

        self.value_changed.emit(val)

    def getValue(self) -> str:
        return self.editor.toPlainText()

    def setValue(self, value: str, emit_signal: bool = True):
        if not emit_signal:
            self.editor.blockSignals(True)

        try:
            parsed_json = json.loads(value)
            pretty_json = json.dumps(parsed_json, indent=4, ensure_ascii=False)
            self.editor.setPlainText(pretty_json)
        except (json.JSONDecodeError, TypeError):
            self.editor.setPlainText(value)

        if not emit_signal:
            self.editor.blockSignals(False)

    def _pop_editor(self):
        """Pop up code editor window"""
        # ，
        dialog = JsonCodeEditorDialog(
            parent=self.window(),
            title=gt(Lng.UI_K_DD22BDDCCC),
            adapter=self.adapter
        )
        dialog.exec()

        # ，
        if self.adapter is not None:
            # ，
            self.setValue(self.adapter.get_value(), emit_signal=False)

    def default_adapter_value(self) -> str:
        return ""
