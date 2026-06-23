from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QPoint, Property, QEasingCurve
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QScrollArea, QFrame
from qfluentwidgets import qconfig, Theme, isDarkTheme
from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon.utils import os_utils, yaml_utils
import os


class ScrollCreditsWidget(QWidget):
    """
    Movie credits scrolling widget.
    Maintains the scrolling effect of movie subtitles style, but optimized for performance and user experience.
    """

    def __init__(self, ctx: OneDragonEnvContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx

        # UI
        self._init_ui()

        # See code.
        self._init_animation()

        # See code.
        self._load_commit_data()

        # ，
        self._start_scroll()

    def _init_ui(self):
        """
        Initialize UI layout, maintaining movie subtitle style.
        """
        self.setMinimumHeight(400)
        
        # Theme-aware background and text colors
        bg_color = "#000000" if isDarkTheme() else "#ffffff"
        text_color = "#ffffff" if isDarkTheme() else "#000000"
        
        self.setStyleSheet(f"""
            ScrollCreditsWidget {{
                background-color: {bg_color};
                border-radius: 8px;
            }}
        """)

        # See code.
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        # See code.
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)

        # See code.
        self.scroll_container = QWidget()
        self.scroll_container.setStyleSheet("background-color: transparent;")
        self.scroll_area.setWidget(self.scroll_container)

        self.main_layout.addWidget(self.scroll_area)

        # See code.
        self.content_layout = QVBoxLayout(self.scroll_container)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.content_layout.setSpacing(30)

        # See code.
        self.title_label = QLabel("ONE DRAGON PROJECT")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet(f"""
            QLabel {{
                color: {text_color};
                font-size: 32px;
                font-weight: bold;
                margin-bottom: 30px;
                font-family: Arial, sans-serif;
            }}
        """)
        self.content_layout.addWidget(self.title_label)

        # See code.
        self.subtitle_label = QLabel(gt('Special Thanks'))
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setStyleSheet(f"""
            QLabel {{
                color: {text_color};
                font-size: 24px;
                font-weight: bold;
                margin-bottom: 20px;
                font-family: Arial, sans-serif;
            }}
        """)
        self.content_layout.addWidget(self.subtitle_label)

        # ，
        self.credits_container = QWidget()
        self.credits_container.setStyleSheet("background-color: transparent;")
        self.credits_layout = QVBoxLayout(self.credits_container)
        self.credits_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.credits_layout.setSpacing(15)  # See code.
        self.content_layout.addWidget(self.credits_container)

        # See code.
        self.end_label = QLabel(gt('Thank you for your support and companionship'))
        self.end_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.end_label.setStyleSheet(f"""
            QLabel {{
                color: {text_color};
                font-size: 20px;
                font-weight: bold;
                margin-top: 80px;
                margin-bottom: 40px;
                font-family: Arial, sans-serif;
            }}
        """)
        self.content_layout.addWidget(self.end_label)

    def _init_animation(self):
        """
        Initialize scroll animation
        """
        # ，QPropertyAnimation
        pass

    def _load_commit_data(self):
        """
        contributors.yaml
        """
        try:
            # See code.
            for i in reversed(range(self.credits_layout.count())):
                widget = self.credits_layout.itemAt(i).widget()
                if widget:
                    widget.deleteLater()

            # contributors.yaml
            contributors_file = os.path.join(os_utils.get_work_dir(), 'contributors.yaml')

            if not os.path.exists(contributors_file):
                # ，
                no_file_label = QLabel("contributors.yaml文件不存在")
                no_file_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                no_file_label.setStyleSheet("""
                    QLabel {
                        color: #ff6666;
                        font-size: 16px;
                        font-style: italic;
                    }
                """)
                self.credits_layout.addWidget(no_file_label)
                return

            # YAML
            with open(contributors_file, 'r', encoding='utf-8') as f:
                contributors_data = yaml_utils.safe_load(f)

            # - ，
            all_contributors = []

            # See code.
            # core_contributors  documentation_contributors
            # community_maintainers, recent_contributors, other_contributors
            categories_individual = [
                ('core_contributors', '核心贡献者', 'core'),
                ('documentation_contributors', '文档贡献者', 'documentation')
            ]

            # See code.
            for category_key, display_name, category_type in categories_individual:
                if category_key in contributors_data:
                    # See code.
                    all_contributors.append({
                        'name': gt(display_name),
                        'category': category_type,
                        'is_category_header': True
                    })
                    
                    # See code.
                    for item in contributors_data[category_key]:
                        if isinstance(item, dict) and 'name' in item:
                            # See code.
                            item_with_category = item.copy()
                            item_with_category['category'] = category_type
                            item_with_category['is_category_header'] = False
                            all_contributors.append(item_with_category)
                        else:
                            # ，
                            all_contributors.append({
                                'name': str(item),
                                'contributions': '',
                                'category': category_type,
                                'is_category_header': False
                            })

            # See code.
            categories_grouped = [
                ('community_maintainers', '社区维护者', 'community'),
                ('recent_contributors', '近期贡献者', 'recent'),
                ('other_contributors', '其他贡献者', 'other')
            ]

            for category_key, display_name, category_type in categories_grouped:
                if category_key in contributors_data:
                    # See code.
                    all_contributors.append({
                        'name': gt(display_name),
                        'category': category_type,
                        'is_category_header': True
                    })
                    
                    # See code.
                    for item in contributors_data[category_key]:
                        if isinstance(item, dict) and 'name' in item:
                            # members，
                            if 'members' in item:
                                # ，
                                item_with_category = item.copy()
                                item_with_category['category'] = category_type
                                item_with_category['is_category_header'] = False
                                all_contributors.append(item_with_category)
                            else:
                                # See code.
                                item_with_category = item.copy()
                                item_with_category['category'] = category_type
                                item_with_category['is_category_header'] = False
                                all_contributors.append(item_with_category)
                        else:
                            # ，
                            all_contributors.append({
                                'name': str(item),
                                'contributions': '',
                                'category': category_type,
                                'is_category_header': False
                            })

            # See code.
            for contributor in all_contributors:
                contributor_widget = self._create_contributor_widget(contributor)
                self.credits_layout.addWidget(contributor_widget)

            # ，
            if not all_contributors:
                no_data_label = QLabel(gt('Failed to get contributor information'))
                no_data_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                no_data_label.setStyleSheet("""
                    QLabel {
                        color: #999999;
                        font-size: 16px;
                        font-style: italic;
                    }
                """)
                self.credits_layout.addWidget(no_data_label)

        except Exception as e:
            log.error(*log_pt('Load contributor data failed: %(p0)s', e))
            # See code.
            error_label = QLabel(f"加载贡献者信息失败: {str(e)}")
            error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            error_label.setStyleSheet("""
                QLabel {
                    color: #ff6666;
                    font-size: 16px;
                    font-style: italic;
                }
            """)
            self.credits_layout.addWidget(error_label)

    def _create_contributor_widget(self, contributor):
        """
        Create a widget for a single contributor's info, with movie credits styling.

Args:
    contributor: Contributor info dict containing name and contributions.

Returns:
    Widget displaying contributor info.
        """
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")

        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(10, 5, 10, 5)  # See code.
        layout.setSpacing(4)  # See code.

        # See code.
        if contributor.get('is_category_header', False):
            # See code.
            text_color = "#ffffff" if isDarkTheme() else "#000000"
            border_color = "#444444" if isDarkTheme() else "#bbbbbb"
            
            # See code.
            title_text = contributor.get('name', '')
            name_label = QLabel(f"【{title_text}】")
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setStyleSheet(f"""
                QLabel {{
                    color: {text_color};  /* 根据主题设置文字颜色 */
                    font-size: 20px;
                    font-weight: bold;
                    padding: 10px;
                    font-family: Arial, sans-serif;
                    border-bottom: 1px solid {border_color};
                    margin-bottom: 10px;
                }}
            """)
            layout.addWidget(name_label)
            return widget

        # See code.
        main_text_color = "#ffffff" if isDarkTheme() else "#000000"
        secondary_text_color = "#cccccc" if isDarkTheme() else "#333333"
        light_text_color = "#aaaaaa" if isDarkTheme() else "#666666"
        
        # /
        title_text = contributor.get('name', '')
        name_label = QLabel(f"{title_text}")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # See code.
        name_label.setStyleSheet(f"""
            QLabel {{
                color: {main_text_color};  /* 根据主题设置文字颜色 */
                font-size: 18px;
                font-weight: bold;
                padding: 5px;
                font-family: Arial, sans-serif;
            }}
        """)
        
        layout.addWidget(name_label)

        # （），
        if 'members' in contributor and isinstance(contributor['members'], (list, tuple)):
            members = contributor['members']
            # ，
            members_text = '\n'.join(str(m) for m in members)
            members_label = QLabel(members_text)
            members_label.setWordWrap(True)
            members_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            members_label.setStyleSheet(f"""
                QLabel {{
                    color: {secondary_text_color};  /* 根据主题设置文字颜色 */
                    font-size: 16px;
                    padding: 10px 20px;  /* 增加内边距以适应多行文本 */
                    font-family: Arial, sans-serif;
                }}
            """)
            layout.addWidget(members_label)
            return widget

        # （）
        if 'role' in contributor:
            role_label = QLabel(f"{contributor['role']}")
            role_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            role_label.setStyleSheet(f"""
                QLabel {{
                    color: {secondary_text_color};  /* 根据主题设置文字颜色 */
                    font-size: 16px;
                    padding: 5px;
                    font-style: italic;
                    font-family: Arial, sans-serif;
                }}
            """)
            layout.addWidget(role_label)

        # （）
        if 'contributions' in contributor:
            contributions_label = QLabel(f"{contributor.get('contributions')}")
            contributions_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            contributions_label.setStyleSheet(f"""
                QLabel {{
                    color: {light_text_color};  /* 根据主题设置文字颜色 */
                    font-size: 14px;
                    padding: 5px;
                    font-family: Arial, sans-serif;
                }}
            """)
            layout.addWidget(contributions_label)

        return widget

    def _start_scroll(self):
        """
        Start scroll animation, adjust initial position to bring content into view faster.
        """
        # ，
        container_height = self.scroll_container.height()
        widget_height = self.height()

        # ，，
        initial_y = widget_height - 100  # 100
        self.scroll_container.move(0, initial_y)

        # ，
        end_y = -container_height - 100  # See code.

        # ，QPropertyAnimation，
        self.scroll_timer = QTimer()
        self.scroll_timer.timeout.connect(self._scroll_step)
        self.scroll_timer.start(24)  # 12，

        # See code.
        self.current_y = initial_y
        self.scroll_speed = 2  # 2，
        self.target_y = end_y

    def _scroll_step(self):
        """
        Execute scroll step
        """
        self.current_y -= self.scroll_speed
        self.scroll_container.move(0, self.current_y)

        # ，
        if self.current_y <= self.target_y:
            # See code.
            widget_height = self.height()
            self.current_y = widget_height - 100
            self.scroll_container.move(0, self.current_y)

    def resizeEvent(self, event):
        """
        Resize when window size changes
        """
        super().resizeEvent(event)

        # See code.
        if hasattr(self, 'scroll_timer'):
            self.scroll_timer.stop()
            self.scroll_timer.deleteLater()
        self._start_scroll()
