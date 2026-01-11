# utils/file_utils.py
"""
Утилиты для работы с файлами
"""

import os
from typing import List

def ensure_dir(path: str) -> str:
    """
    Создает директорию если не существует.
    Возвращает абсолютный путь.
    """
    if not path:
        path = os.getcwd()
    path = os.path.abspath(path)
    os.makedirs(path, exist_ok=True)
    return path

def get_file_extension_filters(file_types: List[str]) -> List[tuple]:
    """
    Создает фильтры для диалога выбора файлов
    """
    filters = []
    for ext in file_types:
        if ext == '.mol':
            filters.append(("MOL files", "*.mol"))
        elif ext == '.mop':
            filters.append(("MOP files", "*.mop"))
        elif ext == '.out':
            filters.append(("OUT files", "*.out"))
    
    filters.append(("All files", "*.*"))
    return filters