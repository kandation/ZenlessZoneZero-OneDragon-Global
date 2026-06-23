import base64
import datetime
import json
import time
import urllib.parse

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class Webhook(PushChannel):
    """General Webhook push channel"""

    def __init__(self):
        """Initialize the general Webhook push channel"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="URL",
                title="URL",
                icon="LINK",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter webhook URL'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="METHOD",
                title=gt(Lng.UI_K_F9773A4EAB),
                icon="APPLICATION",
                field_type=FieldTypeEnum.COMBO,
                options=["POST", "GET", "PUT"],
                default="POST",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="CONTENT_TYPE",
                title="Content-Type",
                icon="CODE",
                field_type=FieldTypeEnum.COMBO,
                options=["application/json", "application/x-www-form-urlencoded", "application/xml", "text/plain"],
                default="application/json",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="HEADERS",
                title=gt(Lng.UI_K_565E12BC66),
                icon="LEFT_ARROW",
                field_type=FieldTypeEnum.KEY_VALUE,
            ),
            PushChannelConfigField(
                var_suffix="BODY",
                title=gt(Lng.UI_K_35796746AA),
                icon="DOCUMENT",
                field_type=FieldTypeEnum.CODE_EDITOR,
                language="json",
                placeholder=gt('Enter request body content'),
                required=True
            ),
        ]

        PushChannel.__init__(
            self,
            channel_id='WEBHOOK',
            channel_name='通用Webhook',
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
        Push message to general Webhook

        Args:
            config: Configuration dictionary containing URL, METHOD, CONTENT_TYPE, HEADERS and BODY
            title: Message title
            content: Message content
            image: Image data (base64 encoded supported)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            # See code.
            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            url = config.get('URL', '')
            method = config.get('METHOD', 'POST')
            content_type = config.get('CONTENT_TYPE', 'application/json')
            headers_str = config.get('HEADERS', '{}')
            body = config.get('BODY', '')

            # See code.
            proxies = self.get_proxy(proxy_url)

            # See code.
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            iso_timestamp = datetime.datetime.now().isoformat()
            unix_timestamp = str(int(time.time()))

            # See code.
            replacements = {
                "$title": title, "{{title}}": title,
                "$content": content, "{{content}}": content,
                "$timestamp": timestamp, "{{timestamp}}": timestamp,
                "$iso_timestamp": iso_timestamp, "{{iso_timestamp}}": iso_timestamp,
                "$unix_timestamp": unix_timestamp, "{{unix_timestamp}}": unix_timestamp,
            }

            # URL（URL）
            processed_url = url
            for placeholder, value in replacements.items():
                processed_url = processed_url.replace(placeholder, urllib.parse.quote_plus(str(value)))

            # Body（）
            processed_body = body
            for placeholder, value in replacements.items():
                processed_body = processed_body.replace(placeholder, str(value).replace("\n", "\\n"))

            # See code.
            if "$image" in processed_body:
                image_base64 = ""
                if image is not None:  # imageMatLike，，if image
                    try:
                        image_bytes = self.image_to_bytes(image)
                        if image_bytes:
                            image_bytes.seek(0)
                            image_base64 = base64.b64encode(image_bytes.getvalue()).decode('utf-8')
                    except Exception as e:
                        log.error(*log_pt('Image processing failed: %(p0)s', e))
                        image_base64 = ""

                processed_body = processed_body.replace("$image", image_base64)

            # See code.
            try:
                headers = json.loads(headers_str) if headers_str and headers_str != "{}" else {}
            except json.JSONDecodeError:
                # ，
                headers = {}
                if headers_str and headers_str != "{}":
                    for line in headers_str.split('\n'):
                        if ':' in line:
                            key, value = line.split(':', 1)
                            headers[key.strip()] = value.strip()

            # Content-Type
            headers['Content-Type'] = content_type

            # GET  body
            request_data = None if method == "GET" else processed_body.encode("utf-8")
            # See code.
            response = requests.request(
                method=method,
                url=processed_url,
                headers=headers,
                data=request_data,
                timeout=15,
                proxies=proxies,
            )

            # See code.
            response.raise_for_status()

            return True, f"Webhook推送成功！状态码: {response.status_code}"

        except requests.RequestException as e:
            log.error(*log_nt('Network request error'), exc_info=True)
            return False, f"网络请求异常: {str(e)}"
        except Exception as e:
            log.error(*log_nt('Webhook push error'), exc_info=True)
            return False, f"Webhook推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Webhook configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed and error message
        """
        url = config.get('URL', '')
        method = config.get('METHOD', '')
        content_type = config.get('CONTENT_TYPE', '')
        body = config.get('BODY', '')

        if not url.strip():
            return False, "URL不能为空"

        if not method.strip():
            return False, "HTTP方法不能为空"

        if method not in ["POST", "GET", "PUT"]:
            return False, "HTTP方法必须是 POST、GET 或 PUT"

        if not content_type.strip():
            return False, "Content-Type不能为空"

        if not body.strip():
            return False, "请求体不能为空"

        return True, "配置验证通过"
