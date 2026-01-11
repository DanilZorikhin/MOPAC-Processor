# gui/tabs/convert_tab.py
"""
Вкладка конвертации файлов .mol и .cif в .mop
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
from gui.tabs.base_tab import BaseTab
from utils.file_utils import ensure_dir


from legacy.converters import convert_mol_file, generate_mop_text, build_header_line, get_coord_flag, convert_file

class ConvertTab(BaseTab):
    """Вкладка конвертации .mol и .cif файлов в .mop"""
    
    def _setup_tab(self):
        """Настройка интерфейса вкладки конвертации"""
        self._setup_variables()
        self._create_widgets()
    
    def _setup_variables(self):
        """Инициализация переменных"""
        self.output_folder = tk.StringVar(value=os.getcwd())
        self.charge_value = tk.StringVar(value="0")
        self.include_charge = tk.BooleanVar(value=True)
        self.title_value = tk.StringVar(value="Title")
        self.custom_parameters = tk.StringVar(value="")
        self.calculation_mode = tk.StringVar(value="single_point")
        
        # Привязка обновления превью
        self._setup_bindings()
    
    def _setup_bindings(self):
        """Настройка привязок для обновления превью"""
        for var in [self.title_value, self.charge_value, self.custom_parameters]:
            var.trace_add("write", lambda *_: self._update_preview())
        
        self.include_charge.trace_add("write", lambda *_: self._update_preview())
        self.calculation_mode.trace_add("write", lambda *_: self._update_preview())
    
    def _create_widgets(self):
        """Создание виджетов вкладки"""
        # Заголовок - обновлен текст
        lbl_title = ttk.Label(self.frame, text="Конвертация файлов .mol / .cif -> .mop", 
                             font=self.TITLE_FONT)
        lbl_title.pack(pady=(8, 6))
        
        # Селектор файлов - добавлена поддержка .cif
        self.file_selector = self.create_file_selector(
            parent=self.frame,
            file_types=[
                ("Файлы структур", "*.mol;*.cif"),
                ("MOL файлы", "*.mol"),
                ("CIF файлы", "*.cif"),
                ("Все файлы", "*.*")
            ],
            on_select_callback=self._on_files_selected,
            label_text="Файлы не выбраны"
        )
        
        # Папка для сохранения
        self._create_output_folder_widgets()
        
        # Настройки конвертации
        self._create_settings_widgets()
        
        # Кнопка конвертации
        ttk.Button(self.frame, text="Конвертировать выбранные файлы", 
                  command=self._convert_files).pack(pady=(8, 4))
        
        # Превью .mop файла
        self._create_preview_widgets()
        
        # Лог
        self._create_log_widgets()
        
        # Инициализация превью
        self._update_preview()
    
    def _create_output_folder_widgets(self):
        """Создание виджетов выбора папки для сохранения"""
        frame_output = ttk.LabelFrame(self.frame, text="Папка для сохранения .mop")
        frame_output.pack(fill="x", padx=10, pady=6)
        
        ttk.Label(frame_output, text="Сохранить в:").grid(
            row=0, column=0, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        entry_out = ttk.Entry(frame_output, textvariable=self.output_folder, width=70)
        entry_out.grid(row=0, column=1, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        ttk.Button(frame_output, text="Обзор", 
                  command=self._browse_output_folder).grid(
            row=0, column=2, padx=self.SMALL_PADX, pady=self.SMALL_PADY)
    
    def _create_settings_widgets(self):
        """Создание виджетов настроек"""
        frame_settings = ttk.LabelFrame(self.frame, text="Настройки .mop файлов")
        frame_settings.pack(fill="x", padx=10, pady=6)
        
        # Режим расчета
        ttk.Label(frame_settings, text="Режим расчёта:").grid(
            row=0, column=0, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        rb_frame = ttk.Frame(frame_settings)
        rb_frame.grid(row=0, column=1, columnspan=3, sticky="w", 
                     padx=self.SMALL_PADX, pady=self.SMALL_PADY)
        
        modes = [
            ("Single Point", "single_point"),
            ("Geometry Optimization", "optimization"), 
            ("Frequencies", "frequencies")
        ]
        
        for text, value in modes:
            ttk.Radiobutton(rb_frame, text=text, variable=self.calculation_mode,
                           value=value, command=self._update_preview).pack(side="left", padx=(0, 8))
        
        # Заряд
        chk = ttk.Checkbutton(frame_settings, text="Принудительно задать заряд", 
                             variable=self.include_charge, command=self._update_preview)
        chk.grid(row=1, column=0, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        ttk.Label(frame_settings, text="Заряд:").grid(
            row=1, column=1, padx=(10, 2), sticky="w")
        
        ttk.Entry(frame_settings, textvariable=self.charge_value, width=6).grid(
            row=1, column=2, sticky="w")
        
        # Дополнительные параметры
        ttk.Label(frame_settings, text="Доп. параметры:").grid(
            row=2, column=0, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        ttk.Entry(frame_settings, textvariable=self.custom_parameters, width=50).grid(
            row=2, column=1, columnspan=2, sticky="w", padx=self.SMALL_PADX)
        
        # Заголовок
        ttk.Label(frame_settings, text="Заголовок:").grid(
            row=3, column=0, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        title_entry = ttk.Entry(frame_settings, textvariable=self.title_value, width=50)
        title_entry.grid(row=3, column=1, columnspan=2, sticky="w")
    
    def _create_preview_widgets(self):
        """Создание виджетов превью"""
        lf_preview = ttk.LabelFrame(self.frame, text="Пример .mop файла")
        lf_preview.pack(fill="both", padx=10, pady=6, expand=False)
        
        self.preview_text = scrolledtext.ScrolledText(lf_preview, height=8)
        self.preview_text.pack(fill="both", padx=6, pady=6)
    
    def _create_log_widgets(self):
        """Создание виджетов лога"""
        self.convert_log = scrolledtext.ScrolledText(self.frame, height=8)
        self.convert_log.pack(fill="both", padx=10, pady=8, expand=True)
        self.gui_log(self.convert_log, "Готов к конвертации .mol и .cif файлов.")
    
    def _on_files_selected(self, files):
        """Обработчик выбора файлов"""
        self.shared_data['selected_mol_files'] = files
        file_count = len(files)
        
        # Определяем типы файлов
        mol_count = sum(1 for f in files if f.lower().endswith('.mol'))
        cif_count = sum(1 for f in files if f.lower().endswith('.cif'))
        
        if mol_count > 0 and cif_count > 0:
            self.gui_log(self.convert_log, f"Выбрано файлов: {file_count} (.mol: {mol_count}, .cif: {cif_count})")
        elif mol_count > 0:
            self.gui_log(self.convert_log, f"Выбрано .mol файлов: {mol_count}")
        elif cif_count > 0:
            self.gui_log(self.convert_log, f"Выбрано .cif файлов: {cif_count}")
        else:
            self.gui_log(self.convert_log, f"Выбрано файлов: {file_count}")
    
    def _browse_output_folder(self):
        """Выбор папки для сохранения"""
        folder = filedialog.askdirectory(initialdir=self.output_folder.get())
        if folder:
            self.output_folder.set(folder)
    
    def _update_preview(self):
        """Обновление превью .mop файла"""
        try:
            header = build_header_line(
                mode=self.calculation_mode.get(),
                charge=int(self.charge_value.get()),
                include_charge=self.include_charge.get(),
                custom_params=self.custom_parameters.get()
            )
        except ValueError:
            header = build_header_line(
                mode=self.calculation_mode.get(),
                charge=0,
                include_charge=self.include_charge.get(), 
                custom_params=self.custom_parameters.get()
            )
        
        flag = get_coord_flag(self.calculation_mode.get())
        # Фиктивные атомы для превью
        atoms = [
            ("C", 1.00000, 2.00000, 3.00000),
            ("C", 4.00000, 5.00000, 6.00000), 
            ("O", 7.00000, 8.00000, 9.00000)
        ]
        
        text = generate_mop_text(
            atoms, header, self.title_value.get() or "Title", flag
        )
        
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", text)
    
    def _convert_files(self):
        """Конвертация выбранных файлов"""
        files = self.file_selector.get_files()
        if not files:
            messagebox.showwarning("Внимание", "Сначала выберите файлы (.mol или .cif)!")
            return
        
        outdir = ensure_dir(self.output_folder.get())
        self.clear_log(self.convert_log)
        self.gui_log(self.convert_log, "=== Начало конвертации ===")
        
        # Параметры конвертации
        params = {
            'mode': self.calculation_mode.get(),
            'include': self.include_charge.get(),
            'custom': self.custom_parameters.get().strip(),
            'title': self.title_value.get().strip() or "Title"
        }
        
        try:
            params['charge'] = int(self.charge_value.get())
        except ValueError:
            params['charge'] = 0
        
        success_count = 0
        for input_file in files:
            try:
                # Используем универсальную функцию конвертации
                out_path = convert_file(
                    input_path=input_file,
                    output_dir=outdir,
                    mode=params['mode'],
                    charge=params['charge'],
                    include_charge=params['include'],
                    custom_params=params['custom'],
                    title=params['title']
                )
                success_count += 1
                self.gui_log(self.convert_log, 
                           f"✓ {os.path.basename(input_file)} -> {os.path.basename(out_path)}")
            except Exception as e:
                self.gui_log(self.convert_log, f"✗ {os.path.basename(input_file)}: {e}")
        
        self.gui_log(self.convert_log, 
                   f"=== Конвертация завершена: {success_count}/{len(files)} ===")
        messagebox.showinfo("Готово", 
                             f"Конвертация завершена: {success_count}/{len(files)}")