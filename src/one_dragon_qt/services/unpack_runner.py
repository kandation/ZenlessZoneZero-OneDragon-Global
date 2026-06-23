import contextlib
import hashlib
import json
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QThread, Signal


class UnpackResourceRunner(QThread):
    """Resource unpack thread: read the install manifest, verify files in the installer directory one by one, and move them to the working directory."""

    unpack_done = Signal(bool)        # ，
    log_message = Signal(str)       # See code.
    progress_changed = Signal(int, int)  # (current, total)

    def __init__(self, installer_dir: str, work_dir: str, parent=None) -> None:
        """
        Args:
            installer_dir: Directory where the installer is located (contains install_manifest.json)
            work_dir: Target working directory
        """
        super().__init__(parent)
        self.installer_dir = installer_dir
        self.work_dir = work_dir
        self.is_done: bool = False
        self.is_success: bool = False

    @staticmethod
    def _copy_and_hash(src: Path, dst: Path) -> tuple[int, str]:
        """Stream copy and compute hash, returns (size, sha256)"""
        hasher = hashlib.sha256()
        size = 0
        with src.open('rb') as fsrc, dst.open('wb') as fdst:
            while True:
                buf = fsrc.read(1024 * 1024)  # 1MB chunk
                if not buf:
                    break
                fdst.write(buf)
                hasher.update(buf)
                size += len(buf)
        # （）， copy2
        shutil.copystat(src, dst)
        return size, hasher.hexdigest().upper()

    def _copy_by_manifest_then_cleanup(self, src_root: Path, dst_root: Path) -> bool:
        """
        Copies files from src_root to dst_root according to the install manifest, verifies them, and deletes the source files after verification.

        Process:
        1. Read and parse install_manifest.json
        2. Pre-check disk space (leave 20% margin)
        3. Stream copy files one by one, verify size / sha256
        4. Delete copied source files (skip running installer exe)
        5. Clean up empty directories left after moving
        6. Move the manifest file itself separately
        """
        manifest_path = src_root / 'install_manifest.json'
        if not manifest_path.exists():
            return False

        try:
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        except Exception as e:
            self.log_message.emit(f"读取安装清单失败: {e}")
            return False

        # : {"version": "...", "generated_at": "...", "files": [...]}
        # files ， path / size / sha256
        if not isinstance(manifest, dict) or not isinstance(manifest.get('files'), list):
            self.log_message.emit("安装清单格式不正确")
            return False

        files: list[dict] = manifest['files']
        total = len(files)

        # exe ，
        running_exe: Path | None = None
        try:
            running_exe = Path(sys.executable).resolve()
        except Exception:
            running_exe = None

        # （20%），
        # （ dst_root ）
        total_size = sum(item.get('size', 0) for item in files if isinstance(item, dict))
        _check_path = dst_root
        while not _check_path.exists() and _check_path != _check_path.parent:
            _check_path = _check_path.parent
        try:
            free_space = shutil.disk_usage(_check_path).free
        except Exception:
            free_space = None
        if free_space is not None and free_space < total_size * 1.2:  # 20%
            msg = f"磁盘空间不足: 需要 {total_size/(1024**3):.2f}GB, 可用 {free_space/(1024**3):.2f}GB"
            self.log_message.emit(msg)
            return False

        copied_files: list[tuple[Path, Path, dict]] = []
        for idx, item in enumerate(files, 1):
            if not isinstance(item, dict):
                continue
            rel = item.get('path')
            if not rel or not isinstance(rel, str):
                continue
            rel_norm = rel.replace('\\', '/')
            src_path = (src_root / rel_norm)
            dst_path = (dst_root / rel_norm)

            # ： src_root
            try:
                if not src_path.resolve().is_relative_to(src_root.resolve()):
                    continue
            except Exception:
                continue

            if src_path.is_dir():
                dst_path.mkdir(parents=True, exist_ok=True)
                continue

            if not src_path.exists():
                # （），
                continue

            dst_path.parent.mkdir(parents=True, exist_ok=True)

            self.log_message.emit(rel_norm)
            self.progress_changed.emit(idx, total)

            try:
                actual_size, actual_sha = self._copy_and_hash(src_path, dst_path)
            except Exception as e:
                self.log_message.emit(f"复制文件失败，跳过: {rel} err={e}")
                with contextlib.suppress(Exception):
                    dst_path.unlink(missing_ok=True)
                continue

            expected_size = item.get('size')
            if isinstance(expected_size, int) and expected_size >= 0:
                if actual_size != expected_size:
                    self.log_message.emit(f"文件大小校验失败，跳过: {rel}")
                    with contextlib.suppress(Exception):
                        dst_path.unlink(missing_ok=True)
                    continue

            expected_sha = item.get('sha256')
            if isinstance(expected_sha, str) and expected_sha:
                if actual_sha != expected_sha.upper():
                    self.log_message.emit(f"文件哈希校验失败，跳过: {rel}")
                    with contextlib.suppress(Exception):
                        dst_path.unlink(missing_ok=True)
                    continue

            copied_files.append((src_path, dst_path, item))

        # ：emit (-1, -1)
        self.progress_changed.emit(-1, -1)

        # （ exe）
        for src_path, _, _ in copied_files:
            with contextlib.suppress(Exception):
                if running_exe is not None:
                    try:
                        if src_path.resolve() == running_exe:
                            continue
                    except Exception:
                        if str(src_path).lower() == str(running_exe).lower():
                            continue
                src_path.unlink(missing_ok=True)

        # ：，
        dirs_to_try: set[Path] = set()
        for src_path, _, _ in copied_files:
            parent = src_path.parent
            while True:
                if parent == src_root:
                    break
                # src_root
                try:
                    if not parent.resolve().is_relative_to(src_root.resolve()):
                        break
                except Exception:
                    # resolve ，
                    if not str(parent).lower().startswith(str(src_root).lower()):
                        break

                dirs_to_try.add(parent)
                if parent.parent == parent:
                    break
                parent = parent.parent

        for p in sorted(dirs_to_try, key=lambda x: len(str(x)), reverse=True):
            with contextlib.suppress(Exception):
                p.rmdir()

        # （ sha ），
        manifest_src = src_root / 'install_manifest.json'
        manifest_dst = dst_root / 'install_manifest.json'
        if manifest_src.exists():
            try:
                manifest_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(manifest_src, manifest_dst)
                with contextlib.suppress(Exception):
                    manifest_src.unlink(missing_ok=True)
            except Exception as e:
                self.log_message.emit(f"搬运清单文件失败: {e}")

        return True

    def run(self) -> None:
        """Thread entry: if installer directory is the same as working directory, treat as already in place; otherwise execute manifest moving."""
        src_root = Path(self.installer_dir)
        dst_root = Path(self.work_dir)

        # ，，
        if self._is_same_dir(src_root, dst_root):
            self._finish(True)
            return

        # （ / ），
        if not (src_root / 'install_manifest.json').exists():
            self._finish(True)
            return

        self.log_message.emit("正在读取安装清单...")

        # +，；
        try:
            ok = self._copy_by_manifest_then_cleanup(src_root, dst_root)
            self._finish(ok)
        except Exception as e:
            self.log_message.emit(f"解包资源失败: {e}")
            self._finish(False)

    def _finish(self, success: bool) -> None:
        """Record the result and emit completion signal."""
        self.is_done = True
        self.is_success = success
        self.unpack_done.emit(success)

    @staticmethod
    def _is_same_dir(a: Path, b: Path) -> bool:
        """Check if two paths point to the same directory (by resolving symlinks and relative path differences)."""
        try:
            return a.resolve() == b.resolve()
        except Exception:
            # resolve （）
            return str(a).lower() == str(b).lower()
