# gui/tabs/base_tab.py
"""
Базовый класс для всех вкладок приложения
Содержит общие методы и стили
"""

import tkinter as tk
from tkinter import ttk

class BaseTab:
    """Базовый класс для вкладок приложения"""
    
    # Общие стили и константы
    TITLE_FONT = ("Arial", 13, "bold")
    LABEL_FONT = ("Arial", 10)
    SMALL_PADX = 6
    SMALL_PADY = 4
    
    def __init__(self, parent, shared_data):
        self.parent = parent
        self.shared_data = shared_data
        self.frame = ttk.Frame(parent)
        self._setup_tab()
    
    def _setup_tab(self):
        """Настройка вкладки - должен быть реализован в дочерних классах"""
        raise NotImplementedError("Дочерние классы должны реализовать этот метод")
    
    def gui_log(self, text_widget, message):
        """Вставка сообщения в текстовый лог"""
        text_widget.insert("end", message + "\n")
        text_widget.see("end")
        try:
            text_widget.update_idletasks()
        except Exception:
            pass
    
    def clear_log(self, text_widget):
        """Очистка текстового лога"""
        text_widget.delete("1.0", "end")
    
    def create_file_selector(self, parent, file_types, on_select_callback, 
                           on_drop_callback=None, label_text="Файлы не выбраны"):
        """
        Создает стандартный виджет выбора файлов
        """
        from gui.widgets.file_selector import FileSelector
        return FileSelector(parent, file_types, on_select_callback, 
                          on_drop_callback, label_text)