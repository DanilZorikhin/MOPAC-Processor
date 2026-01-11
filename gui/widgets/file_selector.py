# gui/widgets/file_selector.py
"""
Универсальный виджет для выбора файлов (DnD отключен из-за проблем совместимости)
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Принудительно отключаем DnD из-за проблем совместимости
HAVE_DND = False
DND_FILES = None

class FileSelector:
    def __init__(self, parent, file_types, on_select_callback, 
                 on_drop_callback=None, label_text="Файлы не выбраны"):
        self.parent = parent
        self.file_types = file_types
        self.on_select_callback = on_select_callback
        self.on_drop_callback = on_drop_callback or on_select_callback
        
        self.selected_files = []
        self._setup_widgets(label_text)
    
    def _setup_widgets(self, label_text):
        """Создание виджетов"""
        # Основной фрейм
        self.frame = ttk.LabelFrame(self.parent, text="Выбор файлов")
        self.frame.pack(fill="x", padx=10, pady=6)
        
        # Кнопки выбора
        btn_frame = ttk.Frame(self.frame)
        btn_frame.grid(row=0, column=0, columnspan=3, sticky="w", padx=6, pady=4)
        
        ttk.Button(btn_frame, text="Выбрать файлы", 
                  command=self._select_files).pack(side="left", padx=(0, 5))
        
        ttk.Button(btn_frame, text="Очистить", 
                  command=self._clear_files).pack(side="left")
        
        # Метка с информацией о выбранных файлах
        self.files_label = ttk.Label(self.frame, text=label_text)
        self.files_label.grid(row=1, column=0, columnspan=3, padx=6, pady=(0, 8), sticky="w")
        
    
    def _select_files(self):
        """Выбор файлов через диалог"""
        files = filedialog.askopenfilenames(
            title="Выберите файлы",
            filetypes=self.file_types
        )
        if files:
            self.selected_files = list(files)
            self._update_display()
            self.on_select_callback(self.selected_files)
    
    def _clear_files(self):
        """Очистка выбранных файлов"""
        self.selected_files = []
        self._update_display()
        self.on_select_callback(self.selected_files)
    
    def _update_display(self):
        """Обновление отображения информации о файлах"""
        count = len(self.selected_files)
        if count == 0:
            self.files_label.config(text="Файлы не выбраны")
        else:
            self.files_label.config(text=f"Выбрано файлов: {count}")
    
    def get_files(self):
        """Возвращает список выбранных файлов"""
        return self.selected_files.copy()
    
    def set_files(self, files):
        """Устанавливает список файлов"""
        self.selected_files = files.copy()
        self._update_display()