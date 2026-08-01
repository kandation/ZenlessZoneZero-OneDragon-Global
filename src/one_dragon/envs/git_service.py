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
    """Git"""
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
        Ignore user's system-level and global git configuration by setting the config search path to an empty string.
        This prevents the user's global configuration (such as http.proxy, user.name, SSL certificate path, etc.) from affecting the program's git operations.
        Also ignore any residual invalid SSL certificate configuration, allowing libgit2 to use the system's default certificate verification mechanism to avoid SSL certificate issues.
        """
        settings.search_path[ConfigLevel.PROGRAMDATA] = ''  # (C:\ProgramData\Git\config)
        settings.search_path[ConfigLevel.SYSTEM] = ''       # ( C:\Program Files\Git\mingw64\etc\gitconfig)
        settings.search_path[ConfigLevel.GLOBAL] = ''       # (%USERPROFILE%\.gitconfig)
        settings.search_path[ConfigLevel.XDG] = ''          # XDG  (%USERPROFILE%\.config\git\config)
        settings.owner_validation = False                   # See code.

    def _open_repo(self, refresh: bool = False) -> Repository:
        """Open repository (with cache)"""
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
        """
        Returns:
            Remote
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
        """Get repository URL."""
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
        """Get proxy address."""
        if not self.env_config.is_personal_proxy:
            return None

        proxy = self.env_config.personal_proxy.strip()
        if not proxy:
            return None

        if proxy.startswith(('http://', 'https://', 'socks5://')):
            return proxy

        return f'http://{proxy}'

    def _fetch_remote(self) -> bool:
        """
        Fetch remote code

        Determine fetch depth based on whether a local branch with the same name exists and has content:
        - If the branch does not exist locally or is empty, use depth 1 (fetch latest 1 commit)
        - If the branch exists locally and has commit history, use depth 0 (incremental fetch)

        Returns:
            Whether successful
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
        """
        Hard reset repository to specified commit
        Discards all modifications in working directory and staging area

        Args:
            target_id: Target commit ID, supports the following formats:
                - OID object: pygit2.Oid instance
                - Commit hash: full or short format commit hash (e.g. 'abc123' or 'abc123def456...')
                - Reference name: branch name, tag name, etc. (e.g. 'main', 'v1.0.0')
                - Relative reference: HEAD~1, HEAD^, origin/main, etc.

        Returns:
            Whether successful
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
        """
        HEADID

        Returns:
            (ID, ID, ) - IDNone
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
        """
        Returns:
            (, )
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
        """
        Get commit walker

        Args:
            sort_mode: Sort mode

        Returns:
            Commit walker, returns None on failure
        """
        try:
            repo = self._open_repo()
            head_target = repo.head.target
            return repo.walk(head_target, sort_mode)
        except Exception:
            log.error(*log_nt('Failed to get commit iterator'), exc_info=True)
            return None

    def _get_file_at_commit(self, commit_oid: Oid, file_path: str) -> bytes | None:
        """
        Get content of a file at a specified commit

        Args:
            commit_oid: Commit OID
            file_path: File path relative to repository root (e.g. 'deploy/module_manifest.py')

        Returns:
            Bytes of file content, returns None if file does not exist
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
        """
        Check if module manifest is compatible with current runtime environment

        Local manifest is read from .runtime/module_manifest.py (written at packaging),
        remote manifest path is obtained from the 'manifest_path' field of the target commit's project.yml.
        Only performs check in frozen environment (after PyInstaller packaging).

        Args:
            target_oid: Target commit OID

        Returns:
            (Whether compatible, hint message)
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
        """
        Read manifest_path from project.yml of the specified commit

        Args:
            commit_oid: Target commit OID

        Returns:
            Repository path of manifest file, returns None on read failure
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
        """
        Check if remote branch's module manifest is compatible with current runtime environment

        Wraps remote OID resolution + manifest comparison, skips check on exception.

        Returns:
            (Whether compatible, hint message)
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
        """
        Switch to specified branch

        Returns:
            Whether successful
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
        """
        Sync remote branch to local

        Args:
            force: Whether to force update (reset local changes)

        Returns:
            (Whether successful, message)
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
        Initialize the local repository and sync the remote target branch.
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
        Switch to the latest target branch and update code.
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
        Check if the local repository exists.
        """
        return discover_repository(self.repo_dir) is not None

    def fetch_latest_code(self, progress_callback: Callable[[float, str], None] | None = None) -> tuple[bool, str]:
        """
        Update to latest code: clone if .git does not exist, otherwise pull and update branch
        """
        if not self.check_repo_exists():
            return self._clone_repository(progress_callback)
        else:
            return self._fetch_and_checkout_latest_branch(progress_callback)

    def get_current_branch(self) -> str | None:
        """
        Get the current branch name.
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
        """HEAD  commit hash"""
        try:
            repo = self._open_repo()
            oid = str(repo.head.target)
            return oid[:8] if short else oid
        except Exception:
            return None

    def is_current_branch_latest(self) -> tuple[bool, str]:
        """
        Whether the current branch is up to date with the remote branch.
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
        Get total number of commits. Returns 0 on failure.
        """
        log.info(gt(Lng.UI_K_71F3BBAB98))
        walker = self._get_commit_walker()
        return sum(1 for _ in walker) if walker else 0

    def fetch_page_commit(self, page_num: int, page_size: int) -> list[GitLog]:
        """
        Get paginated commits

        Args:
            page_num: Page number (starting from 0)
            page_size: Number of items per page

        Returns:
            List of GitLog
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
        remote
        """
        if not self.check_repo_exists():
            return

        try:
            self._ensure_remote()
        except Exception:
            log.error(*log_nt('Failed to update remote repository URL'), exc_info=True)

    def reset_to_commit(self, commit_id: str) -> tuple[bool, str]:
        """
        Rollback to a specific commit, first checks module manifest compatibility

        Returns:
            (Whether successful, hint message)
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
        Get the current code version.
        """
        logs = self.fetch_page_commit(0, 1)
        return logs[0].commit_id if logs else None

    def get_latest_tag(self) -> tuple[str, str]:
        """
        Get latest tags, returns empty string if not found

        Returns:
            (Latest stable version, latest beta version)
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
