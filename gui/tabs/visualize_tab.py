# gui/tabs/visualize_tab.py
"""
Вкладка 3D визуализации молекул
"""

import os
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from gui.tabs.base_tab import BaseTab
from legacy.visualizer import visualize_molecule_file, MoleculeVisualizer

class VisualizeTab(BaseTab):
    """Вкладка 3D визуализации молекул"""
    
    def _setup_tab(self):
        """Настройка интерфейса вкладки визуализации"""
        self.visualization_files = []
        self._create_widgets()
    
    def _create_widgets(self):
        """Создание виджетов вкладки"""
        # Заголовок
        lbl_title = ttk.Label(self.frame, text="3D Визуализация молекул", 
                             font=self.TITLE_FONT)
        lbl_title.pack(pady=(8, 6))
        
        # Селектор файлов
        self.file_selector = self.create_file_selector(
            parent=self.frame,
            file_types=[
                ("Molecular files", "*.mol *.mop *.out"),
                ("MOL files", "*.mol"),
                ("MOP files", "*.mop"), 
                ("OUT files", "*.out"),
                ("All files", "*.*")
            ],
            on_select_callback=self._on_files_selected,
            label_text="Файлы не выбраны"
        )
        
        # Выбор молекулы для отображения
        self._create_molecule_selector()
        
        # Информация о молекуле
        self._create_molecule_info_widgets()
        
        # Лог
        self._create_log_widgets()
    
    def _create_molecule_selector(self):
        """Создание виджетов выбора молекулы"""
        lf_selector = ttk.LabelFrame(self.frame, text="Выбор молекулы для отображения")
        lf_selector.pack(fill="x", padx=10, pady=6)
        
        ttk.Label(lf_selector, text="Выберите файл:").grid(
            row=0, column=0, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        
        self.vis_combobox = ttk.Combobox(lf_selector, state="readonly", width=60)
        self.vis_combobox.grid(row=0, column=1, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
        self.vis_combobox.bind('<<ComboboxSelected>>', self._on_visualization_file_selected)
        
        ttk.Button(lf_selector, text="Показать 3D структуру", 
                  command=self._show_molecule_visualization).grid(
            row=0, column=2, padx=self.SMALL_PADX, pady=self.SMALL_PADY, sticky="w")
    
    def _create_molecule_info_widgets(self):
        """Создание виджетов информации о молекуле"""
        self.mol_info_text = scrolledtext.ScrolledText(self.frame, height=6, font=("Arial", 9))
        self.mol_info_text.pack(fill="x", padx=10, pady=6)
        self.mol_info_text.insert("1.0", "Информация о молекуле появится здесь после выбора файла")
        self.mol_info_text.config(state="disabled")
    
    def _create_log_widgets(self):
        """Создание виджетов лога"""
        self.visualize_log = scrolledtext.ScrolledText(self.frame, height=8)
        self.visualize_log.pack(fill="both", padx=10, pady=8, expand=True)
        self.gui_log(self.visualize_log, "Готов к визуализации. Выберите файлы .mol, .mop или .out")
    
    def _on_files_selected(self, files):
        """Обработчик выбора файлов для визуализации"""
        self.visualization_files = files
        self._update_visualization_file_list()
        self.gui_log(self.visualize_log, f"Выбрано файлов для визуализации: {len(files)}")
    
    def _update_visualization_file_list(self):
        """Обновляет список файлов в комбобоксе и метке"""
        file_names = [os.path.basename(f) for f in self.visualization_files]
        self.vis_combobox['values'] = file_names
        
        if file_names:
            self.vis_combobox.set(file_names[0])
            self._update_molecule_info(self.visualization_files[0])
        else:
            self.vis_combobox.set('')
            self._clear_molecule_info()
    
    def _clear_molecule_info(self):
        """Очищает информацию о молекуле"""
        self.mol_info_text.config(state="normal")
        self.mol_info_text.delete("1.0", "end")
        self.mol_info_text.insert("1.0", "Информация о молекуле появится здесь после выбора файла")
        self.mol_info_text.config(state="disabled")
    
    def _on_visualization_file_selected(self, event):
        """Обработчик выбора файла в комбобоксе"""
        selected_index = self.vis_combobox.current()
        if 0 <= selected_index < len(self.visualization_files):
            file_path = self.visualization_files[selected_index]
            self._update_molecule_info(file_path)
    
    def _update_molecule_info(self, file_path):
        """Обновляет информацию о молекуле в текстовом поле"""
        visualizer = MoleculeVisualizer()
        success = False
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.mol':
            success = visualizer.parse_mol_file(file_path)
        elif file_ext == '.mop':
            success = visualizer.parse_mop_file(file_path)
        elif file_ext == '.out':
            success = visualizer.parse_out_file(file_path)
        
        self.mol_info_text.config(state="normal")
        self.mol_info_text.delete("1.0", "end")
        
        if success:
            info = visualizer.get_molecule_info()
            info_text = f"Файл: {os.path.basename(file_path)}\n"
            info_text += f"Формат: {file_ext.upper()}\n"
            info_text += f"Количество атомов: {info['atom_count']}\n"
            info_text += f"Количество связей: {info['bond_count']}\n"
            info_text += f"Элементы: {', '.join(info['elements'])}\n"
            info_text += f"Связи: {'есть' if info['has_bonds'] else 'нет'}\n"
            
            if file_ext == '.mol':
                info_text += "\nФормат MOL: атомы + связи"
            elif file_ext == '.mop':
                info_text += "\nФормат MOP: только атомы (связи будут вычислены автоматически)"
            elif file_ext == '.out':
                info_text += "\nФормат OUT: финальные координаты после оптимизации"
        else:
            info_text = f"Ошибка: не удалось прочитать файл {os.path.basename(file_path)}"
        
        self.mol_info_text.insert("1.0", info_text)
        self.mol_info_text.config(state="disabled")
    
    def _show_molecule_visualization(self):
        """Показывает 3D визуализацию выбранной молекулы"""
        selected_index = self.vis_combobox.current()
        if selected_index < 0 or selected_index >= len(self.visualization_files):
            messagebox.showwarning("Внимание", "Сначала выберите файл из списка")
            return
        
        file_path = self.visualization_files[selected_index]
        
        try:
            # Получаем fig и ax из визуализатора
            result = visualize_molecule_file(file_path)
            if result is None:
                messagebox.showerror("Ошибка", "Не удалось создать визуализацию для выбранного файла")
                self.gui_log(self.visualize_log, f"✗ Ошибка визуализации: {os.path.basename(file_path)}")
                return
                
            fig, ax = result
            if fig is None:
                messagebox.showerror("Ошибка", "Не удалось создать визуализацию для выбранного файла")
                self.gui_log(self.visualize_log, f"✗ Ошибка визуализации: {os.path.basename(file_path)}")
                return
            
            # Создаем новое окно для визуализации
            vis_window = tk.Toplevel(self.frame)
            vis_window.title(f"3D Визуализация: {os.path.basename(file_path)}")
            vis_window.geometry("1200x900")
            
            # Создаем основной фрейм для организации layout
            main_frame = ttk.Frame(vis_window)
            main_frame.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Создаем панель инструментов вверху
            toolbar_frame = self._create_visualization_toolbar(main_frame, fig, ax)
            toolbar_frame.pack(fill="x", pady=(0, 10))
            
            # Встраиваем график в окно
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            canvas = FigureCanvasTkAgg(fig, master=main_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            
            # Добавляем навигацию matplotlib (стандартную)
            from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk
            matplotlib_toolbar = NavigationToolbar2Tk(canvas, main_frame)
            matplotlib_toolbar.update()
            
            # Переопределяем кнопку Home для использования нашего reset_view
            for toolitem in matplotlib_toolbar.winfo_children():
                if hasattr(toolitem, 'toolitem_name') and toolitem.toolitem_name == 'Home':
                    toolitem.configure(command=lambda: [self._reset_view(ax), canvas.draw()])
                    break
            
            self.gui_log(self.visualize_log, f"✓ Открыта 3D визуализация: {os.path.basename(file_path)}")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при создании визуализации: {str(e)}")
            self.gui_log(self.visualize_log, f"✗ Исключение: {str(e)}")
    
    def _create_visualization_toolbar(self, parent, fig, ax):
        """Создает панель инструментов для управления визуализацией"""
        toolbar_frame = ttk.Frame(parent)
        toolbar_frame.pack(fill="x", padx=10, pady=5)
        
        # Подсказка по управлению
        hint_label = ttk.Label(
            toolbar_frame, 
            text="Управление: ЛКМ + движение - вращение | ПКМ + движение - zoom | колесико + движение - перемещение",
            font=("Arial", 8),
            foreground="gray"
        )
        hint_label.pack(side="left", fill="x", expand=True)
        
        return toolbar_frame
    
    def _reset_view(self, ax):
        """Сбрасывает вид к первоначальному"""
        import numpy as np
        # Получаем данные атомов
        if hasattr(ax, 'collections'):
            # Находим координаты всех атомов
            coords = []
            for collection in ax.collections:
                if hasattr(collection, '_offsets3d'):
                    x, y, z = collection._offsets3d
                    if len(x) > 0:
                        coords.extend(list(zip(x, y, z)))
            
            if coords:
                coords = np.array(coords)
                x = coords[:, 0]
                y = coords[:, 1]
                z = coords[:, 2]
                
                # Вычисляем центр и диапазон
                max_range = max(max(x)-min(x), max(y)-min(y), max(z)-min(z)) * 0.5
                if max_range == 0:
                    max_range = 1.0
                    
                mid_x = (max(x) + min(x)) * 0.5
                mid_y = (max(y) + min(y)) * 0.5
                mid_z = (max(z) + min(z)) * 0.5
                
                # Устанавливаем новые limits
                ax.set_xlim(mid_x - max_range, mid_x + max_range)
                ax.set_ylim(mid_y - max_range, mid_y + max_range)
                ax.set_zlim(mid_z - max_range, mid_z + max_range)
                
                # Сбрасываем угол обзора
                ax.view_init(elev=30, azim=45)