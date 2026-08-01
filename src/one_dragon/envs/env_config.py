import os
import urllib.parse
from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.utils import os_utils
from one_dragon.i18n import Lng

DEFAULT_ENV_PATH = os_utils.get_path_under_work_dir('.install')
DEFAULT_UV_DIR_PATH = os.path.join(DEFAULT_ENV_PATH, 'uv')  # uv
DEFAULT_UV_PATH = os.path.join(DEFAULT_UV_DIR_PATH, 'uv.exe')  # uv.exe
DEFAULT_PYTHON_DIR_PATH = os.path.join(DEFAULT_ENV_PATH, 'python')  # python
DEFAULT_WHEELS_DIR_PATH = os.path.join(DEFAULT_ENV_PATH, 'wheels')  # wheels
DEFAULT_VENV_DIR_PATH = os_utils.get_path_under_work_dir('.venv')  # See code.
DEFAULT_VENV_PYTHON_PATH = os.path.join(DEFAULT_VENV_DIR_PATH, 'Scripts', 'python.exe')  # python.exe

GH_PROXY_URL = 'https://ghfast.top'  # See code.


class ProxyTypeEnum(Enum):

    NONE = ConfigItem(Lng.UI_K_D81BB206A8, 'None')
    PERSONAL = ConfigItem(Lng.UI_K_D0F2813620, 'personal')
    GHPROXY = ConfigItem(Lng.UI_K_E9FB7A8C54, 'ghproxy')


class RepositoryTypeEnum(Enum):

    GITHUB = ConfigItem('GitHub')
    GITEE = ConfigItem('Gitee')


class RegionEnum(Enum):

    CHINA_GITEE = ConfigItem(Lng.UI_K_98A4C5FA58, 'china_gitee')
    CHINA_GHPROXY = ConfigItem(Lng.UI_K_87C4375FC1, 'china_ghproxy')
    OVERSEA = ConfigItem(Lng.UI_K_860B874AD7, 'oversea')


class PipSourceEnum(Enum):

    PYPI = ConfigItem(Lng.UI_K_F5C3795BE5, 'https://pypi.org/simple')
    TSING_HUA = ConfigItem(Lng.UI_K_EDB1D57AD7, 'https://pypi.tuna.tsinghua.edu.cn/simple')
    ALIBABA = ConfigItem(Lng.UI_K_71ABFD4122, 'https://mirrors.aliyun.com/pypi/simple')

class GitRemoteEnum(Enum):

    ORIGIN = ConfigItem('origin')
    UPSTREAM = ConfigItem('upstream')


class GitBranchEnum(Enum):

    MAIN = ConfigItem(Lng.UI_K_80B58375AB, 'main', desc='选择后请点击同步最新代码')
    TEST = ConfigItem(Lng.UI_K_A9B8D8F814, 'test', desc='选择后请点击同步最新代码')


class CpythonSourceEnum(Enum):

    GITHUB = ConfigItem('GitHub', 'https://github.com/astral-sh/python-build-standalone/releases/download')
    GITEE = ConfigItem('Gitee', 'https://gitee.com/OneDragon-Anything/python-build-standalone/releases/download')


class EnvSourceEnum(Enum):

    GITHUB = ConfigItem('GitHub', 'https://github.com/OneDragon-Anything/OneDragon-Env/releases/download')
    GITEE = ConfigItem('Gitee', 'https://gitee.com/OneDragon-Anything/OneDragon-Env/releases/download')


class ScreenshotMethodEnum(Enum):

    AUTO = ConfigItem(Lng.UI_K_3AED2C11E9, 'auto')
    PRINT_WINDOW = ConfigItem('Print Window', 'print_window')
    BITBLT = ConfigItem('BitBlt', 'bitblt')
    MSS = ConfigItem('MSS', 'mss')
    PIL = ConfigItem('PIL', 'pil')


class EnvConfig(YamlConfig):

    def __init__(self):
        YamlConfig.__init__(self, module_name='env')

    @property
    def uv_path(self) -> str:
        """
        uv
        """
        return self.get('uv_path', '')

    @uv_path.setter
    def uv_path(self, new_value: str) -> None:
        """
        uv
        """
        self.update('uv_path', new_value)

    @property
    def python_path(self) -> str:
        """
        :return: python
        """
        return self.get('python_path', '')

    @python_path.setter
    def python_path(self, new_value: str) -> None:
        """
        python 
        :param new_value:
        :return:
        """
        self.update('python_path', new_value)
        self.write_env_bat()

    @property
    def pythonw_path(self) -> str:
        """
        :return: pythonw.exe
        """
        return os.path.join(os.path.dirname(self.python_path), 'pythonw.exe')

    @property
    def proxy_type(self) -> str:
        """
        Proxy type
        :return:
        """
        return self.get('proxy_type', ProxyTypeEnum.GHPROXY.value.value)

    @proxy_type.setter
    def proxy_type(self, new_value: str) -> None:
        """
        Update proxy type
        :return:
        """
        self.update('proxy_type', new_value)

    @property
    def is_personal_proxy(self) -> bool:
        return self.proxy_type == ProxyTypeEnum.PERSONAL.value.value

    @property
    def is_gh_proxy(self) -> bool:
        return self.proxy_type == ProxyTypeEnum.GHPROXY.value.value

    @property
    def personal_proxy(self) -> str:
        """
        Proxy type
        :return:
        """
        return self.get('personal_proxy', '')

    @personal_proxy.setter
    def personal_proxy(self, new_value: str) -> None:
        """
        Update proxy type
        :return:
        """
        self.update('personal_proxy', new_value)

    @property
    def repository_type(self) -> str:
        """
        GitHub / Gitee
        :return:
        """
        return self.get('repository_type', RepositoryTypeEnum.GITEE.value.value)

    @repository_type.setter
    def repository_type(self, new_value: str) -> None:
        """
        GitHub / Gitee
        :return:
        """
        self.update('repository_type', new_value)

    @property
    def force_update(self) -> bool:
        """
        Whether code force update discarding existing changes
        :return:
        """
        return self.get('force_update', True)

    @force_update.setter
    def force_update(self, new_value: bool) -> None:
        """
        Whether code force update discarding existing changes
        :return:
        """
        self.update('force_update', new_value)

    @property
    def auto_update_code(self) -> bool:
        """
        Auto update
        :return:
        """
        return self.get('auto_update_code', True)

    @auto_update_code.setter
    def auto_update_code(self, new_value: bool) -> None:
        self.update('auto_update_code', new_value)

    @property
    def cpython_source(self) -> str:
        """
        cpython-build-standalone 
        :return:
        """
        return self.get('cpython_source', CpythonSourceEnum.GITEE.value.value)

    @cpython_source.setter
    def cpython_source(self, new_value: str) -> None:
        """
        cpython-build-standalone 
        :return:
        """
        self.update('cpython_source', new_value)

    @property
    def pip_source(self) -> str:
        """
        pip
        :return:
        """
        return self.get('pip_source', PipSourceEnum.ALIBABA.value.value)

    @pip_source.setter
    def pip_source(self, new_value: str) -> None:
        """
        pip
        :return:
        """
        self.update('pip_source', new_value)

    @property
    def env_source(self) -> str:
        """
        Environment download source
        :return:
        """
        return self.get('env_source', EnvSourceEnum.GITEE.value.value)

    @env_source.setter
    def env_source(self, new_value: str) -> None:
        """
        Environment download source
        :return:
        """
        self.update('env_source', new_value)

    @property
    def pip_trusted_host(self) -> str:
        """
        pip
        :return:
        """
        return urllib.parse.urlparse(self.pip_source).netloc

    @property
    def git_remote(self) -> str:
        """
        Remote
        :return:
        """
        return self.get('git_remote', GitRemoteEnum.ORIGIN.value.value)

    @git_remote.setter
    def git_remote(self, new_value: str) -> None:
        """
        Remote
        :return:
        """
        self.update('git_remote', new_value)

    @property
    def git_branch(self) -> str:
        """
        Branch
        :return:
        """
        return self.get('git_branch', GitBranchEnum.MAIN.value.value)

    @git_branch.setter
    def git_branch(self, new_value: str) -> None:
        """
        Branch
        :return:
        """
        self.update('git_branch', new_value)

    @property
    def custom_git_branch(self) -> bool:
        """
        Branch
        :return:
        """
        return self.get('custom_git_branch', False)

    @custom_git_branch.setter
    def custom_git_branch(self, new_value: bool) -> None:
        """
        Branch
        :return:
        """
        self.update('custom_git_branch', new_value)

    @property
    def gh_proxy_url(self) -> str:
        """
        url
        :return:
        """
        return self.get('gh_proxy_url', GH_PROXY_URL)

    @gh_proxy_url.setter
    def gh_proxy_url(self, new_value: str) -> None:
        """
        url
        :return:
        """
        self.update('gh_proxy_url', new_value)

    @property
    def auto_fetch_gh_proxy_url(self) -> bool:
        """
        url
        :return:
        """
        return self.get('auto_fetch_gh_proxy_url', True)

    @auto_fetch_gh_proxy_url.setter
    def auto_fetch_gh_proxy_url(self, new_value: bool) -> None:
        self.update('auto_fetch_gh_proxy_url', new_value)

    def write_env_bat(self) -> None:
        """
        bat
        :return:
        """
        env_path = os.path.join(os_utils.get_work_dir(), 'env.bat')

        with open(env_path, 'w', encoding='utf-8') as file:
            file.write(f'set "PYTHON={self.pythonw_path}"')

    @property
    def is_debug(self) -> bool:
        """
        Debug mode
        :return:
        """
        return self.get('is_debug', False)

    @is_debug.setter
    def is_debug(self, new_value: bool):
        """
        Update debug mode
        :return:
        """
        self.update('is_debug', new_value)

    @property
    def copy_screenshot(self) -> bool:
        """
        Whether to copy screenshot to clipboard after taking it
        :return:
        """
        return self.get('copy_screenshot', True)

    @copy_screenshot.setter
    def copy_screenshot(self, new_value: bool) -> None:
        """
        Whether to copy screenshot to clipboard after taking it
        :return:
        """
        self.update('copy_screenshot', new_value)

    @property
    def screenshot_method(self) -> str:
        """
        Screenshot method.
        """
        return self.get('screenshot_method', ScreenshotMethodEnum.AUTO.value.value)

    @screenshot_method.setter
    def screenshot_method(self, new_value: str) -> None:
        self.update('screenshot_method', new_value)

    @property
    def key_start_running(self) -> str:
        """
        Key to start, pause, and resume running
        """
        return self.get('key_start_running', 'f9')

    @key_start_running.setter
    def key_start_running(self, new_value: str) -> None:
        """
        Key to start, pause, and resume running
        :return:
        """
        self.update('key_start_running', new_value)

    @property
    def key_stop_running(self) -> str:
        """
        Key to stop running.
        """
        return self.get('key_stop_running', 'f10')

    @key_stop_running.setter
    def key_stop_running(self, new_value: str) -> None:
        """
        Key to stop running
        :return:
        """
        self.update('key_stop_running', new_value)

    @property
    def key_screenshot(self) -> str:
        """
        Screenshot key.
        """
        return self.get('key_screenshot', 'f11')

    @key_screenshot.setter
    def key_screenshot(self, new_value: str) -> None:
        """
        Key for screenshot
        :return:
        """
        self.update('key_screenshot', new_value)

    @property
    def key_debug(self) -> str:
        """
        Debug key.
        """
        return self.get('key_debug', 'f12')

    @key_debug.setter
    def key_debug(self, new_value: str) -> None:
        """
        Debug key
        :return:
        """
        self.update('key_debug', new_value)

    @property
    def is_first_run(self) -> bool:
        """
        Whether it is the first run.
        """
        return self.get('is_first_run', True)

    @is_first_run.setter
    def is_first_run(self, new_value: bool) -> None:
        """
        Whether it is the first run.
        """
        self.update('is_first_run', new_value)

    def init_system_proxy(self):
        """
        Initialize system proxy settings.
        """
        if self.is_personal_proxy:
            os.environ['HTTP_PROXY'] = self.personal_proxy
            os.environ['HTTPS_PROXY'] = self.personal_proxy
        else:
            os.environ['HTTP_PROXY'] = ""
            os.environ['HTTPS_PROXY'] = ""
