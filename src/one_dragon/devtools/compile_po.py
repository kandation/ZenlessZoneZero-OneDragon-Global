import os

import polib

from one_dragon.utils import os_utils


def compile_lang(model: str, lang: str):
    """
    mo
    :param model:  
    :param lang:  cn
    :return: None
    """
    base_dir = os_utils.get_path_under_work_dir('assets', 'text')
    po_file_path = os.path.join(base_dir, model, '%s.po' % lang)

    output_dir = os_utils.get_path_under_work_dir('assets', 'text', 'output', lang, 'LC_MESSAGES')
    mo_file_path = os.path.join(output_dir, '%s.mo' % model)

    po = polib.pofile(po_file_path)
    po.save_as_mofile(mo_file_path)


def compile_po_files():
    """
    pomo
    :return:
    """
    base_dir = os_utils.get_path_under_work_dir('assets', 'text')
    for model in ['game', 'ocr', 'ui', 'log']:
        for lang in ['zh', 'en', 'th']:
            po_file_path = os.path.join(base_dir, model, '%s.po' % lang)
            if not os.path.exists(po_file_path):
                continue
            compile_lang(model, lang)


if __name__ == '__main__':
    compile_po_files()
