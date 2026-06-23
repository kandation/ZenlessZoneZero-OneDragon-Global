import os
import time
import urllib.request
import zipfile

import onnxruntime as ort

from one_dragon.utils import gpu_executor
from one_dragon.yolo.log_utils import log
from one_dragon.utils.log_i18n import log_nt, log_pt

_GH_PROXY_URL = 'https://ghfast.top'


class OnnxModelLoader:

    def __init__(self,
                 model_name: str,
                 model_download_url: str,
                 model_parent_dir_path: str = os.path.abspath(__file__),  # See code.
                 gh_proxy: bool = True,
                 gh_proxy_url: str = _GH_PROXY_URL,
                 personal_proxy: str | None = '',
                 gpu: bool = False,
                 backup_model_name: str | None = None,
                 ):
        self.model_name: str = model_name
        self.backup_model_name: str = backup_model_name  # See code.
        self.model_download_url: str = model_download_url  # See code.
        self.model_parent_dir_path: str = model_parent_dir_path
        self.model_dir_path = os.path.join(self.model_parent_dir_path, self.model_name)
        self.gh_proxy: bool = gh_proxy
        self.gh_proxy_url: str = gh_proxy_url
        self.personal_proxy: str | None = personal_proxy
        self.gpu: bool = gpu  # GPU

        # See code.
        self.session: ort.InferenceSession = None
        self.input_names: list[str] = []
        self.onnx_input_width: int = 0
        self.onnx_input_height: int = 0
        self.output_names: list[str] = []

        if not self.check_and_download_model():  # ok
            log.error(*log_pt('Model %(p0)s download failed, try changing proxy to download', self.model_name))
            log.info(*log_pt('Attempting to use alternative model %(p0)s', self.backup_model_name))
            self.model_name = self.backup_model_name
            self.model_dir_path = os.path.join(self.model_parent_dir_path, self.model_name)

        self.load_model()

    def check_and_download_model(self) -> bool:
        """
        Check if the model is already downloaded. If the directory does not exist or files are missing, download.
        :return: Return the model directory.
        """
        if not self.check_model_exists():
            download = self.download_model()
            if not download:
                return False
        return True

    def check_model_exists(self) -> bool:
        """
        Check if the model is already downloaded. Only checks for onnx file existence; other auxiliary files are handled by subclasses.
        :return:
        """
        onnx_path = os.path.join(self.model_dir_path, 'model.onnx')

        return os.path.exists(self.model_dir_path) and os.path.exists(onnx_path)

    def download_model(self) -> bool:
        """
        Download the model.
        :return: Whether the model was successfully downloaded.
        """
        if not os.path.exists(self.model_dir_path):
            os.mkdir(self.model_dir_path)

        download_url = f'{self.model_download_url}/{self.model_name}.zip'
        if self.personal_proxy is not None and len(self.personal_proxy) > 0:
            os.environ['http_proxy'] = self.personal_proxy
            os.environ['https_proxy'] = self.personal_proxy
        elif self.gh_proxy:
            download_url = f'{self.gh_proxy_url}/{self.model_download_url}/{self.model_name}.zip'
        log.info(*log_nt('Start downloading %(p0)s %(p1)s', p0=self.model_name, p1=download_url))
        zip_file_path = os.path.join(self.model_dir_path, f'{self.model_name}.zip')
        last_log_time = time.time()

        def log_download_progress(block_num, block_size, total_size):
            nonlocal last_log_time
            if time.time() - last_log_time < 1:
                return
            last_log_time = time.time()
            downloaded = block_num * block_size / 1024.0 / 1024.0
            total_size_mb = total_size / 1024.0 / 1024.0
            progress = downloaded / total_size_mb * 100
            log.info(*log_pt('Downloading %(p0)s: %(p1)s/%(p2)s MB (%(p3)s%)', self.model_name, downloaded, total_size_mb, progress))

        try:
            _, _ = urllib.request.urlretrieve(download_url, zip_file_path, log_download_progress)
            log.info(*log_nt('Download completed %(p0)s', p0=self.model_name))
            self.unzip_model(zip_file_path)
            return True
        except Exception:
            log.error(*log_nt('Failed to download model (download failure)'), exc_info=True)
            return False

    def unzip_model(self, zip_file_path: str):
        """
        :param zip_file_path: 
        :return:
        """
        log.info(*log_nt('Start unzipping file %(p0)s', p0=zip_file_path))

        if not os.path.exists(self.model_dir_path):
            os.mkdir(self.model_dir_path)

        with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
            zip_ref.extractall(self.model_dir_path)

        log.info(*log_nt('Extracted %(p0)s', p0=zip_file_path))

    def load_model(self) -> None:
        """
        Load the model.
        :return:
        """
        availables = ort.get_available_providers()

        if self.gpu:
            if 'CUDAExecutionProvider' in availables:
                providers = ['CUDAExecutionProvider']
            elif 'DmlExecutionProvider' in availables:
                providers = ['DmlExecutionProvider']
            else:
                providers = ['CPUExecutionProvider']
                log.warning(*log_nt('GPU execution provider not found, falling back to CPU'))
        else:
            providers = ['CPUExecutionProvider']

        onnx_path = os.path.join(self.model_dir_path, 'model.onnx')
        log.info(*log_nt('Load model %(p0)s', p0=onnx_path))

        session_options = ort.SessionOptions()
        if "DmlExecutionProvider" in providers:
            session_options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            session_options.enable_mem_pattern = False

        log.info(*log_nt('Creating ONNX Runtime session %(p0)s providers=%(p1)s', p0=onnx_path, p1=providers))
        self.session = gpu_executor.create_onnx_session(
            lambda: ort.InferenceSession(
                onnx_path,
                sess_options=session_options,
                providers=providers,
            ),
            providers=providers,
        )
        log.info(*log_nt('Create ONNX Runtime session completed providers=%(p0)s', p0=self.session.get_providers()))
        self.get_input_details()
        self.get_output_details()

    def run_session(self, output_names: list[str], input_feed: dict):
        return gpu_executor.run_session(self.session, output_names, input_feed=input_feed)

    def get_input_details(self):
        model_inputs = self.session.get_inputs()
        self.input_names = [model_inputs[i].name for i in range(len(model_inputs))]

        shape = model_inputs[0].shape
        self.onnx_input_height = shape[2]
        self.onnx_input_width = shape[3]

    def get_output_details(self):
        model_outputs = self.session.get_outputs()
        self.output_names = [model_outputs[i].name for i in range(len(model_outputs))]
