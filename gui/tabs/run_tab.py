# gui/tabs/run_tab.py
"""
Вкладка запуска расчетов MOPAC
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from gui.tabs.base_tab import BaseTab
from legacy.runner import MOPACRunner

class RunTab(BaseTab):
    """Вкладка запуска расчетов MOPAC"""
    
    def _setup_tab(self):
        """Настройка интерфейса вкладки запуска"""
        self._setup_variables()
        self._create_widgets()
    
    def _setup_variables(self):
        """Инициализация переменных"""
        self.stop_processing_flag = False
        self.processing_thread = None
        self.current_runner = None
    
    def _create_widgets(self):
        """Создание виджетов вкладки"""
        # Заголовок
        lbl_title = ttk.Label(self.frame, text="Запуск расчетов MOPAC", 
                             font=self.TITLE_FONT)
        lbl_title.pack(pady=(8, 6))
        
        # Селектор файлов
        self.file_selector = self.create_file_selector(
            parent=self.frame,
            file_types=[("MOP files", "*.mop"), ("All files", "*.*")],
            on_select_callback=self._on_files_selected,
            label_text="Файлы не выбраны"
        )
        
        # Прогресс-бар
        self.progress = ttk.Progressbar(self.frame, mode="determinate")
        self.progress.pack(fill="x", padx=10, pady=6)
        
        # Кнопки управления
        self._create_control_buttons()
        
        # Лог
        self._create_log_widgets()
    
    def _create_control_buttons(self):
        """Создание кнопок управления"""
        frame_btns = ttk.Frame(self.frame)
        frame_btns.pack(pady=6)
        
        self.btn_start = ttk.Button(
            frame_btns, 
            text="Запустить расчеты", 
            command=self._start_processing
        )
        self.btn_start.pack(side="left", padx=6)
        
        self.btn_stop = ttk.Button(
            frame_btns, 
            text="Остановить", 
            command=self.stop_processing,
            state="disabled"
        )
        self.btn_stop.pack(side="left", padx=6)
    
    def _create_log_widgets(self):
        """Создание виджетов лога"""
        self.process_log = scrolledtext.ScrolledText(self.frame, height=16)
        self.process_log.pack(fill="both", padx=10, pady=8, expand=True)
        self.gui_log(self.process_log, "Готов к запуску расчетов.")
    
    def _on_files_selected(self, files):
        """Обработчик выбора файлов"""
        self.shared_data['selected_mop_files'] = files
        file_count = len(files)
        self.gui_log(self.process_log, f"Выбрано .mop файлов: {file_count}")
    
    def _start_processing(self):
        """Запуск обработки выбранных файлов"""
        files = self.file_selector.get_files()
        if not files:
            messagebox.showwarning("Внимание", "Сначала выберите .mop файлы!")
            return
        
        # Проверяем, не выполняется ли уже обработка
        if self.processing_thread and self.processing_thread.is_alive():
            messagebox.showinfo("Инфо", "Процессы уже выполняются")
            return
        
        self.stop_processing_flag = False
        self._set_controls_state(False)
        self.clear_log(self.process_log)
        
        # Настраиваем прогресс-бар
        self.progress['maximum'] = len(files)
        self.progress['value'] = 0
        
        # Запуск в отдельном потоке
        self.processing_thread = threading.Thread(
            target=self._processing_worker,
            args=(files,),
            daemon=True
        )
        self.processing_thread.start()
    
    def stop_processing(self):
        """Остановка обработки (публичный метод для вызова извне)"""
        self.stop_processing_flag = True
        if self.current_runner:
            self.current_runner.stop_current_process()
        self.gui_log(self.process_log, "Запрошена остановка...")
    
    def _set_controls_state(self, enabled):
        """Управление состоянием элементов управления"""
        state = "normal" if enabled else "disabled"
        self.btn_start.config(state=state)
        self.btn_stop.config(state="normal" if not enabled else "disabled")
        
        # Блокировка селектора файлов во время выполнения
        if hasattr(self.file_selector, 'frame'):
            for child in self.file_selector.frame.winfo_children():
                try:
                    if isinstance(child, (ttk.Button, ttk.Combobox)):
                        child.config(state=state)
                except:
                    pass
    
    def _processing_worker(self, files):
        """Рабочая функция для обработки в отдельном потоке"""
        success_count = 0
        total_count = len(files)
        
        for i, file_path in enumerate(files, 1):
            if self.stop_processing_flag:
                self._safe_gui_log("Остановка по запросу пользователя")
                break
            
            file_name = os.path.basename(file_path)
            self._safe_gui_log(f"Запуск ({i}/{total_count}): {file_name}")
            self._safe_update_progress(i)
            
            try:
                # Создаем новый runner для каждого файла
                self.current_runner = MOPACRunner()
                success, message = self.current_runner.run_mopac_file(file_path)
                self.current_runner = None
                
                if success:
                    self._safe_gui_log(f"✓ Успешно: {file_name}")
                    success_count += 1
                else:
                    # Если остановлено пользователем, не считаем как ошибку
                    if "Остановлено пользователем" not in message:
                        self._safe_gui_log(f"✗ Ошибка: {file_name} - {message}")
                    
            except Exception as e:
                self._safe_gui_log(f"✗ Исключение: {file_name} - {e}")
                self.current_runner = None
        
        # Завершение обработки
        self._safe_gui_log(f"=== Завершено. Успешно: {success_count}/{total_count} ===")
        
        # Возвращаем управление в главный поток для обновления GUI
        self.frame.after(0, self._processing_completed, success_count, total_count)
    
    def _safe_gui_log(self, message):
        """Безопасное логирование из другого потока"""
        def update_log():
            self.gui_log(self.process_log, message)
        self.frame.after(0, update_log)
    
    def _safe_update_progress(self, value):
        """Безопасное обновление прогресса из другого потока"""
        def update_progress():
            self.progress['value'] = value
        self.frame.after(0, update_progress)
    
    def _processing_completed(self, success_count, total_count):
        """Завершение обработки - обновление GUI"""
        self._set_controls_state(True)
        
        # Показываем итоговое сообщение
        if not self.stop_processing_flag:
            messagebox.showinfo(
                "Готово", 
                f"Расчеты завершены. Успешно: {success_count}/{total_count}"
            )
        else:
            messagebox.showinfo(
                "Остановлено",
                f"Расчеты остановлены. Обработано: {success_count}/{total_count}"
            )