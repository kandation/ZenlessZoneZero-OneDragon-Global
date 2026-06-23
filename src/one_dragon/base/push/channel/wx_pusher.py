import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.i18_utils import gt


class WxPusher(PushChannel):
    """WxPusher"""

    def __init__(self):
        """WxPusher"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="APP_TOKEN",
                title="appToken",
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter appToken'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TOPIC_IDS",
                title="TOPIC_IDs",
                icon="PEOPLE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Separate multiple with semicolon ;'),
                required=False
            ),
            PushChannelConfigField(
                var_suffix="UIDS",
                title="UIDs",
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Configure at Least One'),
                required=False
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='WXPUSHER',
            channel_name='WxPusher',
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
        Push a message to WxPusher

        Args:
            config: Configuration dictionary containing APP_TOKEN, TOPIC_IDS, and UIDS
            title: Message title
            content: Message content
            image: Image data (WxPusher currently does not support image push)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether successful and error message
        """
        try:
            # See code.
            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            app_token = config.get('APP_TOKEN', '')
            topic_ids_str = config.get('TOPIC_IDS', '')
            uids_str = config.get('UIDS', '')

            # topic_idsuids，
            topic_ids = []
            if topic_ids_str:
                topic_ids = [
                    int(id.strip())
                    for id in topic_ids_str.split(";")
                    if id.strip()
                ]

            uids = []
            if uids_str:
                uids = [
                    uid.strip()
                    for uid in uids_str.split(";")
                    if uid.strip()
                ]

            # topic_ids uids
            if not topic_ids and not uids:
                return False, "主题ID和用户ID至少需要配置其中之一"

            # See code.
            data = {
                "appToken": app_token,
                "content": f"<h1>{title}</h1><br/><div style='white-space: pre-wrap;'>{content}</div>",
                "summary": title,
                "contentType": 2,
                "topicIds": topic_ids,
                "uids": uids,
                "verifyPayType": 0,
            }

            # See code.
            url = "https://wxpusher.zjiecode.com/api/send/message"
            headers = {"Content-Type": "application/json"}
            response = requests.post(url=url, json=data, headers=headers, timeout=15)

            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 1000:
                    return True, "推送成功"
                else:
                    return False, f"WxPusher推送失败: {result.get('msg', '未知错误')}"
            else:
                return False, f"HTTP请求失败，状态码: {response.status_code}"

        except requests.RequestException as e:
            return False, f"网络请求异常: {str(e)}"
        except Exception as e:
            return False, f"WxPusher推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate WxPusher configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed and error message
        """
        app_token = config.get('APP_TOKEN', '')
        topic_ids_str = config.get('TOPIC_IDS', '')
        uids_str = config.get('UIDS', '')

        if not app_token.strip():
            return False, "appToken不能为空"

        if not topic_ids_str.strip() and not uids_str.strip():
            return False, "主题ID和用户ID至少需要配置其中之一"

        # ID（）
        if topic_ids_str.strip():
            try:
                topic_ids = [
                    int(id.strip())
                    for id in topic_ids_str.split(";")
                    if id.strip()
                ]
                if not topic_ids:
                    return False, "主题ID格式不正确"
            except ValueError:
                return False, "主题ID必须为数字"

        return True, "配置验证通过"
