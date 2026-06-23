import zipfile
from pathlib import Path


def find_src_dir(file_path: Path | str) -> Path | None:
    """
    Find the last 'src' directory in a file path

    Reverse search the path for the last directory named 'src', return the full path of that directory.

    Args:
        file_path: File or directory path

    Returns:
        Path | None: src directory path (including src itself), returns None if not found
    """
    parts = Path(file_path).parts
    try:
        src_index = len(parts) - parts[::-1].index('src') - 1
        return Path(*parts[:src_index + 1])
    except ValueError:
        return None


def unzip_file(zip_file_path: str, unzip_dir_path: str) -> bool:
    """
    Unzip an archive
    :param zip_file_path: Path of the archive file.
    :param unzip_dir_path: Folder for extraction
    :return: Whether extraction was successful
    """
    try:
        with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
            zip_ref.extractall(unzip_dir_path)
        return True
    except Exception:
        return False
