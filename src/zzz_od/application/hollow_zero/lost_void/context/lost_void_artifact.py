from typing import Optional


class LostVoidArtifact:

    def __init__(self, category: str, name: str, level: str,
                 is_gear: bool = False,
                 template_id: Optional[str] = None):
        self.category: str = category  # See code.
        self.name: str = name  # See code.
        self.level: str = level  # See code.
        self.is_gear: bool = is_gear  # See code.
        self.template_id: str = template_id  # ID

    @property
    def display_name(self) -> str:
        """
        Full name displayed in game
:return:
        """
        if self.category not in ['卡牌', '无详情']:
            return f'[{self.category}]{self.name}'
        else:
            return self.name
