# gui/main_window.py
"""
Главное окно приложения - контейнер для вкладок
"""
import os
import tkinter as tk
from tkinter import ttk
from gui.tabs.convert_tab import ConvertTab
from gui.tabs.run_tab import RunTab
from gui.tabs.results_tab import ResultsTab
from gui.tabs.visualize_tab import VisualizeTab

class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("MOPAC Processor")
        self.root.geometry("1200x800")
        
        # Общие данные приложения
        self.shared_data = {
            'selected_mol_files': [],
            'selected_mop_files': [],
            'selected_out_files': [],
            'results_data': {}
        }
        
        self._setup_gui()
        
    def _setup_gui(self):
        """Инициализация интерфейса"""
        # Основной Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)
        
        # Создаем вкладки
        self.convert_tab = ConvertTab(self.notebook, self.shared_data)
        self.run_tab = RunTab(self.notebook, self.shared_data)
        self.results_tab = ResultsTab(self.notebook, self.shared_data)
        self.visualize_tab = VisualizeTab(self.notebook, self.shared_data)
        
        # Добавляем вкладки
        self.notebook.add(self.convert_tab.frame, text="1. Конвертация")
        self.notebook.add(self.run_tab.frame, text="2. Запуск")
        self.notebook.add(self.results_tab.frame, text="3. Результаты")
        self.notebook.add(self.visualize_tab.frame, text="4. Визуализация")
        
        # Обработка закрытия окна
        self.root.protocol("WM_DELETE_WINDOW", self._safe_exit)
    
    def _safe_exit(self):
        """Безопасный выход из приложения"""
        # Останавливаем все процессы перед выходом
        if hasattr(self.run_tab, 'stop_processing'):
            self.run_tab.stop_processing()
        self.root.destroy()