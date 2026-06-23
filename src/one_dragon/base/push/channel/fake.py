from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel


class FakePushChannel(PushChannel):

    def __init__(self):
        config_schema = []

        super().__init__(
            channel_id='FAKE',
            channel_name='下面的方法无人维护，遇到问题请自行解决',
            config_schema=config_schema
        )

    def push(
        self,
        config: dict[str, str],
        title: str,
        content: str,
        image: MatLike | None = None,
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Args:
            config: Configuration dictionary
            title: Message title
            content: Message content
            image: Image data
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether successful, error message
        """
        return False, '不支持'

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        return False, '不支持'
