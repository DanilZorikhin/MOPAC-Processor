# gui/tabs/results_tab.py
"""
Вкладка просмотра и экспорта результатов
"""

import os
import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
from gui.tabs.base_tab import BaseTab
from legacy.out_parser import parse_out_file, save_results_to_excel, FIELDS

class ResultsTab(BaseTab):
    """Вкладка результатов и экспорта"""
    
    def _setup_tab(self):
        """Настройка интерфейса вкладки результатов"""
        self._setup_variables()
        self._create_widgets()
    
    def _setup_variables(self):
        """Инициализация переменных"""
        # Колонки для экспорта
        self.all_columns = FIELDS
        self.column_export_state = {k: True for k, _ in self.all_columns}
        self.column_export_state["compound"] = True  # всегда активен
    
    def _create_widgets(self):
        """Создание виджетов вкладки"""
        # Заголовок
        lbl_title = ttk.Label(self.frame, text="Экспорт результатов", 
                             font=self.TITLE_FONT)
        lbl_title.pack(pady=(8, 6))
        
        # Информационная подсказка
        lbl_info = ttk.Label(
            self.frame, 
            text="Кликните по заголовку колонки, чтобы включить/выключить её экспорт",
            foreground="black"
        )
        lbl_info.pack(anchor="w", padx=10)
        
        # Селектор файлов
        self.file_selector = self.create_file_selector(
            parent=self.frame,
            file_types=[("OUT files", "*.out"), ("All files", "*.*")],
            on_select_callback=self._on_files_selected,
            label_text="Файлы не выбраны"
        )
        
        # Управление колонками
        self._create_column_controls()
        
        # Таблица результатов
        self._create_results_table()
        
        # Кнопка экспорта
        frame_export = ttk.Frame(self.frame)
        frame_export.pack(pady=(4, 6))
        ttk.Button(frame_export, text="Экспорт в Excel", 
                  command=self._export_to_excel).pack()
        
        # Лог
        self._create_log_widgets()
    
    def _create_column_controls(self):
        """Создание элементов управления колонками"""
        frame_top = ttk.Frame(self.frame)
        frame_top.pack(fill="x", padx=10)
        
        ttk.Button(frame_top, text="Выбрать все", 
                  command=self._select_all_columns).pack(side="right", padx=6)
        ttk.Button(frame_top, text="Сбросить все", 
                  command=self._deselect_all_columns).pack(side="right")
    
    def _create_results_table(self):
        """Создание таблицы результатов"""
        # Фрейм для таблицы и скроллбаров
        frame_table = ttk.Frame(self.frame)
        frame_table.pack(fill="both", expand=True, padx=10, pady=6)
        
        # Создание Treeview
        cols = [k for k, _ in self.all_columns]
        self.results_tree = ttk.Treeview(
            frame_table, 
            columns=cols, 
            show="headings", 
            height=12
        )
        
        # Настройка колонок
        display_names = {k: n for k, n in self.all_columns}
        for key in cols:
            name = display_names.get(key, key)
            prefix = "✓ " if self.column_export_state.get(key, True) else "✗ "
            self.results_tree.heading(
                key, 
                text=prefix + name,
                command=lambda k=key: self._toggle_column_export(k)
            )
            self.results_tree.column(key, width=140, minwidth=100, stretch=False)
        
        # Скроллбары
        v_scrollbar = ttk.Scrollbar(frame_table, orient="vertical", 
                                   command=self.results_tree.yview)
        h_scrollbar = ttk.Scrollbar(frame_table, orient="horizontal",
                                   command=self.results_tree.xview)
        
        self.results_tree.configure(yscrollcommand=v_scrollbar.set, 
                                   xscrollcommand=h_scrollbar.set)
        
        # Размещение
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Настройка весов
        frame_table.grid_rowconfigure(0, weight=1)
        frame_table.grid_columnconfigure(0, weight=1)
    
    def _create_log_widgets(self):
        """Создание виджетов лога"""
        self.results_log = scrolledtext.ScrolledText(self.frame, height=8)
        self.results_log.pack(fill="both", padx=10, pady=8, expand=True)
        self.gui_log(self.results_log, "Готов к экспорту результатов. Выберите .out файлы.")
    
    def _on_files_selected(self, files):
        """Обработчик выбора файлов"""
        self.shared_data['selected_out_files'] = files
        file_count = len(files)
        self.gui_log(self.results_log, f"Выбрано .out файлов: {file_count}")
        self._preview_results()
    
    def _preview_results(self):
        """Предпросмотр результатов в таблице"""
        # Очистка таблицы
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        self.clear_log(self.results_log)
        self.gui_log(self.results_log, "=== Загрузка данных для предпросмотра ===")
        
        self.shared_data['results_data'] = {}
        files = self.file_selector.get_files()
        
        for out_file in files:
            base_name = os.path.splitext(os.path.basename(out_file))[0]
            
            try:
                success, data = parse_out_file(out_file)
            except Exception as e:
                self.gui_log(self.results_log, f"✗ Ошибка чтения {base_name}: {e}")
                continue
            
            if not success:
                self.gui_log(self.results_log, f"✗ Ошибка: {base_name} - {data}")
                continue
            
            # Фиксируем данные для всех полей
            fixed_data = {}
            for key, _ in self.all_columns:
                if key == "compound":
                    fixed_data[key] = base_name
                else:
                    fixed_data[key] = data.get(key, "")
            
            self.shared_data['results_data'][base_name] = fixed_data
            self.gui_log(self.results_log, f"✓ Загружен: {base_name}")
        
        if not self.shared_data['results_data']:
            self.gui_log(self.results_log, "✗ Нет данных для отображения")
            return
        
        # Заполнение таблицы
        for compound_name, row_data in self.shared_data['results_data'].items():
            row = [row_data.get(k, "") for k, _ in self.all_columns]
            self.results_tree.insert("", "end", values=row)
        
        self.gui_log(self.results_log, 
                   f"✓ Предпросмотр завершён. Загружено файлов: {len(self.shared_data['results_data'])}")
    
    def _toggle_column_export(self, data_key):
        """Переключение состояния колонки для экспорта"""
        if data_key == "compound":
            return
        
        self.column_export_state[data_key] = not self.column_export_state.get(data_key, True)
        display_name = dict(self.all_columns).get(data_key, data_key)
        prefix = "✓ " if self.column_export_state[data_key] else "✗ "
        
        try:
            self.results_tree.heading(
                data_key, 
                text=prefix + display_name,
                command=lambda k=data_key: self._toggle_column_export(k)
            )
        except Exception:
            pass
    
    def _select_all_columns(self):
        """Выделение всех колонок для экспорта"""
        for key, _ in self.all_columns:
            self.column_export_state[key] = True
        
        for key, name in self.all_columns:
            try:
                self.results_tree.heading(
                    key, 
                    text="✓ " + name,
                    command=lambda k=key: self._toggle_column_export(k)
                )
            except Exception:
                pass
    
    def _deselect_all_columns(self):
        """Сброс выделения всех колонок (кроме compound)"""
        for key, _ in self.all_columns:
            self.column_export_state[key] = False
        
        self.column_export_state["compound"] = True
        
        for key, name in self.all_columns:
            prefix = "✓ " if self.column_export_state.get(key, False) else "✗ "
            try:
                self.results_tree.heading(
                    key, 
                    text=prefix + name,
                    command=lambda k=key: self._toggle_column_export(k)
                )
            except Exception:
                pass
    
    def _export_to_excel(self):
        """Экспорт результатов в Excel"""
        files = self.file_selector.get_files()
        if not files:
            messagebox.showwarning("Внимание", "Сначала выберите .out файлы!")
            return
        
        # Проверяем выбранные колонки
        selected_cols = [
            (k, n) for k, n in self.all_columns 
            if self.column_export_state.get(k, False)
        ]
        
        if not selected_cols:
            messagebox.showwarning("Внимание", "Не выбрано ни одной колонки для экспорта!")
            return
        
        # Загружаем данные если еще не загружены
        if not self.shared_data.get('results_data'):
            self.shared_data['results_data'] = {}
            for out_file in files:
                base_name = os.path.splitext(os.path.basename(out_file))[0]
                success, data = parse_out_file(out_file)
                if success:
                    self.shared_data['results_data'][base_name] = data
                    self.gui_log(self.results_log, f"✓ Обработан: {base_name}")
                else:
                    self.gui_log(self.results_log, f"✗ Ошибка: {base_name} - {data}")
        
        # Диалог сохранения
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx"), ("All files", "*.*")],
            initialfile="mopac_results.xlsx"
        )
        
        if not filename:
            return
        
        try:
            save_results_to_excel(
                self.shared_data['results_data'], 
                filename, 
                selected_cols
            )
            self.gui_log(self.results_log, f"✓ Сохранено: {filename}")
            messagebox.showinfo("Готово", f"Excel сохранён:\n{filename}")
        except Exception as e:
            self.gui_log(self.results_log, f"✗ Ошибка при сохранении Excel: {e}")
            messagebox.showerror("Ошибка", f"Ошибка при сохранении Excel: {e}")