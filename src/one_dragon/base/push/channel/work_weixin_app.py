"""
WeChat Work Application Push Channel

Provides functionality to send text and rich media messages via WeChat Work application.
Requires configuration of CorpID, CorpSecret, AgentId, and supports image upload.
"""

import json
import time
import requests
import threading
from typing import Optional, Tuple

from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class WorkWeixinApp(PushChannel):
    """WorkWeixinApp push channel implementation class"""

    # API
    _BASE_API_URL = "https://qyapi.weixin.qq.com"

    # Access Token ，
    _last_access_token_info: Tuple[str, float] = ("", 0.0)
    _access_token_lock = threading.Lock()

    def __init__(self) -> None:
        """Initialize WorkWeixinApp push channel"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="CORP_ID",
                title=gt(Lng.UI_K_2EEEB3035C),
                icon="APPLICATION",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('WeCom Admin -> My Company -> Company Info -> Corp ID'),
                required=True,
            ),
            PushChannelConfigField(
                var_suffix="CORP_SECRET",
                title=gt(Lng.UI_K_2C9C0D1726),
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('WeCom Admin -> App Management -> Custom Apps -> Your App -> Secret'),
                required=True,
            ),
            PushChannelConfigField(
                var_suffix="AGENT_ID",
                title=gt(Lng.UI_K_348ABDA7DD),
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('WeCom Admin -> App Management -> Custom Apps -> Your App -> AgentId'),
                required=True,
            ),
            PushChannelConfigField(
                var_suffix="TO_USER",
                title=gt(Lng.UI_K_3534EE72E2),
                icon="PEOPLE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt("Member IDs, separate multiple with '|'. Default @all"),
                default="@all",
                required=False,
            ),
        ]

        PushChannel.__init__(
            self,
            channel_id='QYWX_APP',
            channel_name='企业微信应用',
            config_schema=config_schema
        )

    def _get_access_token(
        self,
        corpid: str,
        corpsecret: str,
        proxies: Optional[dict[str, str]]
    ) -> Tuple[str, str]:
        """
        Get the access_token for the WeChat Work application and manage caching.
        The access_token is valid for 7200 seconds and will be refreshed 300 seconds in advance.
        """
        with self._access_token_lock:
            cached_token, expires_at = self._last_access_token_info

            # ，
            if cached_token and (expires_at - time.time() > 300):
                return cached_token, ""

            # access_token
            get_token_url = f"{self._BASE_API_URL}/cgi-bin/gettoken"
            params = {
                "corpid": corpid,
                "corpsecret": corpsecret,
            }
            try:
                response = requests.get(get_token_url, params=params, proxies=proxies, timeout=10)
                response.raise_for_status()
                data = response.json()

                if data.get("errcode") == 0:
                    access_token = data["access_token"]
                    expires_in = data["expires_in"]  # 7200
                    self._last_access_token_info = (access_token, time.time() + expires_in)
                    log.info(*log_nt('WeCom (Work WeChat) app Access Token obtained successfully'))
                    return access_token, ""
                else:
                    return "", f"获取 Access Token 失败: {data.get('errmsg', '未知错误')}"
            except Exception as e:
                log.error(*log_nt('Failed to get WeCom app Access Token'), exc_info=True)
                return "", f"获取 Access Token 异常: {str(e)}"

    def _upload_image_media(
        self,
        access_token: str,
        image: MatLike,
        proxies: Optional[dict[str, str]]
    ) -> Tuple[str, str]:
        """
        Upload an image to WeChat Work temporary material and obtain a media_id.
        The temporary material media_id is valid for 3 days.
        """
        upload_url = f"{self._BASE_API_URL}/cgi-bin/media/upload?access_token={access_token}&type=image"

        # ：2MB
        TARGET_SIZE = 2 * 1024 * 1024
        image_bytes_io = self.image_to_bytes(image, max_bytes=TARGET_SIZE)

        if image_bytes_io is None:
            return "", "图片转换或压缩失败"

        image_bytes = image_bytes_io.getvalue()

        files = {
            'media': ('image.jpg', image_bytes, 'image/jpeg')
        }
        try:
            response = requests.post(upload_url, files=files, proxies=proxies, timeout=30)
            response.raise_for_status()
            data = response.json()

            if data.get("errcode") == 0:
                log.info(*log_pt('WeCom app temporary image material uploaded successfully, media_id: %(p0)s', data.get('media_id')))
                return data["media_id"], ""
            else:
                return "", f"临时图片素材上传失败: {data.get('errmsg', '未知错误')}"
        except Exception as e:
            log.error(*log_nt('WeCom app temporary image material upload request exception'), exc_info=True)
            return "", f"临时图片素材上传异常: {str(e)}"

    def _upload_image_permanent(
        self,
        access_token: str,
        image: MatLike,
        proxies: Optional[dict[str, str]]
    ) -> Tuple[str, str]:
        """
        Upload an image to WeChat Work and get a permanent URL.
        Documentation URL: https://qyapi.weixin.qq.com/cgi-bin/media/uploadimg?access_token=ACCESS_TOKEN
        """
        upload_url = f"{self._BASE_API_URL}/cgi-bin/media/uploadimg?access_token={access_token}"

        # 5B ~ 2MB
        TARGET_SIZE = 2 * 1024 * 1024
        image_bytes_io = self.image_to_bytes(image, max_bytes=TARGET_SIZE)

        if image_bytes_io is None:
            return "", "图片转换或压缩失败"

        image_bytes = image_bytes_io.getvalue()

        files = {
            'media': ('image.jpg', image_bytes, 'image/jpeg') # filename, content, content-type
        }
        try:
            response = requests.post(upload_url, files=files, proxies=proxies, timeout=30)
            response.raise_for_status()
            data = response.json()

            if data.get("errcode") == 0:
                permanent_url = data["url"]
                log.info(*log_pt('WeCom app image uploaded successfully, permanent URL obtained: %(p0)s', permanent_url))
                return permanent_url, ""
            else:
                return "", f"图片上传失败: {data.get('errmsg', '未知错误')}"
        except Exception as e:
            log.error(*log_nt('WeCom app image upload request exception'), exc_info=True)
            return "", f"图片上传异常: {str(e)}"

    def _send_message_api(
        self,
        access_token: str,
        message_payload: dict,
        proxies: Optional[dict[str, str]]
    ) -> Tuple[bool, str]:
        """Encapsulates the WeChat Work send message API call."""
        send_url = f"{self._BASE_API_URL}/cgi-bin/message/send?access_token={access_token}"
        headers = {"Content-Type": "application/json; charset=utf-8"}

        try:
            response = requests.post(
                send_url,
                data=json.dumps(message_payload).encode("utf-8"),
                headers=headers,
                proxies=proxies,
                timeout=15,
            )
            response.raise_for_status()
            result = response.json()

            if result.get("errcode") == 0:
                return True, "推送成功"
            else:
                return False, f"推送失败: {result.get('errmsg', '未知错误')}"
        except Exception as e:
            log.error(*log_nt('WeCom app message send request exception'), exc_info=True)
            return False, f"消息发送异常: {str(e)}"

    def push(
        self,
        config: dict[str, str],
        title: str,
        content: str,
        image: MatLike | None = None,
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push a message to the WeChat Work application

        Args:
            config: Configuration dictionary containing CORP_ID, CORP_SECRET, AGENT_ID, TO_USER
            title: Message title
            content: Message content
            image: Image data (optional, will be used as the cover image of the rich media message and its URL appended to the end of content)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether successful and error message
        """
        ok, msg = self.validate_config(config)
        if not ok:
            log.error(*log_pt('WeCom app validation failed: %(p0)s', msg))
            return False, msg

        corpid = config.get('CORP_ID', '')
        corpsecret = config.get('CORP_SECRET', '')
        agentid = config.get('AGENT_ID', '')
        touser = config.get('TO_USER', '@all')

        proxies = self.get_proxy(proxy_url)

        # 1.  Access Token
        access_token, token_err = self._get_access_token(corpid, corpsecret, proxies)
        if not access_token:
            log.error(*log_pt('WeCom app push failed: %(p0)s', token_err))
            return False, f"企业微信应用推送失败：{token_err}"

        # 2. ：，URLmedia_id
        permanent_image_url = ""       # contentimg
        effective_thumb_media_id = ""  # mpnewsthumb_media_id
        img_tag_context = ""           # img

        if image is not None:
            # URL，content
            temp_permanent_image_url, permanent_upload_err = self._upload_image_permanent(access_token, image, proxies)
            if temp_permanent_image_url:
                permanent_image_url = temp_permanent_image_url
            else:
                log.warning(*log_pt('WeCom app image upload failed to get permanent URL, cannot insert image in message body. Error: %(p0)s', permanent_upload_err))

            # media_id，mpnews
            temp_uploaded_media_id, upload_media_err = self._upload_image_media(access_token, image, proxies)
            if temp_uploaded_media_id:
                effective_thumb_media_id = temp_uploaded_media_id
            else:
                log.warning(*log_pt('WeCom app image upload failed to get temporary media_id, cannot use as cover image. Error: %(p0)s', upload_media_err))

        # URL，content
        if permanent_image_url:
            img_tag_context = f'<br/>\n<img src="{permanent_image_url}">'

        # 3. ： effective_thumb_media_id
        message_payload: dict
        if effective_thumb_media_id: # media_id，
            # (mpnews)
            # : mpnews  `content`  HTML ， <br/>
            message_payload = {
                "touser": touser,
                "msgtype": "mpnews",
                "agentid": int(agentid), # AgentId  int
                "mpnews": {
                    "articles": [
                        {
                            "title": title,
                            "thumb_media_id": effective_thumb_media_id,
                            "author": "OneDragon", # See code.
                            "content_source_url": "",  # ，
                            "content": content.replace("\n", "<br/>\n") + img_tag_context,  # HTML
                            "digest": content, # ， HTML
                        }
                    ]
                },
                "safe": "0", # ，1 ，0
            }
        else:
            # See code.
            message_payload = {
                "touser": touser,
                "msgtype": "text",
                "agentid": int(agentid), # AgentId  int
                "text": {"content": f"{title}\n{content}"},
                "safe": "0",
            }

        # 4.
        send_ok, send_msg = self._send_message_api(access_token, message_payload, proxies)

        # ，（）
        if not send_ok and effective_thumb_media_id:
            log.warning(*log_pt('WeCom app news message sending failed: %(p0)s, trying to send plain text message.', send_msg))
            text_fallback_payload = {
                "touser": touser,
                "msgtype": "text",
                "agentid": int(agentid),
                "text": {"content": f"{title}\n{content}"},
                "safe": "0",
            }
            text_fallback_ok, text_fallback_msg = self._send_message_api(
                access_token, text_fallback_payload, proxies
            )
            if text_fallback_ok:
                log.info(*log_nt('WeCom app news message failed, fell back to text message successfully'))
                return True, "图文消息失败，已回退至文本消息推送成功"
            else:
                log.error(*log_pt('WeCom app both news and text messages failed: %(p0)s; text fallback failed: %(p1)s', send_msg, text_fallback_msg))
                return False, f"图文消息和文本消息均失败: {send_msg}; 文本回退失败: {text_fallback_msg}"

        return send_ok, send_msg

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate WeChat Work application configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed and error message
        """
        corpid = config.get('CORP_ID', '')
        corpsecret = config.get('CORP_SECRET', '')
        agentid = config.get('AGENT_ID', '')

        if not corpid.strip():
            return False, "企业 ID 不能为空"
        if not corpsecret.strip():
            return False, "应用 Secret 不能为空"
        if not agentid.strip():
            return False, "应用 AgentId 不能为空"
        # AgentId
        try:
            int(agentid)
        except ValueError:
            return False, "应用 AgentId 必须是有效的数字"

        return True, "配置验证通过"
