import contextlib
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import yaml
from packaging import version
from pygit2 import (
    Blob,
    Oid,
    Remote,
    Repository,
    Walker,
    discover_repository,
    init_repository,
    settings,
)
from pygit2.enums import CheckoutStrategy, ConfigLevel, ResetMode, SortMode

from one_dragon.envs.env_config import EnvConfig, RepositoryTypeEnum
from one_dragon.envs.project_config import ProjectConfig
from one_dragon.utils import os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


@dataclass
class GitLog:
    """Git 提交日志"""
    commit_id: str
    author: str
    commit_time: str
    commit_message: str


class GitService:

    def __init__(self, project_config: ProjectConfig, env_config: EnvConfig, repo_dir: str | None = None):
        self.project_config: ProjectConfig = project_config
        self.env_config: EnvConfig = env_config

        if repo_dir:
            if not Path(repo_dir).is_absolute():
                repo_dir = str(Path(os_utils.get_work_dir()) / repo_dir)
        else:
            repo_dir = os_utils.get_work_dir()
        self.repo_dir: str = repo_dir

        self._repo: Repository | None = None
        self._ensure_config_search_path()

    # ==================  ==================

    @staticmethod
    def _ensure_config_search_path() -> None:
        """
        通过设置配置搜索路径为空字符串，忽略用户的系统级和全局级 git 配置。
        这可以避免用户的全局配置（如 http.proxy、user.name、SSL 证书路径等）影响程序的 git 操作。
        同时忽略用户可能残留的无效 SSL 证书配置，让 libgit2 使用系统默认的证书验证机制，避免 SSL 证书问题。
        """
        settings.search_path[ConfigLevel.PROGRAMDATA] = ''  # (C:\ProgramData\Git\config)
        settings.search_path[ConfigLevel.SYSTEM] = ''       # ( C:\Program Files\Git\mingw64\etc\gitconfig)
        settings.search_path[ConfigLevel.GLOBAL] = ''       # (%USERPROFILE%\.gitconfig)
        settings.search_path[ConfigLevel.XDG] = ''          # XDG  (%USERPROFILE%\.config\git\config)
        settings.owner_validation = False                   # See code.

    def _open_repo(self, refresh: bool = False) -> Repository:
        """打开仓库（带缓存）"""
        if refresh:
            self._repo = None

        if self._repo is None:
            # git
            git_dir = discover_repository(self.repo_dir)
            if not git_dir:
                raise ValueError(f'目录 {self.repo_dir} 不是有效的 Git 仓库')
            self._repo = Repository(git_dir)

        return self._repo

    def _ensure_remote(self) -> Remote:
        """确保远程仓库配置正确

        Returns:
            Remote 对象
        """
        remote_url = self._get_git_repository()
        if not remote_url:
            raise ValueError('未能获取有效的远程仓库地址')

        repo = self._open_repo()
        remote_name = self.env_config.git_remote

        # See code.
        if remote_name in repo.remotes.names():
            remote = repo.remotes[remote_name]

            # URL，
            if remote.url == remote_url:
                return remote

            # URL，
            log.info(*log_pt('Update remote repository URL: %(p0)s -> %(p1)s', remote.url, remote_url))
            repo.remotes.set_url(remote_name, remote_url)
            return repo.remotes[remote_name]

        # ，
        log.info(*log_pt('Create remote repository: %(p0)s -> %(p1)s', remote_name, remote_url))
        repo.remotes.create(remote_name, remote_url)
        return repo.remotes[remote_name]

    def _get_git_repository(self) -> str:
        """获取仓库地址"""
        repo_type = self.env_config.repository_type

        if repo_type == RepositoryTypeEnum.GITHUB.value.value:
            repo = self.project_config.github_https_repository
            if self.env_config.is_gh_proxy:
                return f'{self.env_config.gh_proxy_url}/{repo}'
            return repo

        elif repo_type == RepositoryTypeEnum.GITEE.value.value:
            return self.project_config.gitee_https_repository

        return ''

    def _get_proxy_address(self) -> str | None:
        """获取代理地址"""
        if not self.env_config.is_personal_proxy:
            return None

        proxy = self.env_config.personal_proxy.strip()
        if not proxy:
            return None

        if proxy.startswith(('http://', 'https://', 'socks5://')):
            return proxy

        return f'http://{proxy}'

    def _fetch_remote(self) -> bool:
        """获取远程代码

        根据本地是否存在有内容的同名分支来决定拉取深度：
        - 若本地不存在该分支或分支为空，则使用深度1（拉取最新1条）
        - 若本地已有该分支且有提交历史，则使用深度0（增量拉取）

        Returns:
            是否成功
        """
        log.info(gt(Lng.UI_K_CD33F8B38F))

        try:
            repo = self._open_repo()
            remote = self._ensure_remote()
            branch_name = self.env_config.git_branch
            refspecs = [f'+refs/heads/{branch_name}:refs/remotes/{remote.name}/{branch_name}']
            proxy = self._get_proxy_address()

            # See code.
            depth = 1  # 1
            local_ref = f'refs/heads/{branch_name}'
            if local_ref in repo.references:
                # ，
                branch_target = repo.references[local_ref].target
                if branch_target is not None:
                    # ，
                    depth = 0

            try:
                remote.fetch(refspecs=refspecs, proxy=proxy, depth=depth)
            except KeyError as e:
                # ， depth=1
                if 'object not found' in str(e) and depth == 0:
                    log.warning(*log_pt('Incremental pull failed (%(p0)s), retrying with depth=1', e))
                    remote.fetch(refspecs=refspecs, proxy=proxy, depth=1)
                else:
                    raise

            log.info(gt(Lng.UI_K_21C89D70EE))
            return True
        except Exception:
            log.error(*log_nt('Failed to get remote code'), exc_info=True)
            return False

    def _reset_hard(self, target_id: str | Oid) -> bool:
        """硬重置仓库到指定提交
        会丢弃工作区和暂存区的所有修改

        Args:
            target_id: 目标提交ID，支持以下格式:
                - OID 对象: pygit2.Oid 实例
                - 提交哈希: 完整或短格式的 commit hash (如 'abc123' 或 'abc123def456...')
                - 引用名称: 分支名、标签名等 (如 'main', 'v1.0.0')
                - 相对引用: HEAD~1, HEAD^, origin/main 等

        Returns:
            是否成功
        """
        try:
            repo = self._open_repo()
            # ，OID
            if isinstance(target_id, str):
                obj = repo.revparse_single(target_id)
                target_oid = obj.id
            else:
                target_oid = target_id

            repo.reset(target_oid, ResetMode.HARD)
            return True
        except Exception:
            log.error(*log_pt('Reset to commit %(p0)s failed', target_id), exc_info=True)
            return False

    def _get_local_and_remote_oid(self) -> tuple[str | None, str | None, str]:
        """获取本地HEAD和远程分支的提交ID

        Returns:
            (本地提交ID, 远程提交ID, 错误消息) - 远程提交ID为None时表示失败
        """
        try:
            repo = self._open_repo()
            local_oid = repo.head.target
        except Exception:
            local_oid = None
            msg = gt(Lng.UI_K_8858F55F79)
            log.error(msg, exc_info=True)
            return local_oid, None, msg

        # See code.
        remote_branch_name = f'{self.env_config.git_remote}/{self.env_config.git_branch}'
        remote_ref = f'refs/remotes/{remote_branch_name}'
        if remote_ref not in repo.references:
            msg = f'{gt(Lng.UI_K_37FC3B4F8E)}: {remote_branch_name}'
            log.error(msg)
            return local_oid, None, msg

        try:
            remote_oid = repo.references[remote_ref].target
        except Exception:
            msg = gt(Lng.UI_K_C428AB1802)
            log.error(msg, exc_info=True)
            return local_oid, None, msg

        return local_oid, remote_oid, ''

    def _validate_working_directory(self) -> tuple[bool, str]:
        """验证工作区状态

        Returns:
            (是否可以继续, 错误消息)
        """
        log.info(gt(Lng.UI_K_A6BD840A81))
        try:
            repo = self._open_repo()
            is_clean = len(repo.status()) == 0
        except Exception:
            log.error(*log_nt('Failed to detect if current code has changes'), exc_info=True)
            return False, gt(Lng.UI_K_82527044D4)

        if not is_clean and not self.env_config.force_update:
            return False, gt(Lng.UI_K_C02DAB08D4)

        return True, ''

    def _get_commit_walker(self, sort_mode: SortMode = SortMode.TOPOLOGICAL) -> Walker | None:
        """获取commit遍历器

        Args:
            sort_mode: 排序模式

        Returns:
            commit遍历器，失败时返回None
        """
        try:
            repo = self._open_repo()
            head_target = repo.head.target
            return repo.walk(head_target, sort_mode)
        except Exception:
            log.error(*log_nt('Failed to get commit iterator'), exc_info=True)
            return None

    def _get_file_at_commit(self, commit_oid: Oid, file_path: str) -> bytes | None:
        """获取指定 commit 中某文件的内容

        Args:
            commit_oid: 提交 OID
            file_path: 相对于仓库根目录的文件路径（如 'deploy/module_manifest.py'）

        Returns:
            文件内容的字节，文件不存在时返回 None
        """
        try:
            repo = self._open_repo()
            obj = repo.revparse_single(f'{commit_oid}:{file_path}')
            if isinstance(obj, Blob):
                return obj.data
            return None
        except (KeyError, ValueError):
            return None

    # ==================  ==================

    def _check_manifest_compatible(self, target_oid: Oid) -> tuple[bool, str]:
        """检查模块清单是否与当前运行环境兼容

        本地清单从 .runtime/module_manifest.py 读取（打包时写入），
        远程清单路径从目标 commit 的 project.yml 的 manifest_path 字段获取。
        仅在 frozen 环境（PyInstaller 打包后）下执行检查。

        Args:
            target_oid: 目标提交 OID

        Returns:
            (是否兼容, 提示消息)
        """
        if not getattr(sys, 'frozen', False):
            return True, ''

        # manifest（ .runtime/ ）
        runtime_dir = Path(getattr(sys, '_MEIPASS', ''))
        local_manifest_path = runtime_dir / 'module_manifest.py'
        if not local_manifest_path.is_file():
            return True, ''

        try:
            local_manifest = local_manifest_path.read_bytes()
        except Exception:
            log.warning(*log_nt('Failed to read local module manifest, skipping check'), exc_info=True)
            return True, ''

        # commit  project.yml
        manifest_git_path = self._get_manifest_path_from_commit(target_oid)
        if not manifest_git_path:
            return True, ''

        # commit  manifest
        remote_manifest = self._get_file_at_commit(target_oid, manifest_git_path)
        if remote_manifest is None:
            return True, ''

        if local_manifest == remote_manifest:
            return True, ''

        msg = gt(Lng.UI_K_E9BE1E5EE6)
        log.warning(*log_pt('Module list changed, blocking code update. Target: %(p0)s', str(target_oid)[:7]))
        return False, msg

    def _get_manifest_path_from_commit(self, commit_oid: Oid) -> str | None:
        """从指定 commit 的 project.yml 中读取 manifest_path

        Args:
            commit_oid: 目标提交 OID

        Returns:
            清单文件的仓库路径，读取失败时返回 None
        """
        raw = self._get_file_at_commit(commit_oid, 'config/project.yml')
        if raw is None:
            return None
        try:
            data = yaml.safe_load(raw)
            path = data.get('manifest_path') if isinstance(data, dict) else None
            return path if isinstance(path, str) and path else None
        except Exception:
            return None

    def _check_remote_manifest_compatible(self) -> tuple[bool, str]:
        """检查远程分支的模块清单是否与当前运行环境兼容

        封装远程 OID 解析 + 清单比对，异常时跳过检查。

        Returns:
            (是否兼容, 提示消息)
        """
        remote_ref = f'refs/remotes/{self.env_config.git_remote}/{self.env_config.git_branch}'
        try:
            repo = self._open_repo()
            if remote_ref not in repo.references:
                return True, ''
            remote_oid = repo.references[remote_ref].target
            return self._check_manifest_compatible(remote_oid)
        except Exception:
            log.warning(*log_nt('Error checking module list, skip check'), exc_info=True)
            return True, ''

    def _checkout_branch(self) -> bool:
        """切换到指定分支

        Returns:
            是否成功
        """
        try:
            repo = self._open_repo()
        except Exception:
            log.error(*log_nt('Failed to open local repository'), exc_info=True)
            return False

        remote_name = self.env_config.git_remote
        branch_name = self.env_config.git_branch
        remote_branch_name = f'{remote_name}/{branch_name}'
        local_ref = f'refs/heads/{branch_name}'
        remote_ref = f'refs/remotes/{remote_branch_name}'

        # See code.
        if local_ref not in repo.references:
            # See code.
            if remote_ref in repo.references:
                try:
                    remote_commit = repo.get(repo.references[remote_ref].target)
                    repo.create_branch(branch_name, remote_commit)
                    log.debug(*log_pt('Created local branch from remote branch: %(p0)s', branch_name))
                except Exception:
                    log.error(*log_pt('Create local branch %(p0)s failed', branch_name), exc_info=True)
                    return False
            else:
                log.error(*log_pt('Branch %(p0)s does not exist locally or remotely', branch_name))
                return False

        # See code.
        try:
            repo.checkout(local_ref, strategy=CheckoutStrategy.FORCE)
            repo.set_head(local_ref)
            log.info(*log_pt('Successfully switched to branch %(p0)s', branch_name))
            return True
        except Exception:
            log.error(*log_pt('Switch to branch %(p0)s failed', branch_name), exc_info=True)
            return False

    def _sync_with_remote(self, force: bool) -> tuple[bool, str]:
        """同步远程分支到本地

        Args:
            force: 是否强制更新（重置本地修改）

        Returns:
            (是否成功, 消息)
        """
        # ID
        local_oid, remote_oid, msg = self._get_local_and_remote_oid()
        if remote_oid is None:
            return False, msg

        # HEAD ，
        if local_oid is None:
            if force:
                if self._reset_hard(remote_oid):
                    msg = gt(Lng.UI_K_ED4A903AD9)
                    log.debug(*log_pt('Reset to remote commit succeeded: %(p0)s', str(remote_oid)[:7]))
                    return True, msg

                msg = gt(Lng.UI_K_C459208240)
                log.error(*log_pt('%(p0)s: %(p1)s', msg, str(remote_oid)[:7]))
                return False, msg

            msg = gt(Lng.UI_K_8B86E9CC16)
            log.error(msg)
            return False, msg

        # See code.
        if local_oid == remote_oid:
            log.info(*log_pt('Local code is up to date: %(p0)s', str(local_oid)[:7]))
            return True, gt(Lng.UI_K_6F79D31A94)  # See code.
        can_fast_forward = False
        with contextlib.suppress(Exception):
            repo = self._open_repo()
            can_fast_forward = repo.descendant_of(remote_oid, local_oid) and len(repo.status()) == 0

        # See code.
        if can_fast_forward:
            if self._reset_hard(remote_oid):
                msg = gt(Lng.UI_K_ED4A903AD9)
                log.debug(*log_pt('Fast forward update success: %(p0)s -> %(p1)s', str(local_oid)[:7], str(remote_oid)[:7]))
                return True, msg

            msg = gt(Lng.UI_K_8FAD07CDA8)
            log.error(*log_pt('%(p0)s: %(p1)s -> %(p2)s', msg, str(local_oid)[:7], str(remote_oid)[:7]))
            return False, msg

        # See code.
        if force:
            if self._reset_hard(remote_oid):
                msg = gt(Lng.UI_K_ED4A903AD9)
                log.debug(*log_pt('Force update succeeded: %(p0)s -> %(p1)s', str(local_oid)[:7], str(remote_oid)[:7]))
                return True, msg

            msg = gt(Lng.UI_K_850257C5FA)
            log.error(*log_pt('%(p0)s: %(p1)s -> %(p2)s', msg, str(local_oid)[:7], str(remote_oid)[:7]))
            return False, msg

        # See code.
        msg = gt(Lng.UI_K_29F279588C)
        log.error(*log_pt('%(p0)s: %(p1)s -> %(p2)s', msg, str(local_oid)[:7], str(remote_oid)[:7]))
        return False, msg

    def _clone_repository(self, progress_callback: Callable[[float, str], None] | None = None) -> tuple[bool, str]:
        """
        初始化本地仓库并同步远程目标分支
        """
        # See code.
        if progress_callback:
            progress_callback(1/5, gt(Lng.UI_K_3556718EBE))

        try:
            init_repository(self.repo_dir)
        except Exception:
            msg = gt(Lng.UI_K_A4B23BEFB9)
            log.error(msg, exc_info=True)
            return False, msg

        # See code.
        if progress_callback:
            progress_callback(2/5, gt(Lng.UI_K_CD33F8B38F))

        if not self._fetch_remote():
            return False, gt(Lng.UI_K_E1FA469C62)  # See code.
        if progress_callback:
            progress_callback(3/5, gt(Lng.UI_K_6E79A577B0))

        if not self._checkout_branch():
            return False, gt(Lng.UI_K_90CDD3EFDC)  # See code.
        if progress_callback:
            progress_callback(4/5, gt(Lng.UI_K_6C00EFED06))

        success, message = self._sync_with_remote(force=True)
        if not success:
            return False, message

        if progress_callback:
            progress_callback(5/5, gt(Lng.UI_K_696F703B14))

        return True, gt(Lng.UI_K_696F703B14)

    def _fetch_and_checkout_latest_branch(self, progress_callback: Callable[[float, str], None] | None = None) -> tuple[bool, str]:
        """
        切换到最新的目标分支并更新代码
        """
        log.info(gt(Lng.UI_K_0CC9FB9151))  # See code.
        if progress_callback:
            progress_callback(1/6, gt(Lng.UI_K_CD33F8B38F))

        if not self._fetch_remote():
            return False, gt(Lng.UI_K_E1FA469C62)  # （ frozen ）
        if progress_callback:
            progress_callback(2/6, gt(Lng.UI_K_9EE59EFBC1))

        compatible, msg = self._check_remote_manifest_compatible()
        if not compatible:
            return False, msg

        # See code.
        if progress_callback:
            progress_callback(3/6, gt(Lng.UI_K_5253B3734F))

        success, message = self._validate_working_directory()
        if not success:
            return False, message

        # See code.
        if progress_callback:
            progress_callback(4/6, gt(Lng.UI_K_6E79A577B0))

        if not self._checkout_branch():
            return False, gt(Lng.UI_K_90CDD3EFDC)  # See code.
        if progress_callback:
            progress_callback(5/6, gt(Lng.UI_K_EAC29371F9))

        success, message = self._sync_with_remote(self.env_config.force_update)
        if not success:
            return False, message

        if progress_callback:
            progress_callback(6/6, message)

        return True, message

    # ==================  API ==================

    def check_repo_exists(self) -> bool:
        """
        检查本地仓库是否存在
        """
        return discover_repository(self.repo_dir) is not None

    def fetch_latest_code(self, progress_callback: Callable[[float, str], None] | None = None) -> tuple[bool, str]:
        """
        更新最新的代码：不存在 .git 则克隆，存在则拉取并更新分支
        """
        if not self.check_repo_exists():
            return self._clone_repository(progress_callback)
        else:
            return self._fetch_and_checkout_latest_branch(progress_callback)

    def get_current_branch(self) -> str | None:
        """
        获取当前分支名称
        """
        log.info(gt(Lng.UI_K_F6F5BD3AA9))
        try:
            repo = self._open_repo()
            head = repo.head
            return head.shorthand if head else None
        except Exception:
            log.error(*log_nt('Failed to get current branch'), exc_info=True)
            return None

    def get_head_commit_id(self, short: bool = False) -> str | None:
        """获取当前 HEAD 的 commit hash"""
        try:
            repo = self._open_repo()
            oid = str(repo.head.target)
            return oid[:8] if short else oid
        except Exception:
            return None

    def is_current_branch_latest(self) -> tuple[bool, str]:
        """
        当前分支是否已经最新 与远程分支一致
        """
        log.info(gt(Lng.UI_K_659C3B45A8))

        if not self._fetch_remote():
            return False, gt(Lng.UI_K_E1FA469C62)  # ID
        local_oid, remote_oid, msg = self._get_local_and_remote_oid()
        if local_oid is None or remote_oid is None:
            log.error(msg)
            return False, msg

        # See code.
        if local_oid == remote_oid:
            return True, ''

        return False, gt(Lng.UI_K_ACD8269403)

    def fetch_total_commit(self) -> int:
        """
        获取commit的总数。获取失败时返回0
        """
        log.info(gt(Lng.UI_K_71F3BBAB98))
        walker = self._get_commit_walker()
        return sum(1 for _ in walker) if walker else 0

    def fetch_page_commit(self, page_num: int, page_size: int) -> list[GitLog]:
        """获取分页commit

        Args:
            page_num: 页码（从0开始）
            page_size: 每页数量

        Returns:
            GitLog列表
        """
        log.info(*log_pt('%(p0)s page %(p1)s', gt(Lng.UI_K_3EF92382B2), page_num + 1))
        walker = self._get_commit_walker()
        if not walker:
            return []

        logs: list[GitLog] = []
        for idx, commit in enumerate(walker):
            if idx < page_num * page_size:
                continue
            if len(logs) >= page_size:
                break

            short_id = str(commit.id)[:7]
            author = commit.author.name if commit.author and commit.author.name else ''
            commit_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(commit.commit_time))
            message = commit.message.splitlines()[0] if commit.message else ''

            logs.append(GitLog(short_id, author, commit_time, message))

        return logs

    def update_remote(self) -> None:
        """
        更新remote
        """
        if not self.check_repo_exists():
            return

        try:
            self._ensure_remote()
        except Exception:
            log.error(*log_nt('Failed to update remote repository URL'), exc_info=True)

    def reset_to_commit(self, commit_id: str) -> tuple[bool, str]:
        """
        回滚到特定commit，会先检查模块清单兼容性

        Returns:
            (是否成功, 提示消息)
        """
        try:
            repo = self._open_repo()
            obj = repo.revparse_single(commit_id)
            target_oid = obj.id
        except Exception:
            log.error(*log_pt('Failed to parse submission ID: %(p0)s', commit_id), exc_info=True)
            return False, gt(Lng.UI_K_4CEBC856A0)

        compatible, msg = self._check_manifest_compatible(target_oid)
        if not compatible:
            return False, msg

        if self._reset_hard(target_oid):
            return True, ''
        return False, gt(Lng.UI_K_22D7B7389C)

    def get_current_version(self) -> str | None:
        """
        获取当前代码版本
        """
        logs = self.fetch_page_commit(0, 1)
        return logs[0].commit_id if logs else None

    def get_latest_tag(self) -> tuple[str, str]:
        """获取最新tag，未找到时返回空字符串

        Returns:
            (最新稳定版, 最新测试版)
        """
        # ，
        if not self.check_repo_exists():
            return '', ''

        try:
            remote = self._ensure_remote()
            heads = remote.list_heads(proxy=self._get_proxy_address())
        except Exception:
            log.error(*log_nt('Failed to get latest tag'), exc_info=True)
            return '', ''

        # Version
        tags: dict[str, version.Version] = {}
        for h in heads:
            if h.name.startswith("refs/tags/"):
                tag = h.name[len("refs/tags/"):]
                # See code.
                with contextlib.suppress(version.InvalidVersion):
                    parsed = version.parse(tag)
                    tags[tag] = parsed

        # Version
        versions = sorted(tags.items(), key=lambda x: x[1], reverse=True)

        # See code.
        latest_stable = ''
        latest_beta = ''

        for tag, ver in versions:
            if ver.is_prerelease:
                if not latest_beta:
                    latest_beta = tag
            else:
                if not latest_stable:
                    latest_stable = tag
                    break

        return latest_stable, latest_beta


def __fetch_latest_code():
    project_config = ProjectConfig()
    env_config = EnvConfig()
    git_service = GitService(project_config, env_config)
    return git_service.fetch_latest_code(progress_callback=None)

if __name__ == '__main__':
    __fetch_latest_code()
