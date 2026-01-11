"""
Модуль для 3D визуализации молекул из разных форматов
"""

import re
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import matplotlib as mpl
from typing import List, Tuple, Dict, Optional
import os

# Настройка для лучшей производительности
mpl.rcParams['path.simplify'] = True
mpl.rcParams['path.simplify_threshold'] = 1.0
mpl.rcParams['agg.path.chunksize'] = 10000

# Цвета для разных атомов (RGB)
ATOM_COLORS = {
    'H': (0.9, 0.9, 0.9),    # Белый
    'C': (0.3, 0.3, 0.3),    # Серый
    'N': (0.0, 0.0, 1.0),    # Синий
    'O': (1.0, 0.0, 0.0),    # Красный
    'S': (1.0, 1.0, 0.0),    # Желтый
    'P': (1.0, 0.5, 0.0),    # Оранжевый
    'F': (0.0, 1.0, 0.0),    # Зеленый
    'Cl': (0.0, 1.0, 0.0),   # Зеленый
    'Br': (0.5, 0.3, 0.1),   # Коричневый
    'I': (0.5, 0.0, 0.5),    # Фиолетовый
}

# Размеры атомов (относительные ван-дер-ваальсовы радиусы)
ATOM_SIZES = {
    'H': 300,
    'C': 400,
    'N': 400,
    'O': 400,
    'S': 450,
    'P': 450,
    'F': 350,
    'Cl': 450,
    'Br': 500,
    'I': 550,
}

class MoleculeVisualizer:
    def __init__(self):
        self.atoms = []  # [(element, x, y, z), ...]
        self.bonds = []  # [(atom1_idx, atom2_idx, bond_type), ...]
        
    def parse_mol_file(self, path: str) -> bool:
        """
        Парсит MOL файл с атомами и связями
        """
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            if len(lines) < 4:
                return False
            
            # Counts line (V2000)
            counts_line = lines[3]
            try:
                atom_count = int(counts_line[0:3].strip())
                bond_count = int(counts_line[3:6].strip())
            except ValueError:
                return False
            
            # Читаем атомы
            self.atoms = []
            atom_start = 4
            atom_end = atom_start + atom_count
            
            for i in range(atom_start, min(atom_end, len(lines))):
                line = lines[i]
                if len(line) < 34:
                    continue
                try:
                    x = float(line[0:10].strip())
                    y = float(line[10:20].strip())
                    z = float(line[20:30].strip())
                    element = line[31:34].strip().title()
                    self.atoms.append((element, x, y, z))
                except ValueError:
                    continue
            
            # Читаем связи
            self.bonds = []
            bond_start = atom_end
            bond_end = bond_start + bond_count
            
            for i in range(bond_start, min(bond_end, len(lines))):
                line = lines[i]
                if len(line) < 9:
                    continue
                try:
                    atom1 = int(line[0:3].strip()) - 1  # Convert to 0-based index
                    atom2 = int(line[3:6].strip()) - 1
                    bond_type = int(line[6:9].strip())
                    if 0 <= atom1 < len(self.atoms) and 0 <= atom2 < len(self.atoms):
                        self.bonds.append((atom1, atom2, bond_type))
                except ValueError:
                    continue
            
            return len(self.atoms) > 0
            
        except Exception as e:
            print(f"Error parsing MOL file: {e}")
            return False
    
    def parse_mop_file(self, path: str) -> bool:
        """
        Парсит MOP файл (только атомы, без связей)
        """
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            self.atoms = []
            self.bonds = []  # В MOP нет информации о связях
            
            # Пропускаем заголовок и title
            start_idx = 2  # После заголовка и title
            
            for i in range(start_idx, len(lines)):
                line = lines[i].strip()
                if not line or line.startswith('*'):
                    continue
                
                # Формат: AtomName   Xcoord  Flag   Ycoord  Flag   Zcoord  Flag
                parts = line.split()
                if len(parts) >= 7:
                    try:
                        element = parts[0].strip()
                        # Очищаем элемент от цифр (например, C1 -> C)
                        element = ''.join(filter(str.isalpha, element))
                        if not element:
                            element = parts[0]  # Если нет букв, берем как есть
                        
                        x = float(parts[1])
                        y = float(parts[3])
                        z = float(parts[5])
                        self.atoms.append((element, x, y, z))
                    except (ValueError, IndexError):
                        continue
            
            return len(self.atoms) > 0
            
        except Exception as e:
            print(f"Error parsing MOP file: {e}")
            return False
    
    def parse_out_file(self, path: str) -> bool:
        """
        Парсит OUT файл, ищет FINAL координаты после оптимизации
        """
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            self.atoms = []
            self.bonds = []  # В OUT обычно нет информации о связях
            
            # Разбиваем содержимое на строки
            lines = content.split('\n')
            
            # Ищем последний блок с координатами
            # Ищем таблицу координат
            
            # Паттерн 1: Таблица после "CARTESIAN COORDINATES"
            cartesian_sections = []
            for i, line in enumerate(lines):
                if "CARTESIAN COORDINATES" in line.upper():
                    # Нашли начало блока координат
                    start_idx = i + 1
                    
                    # Пропускаем пустые строки и разделители
                    while start_idx < len(lines) and (not lines[start_idx].strip() or 
                                                     '----' in lines[start_idx] or 
                                                     '====' in lines[start_idx]):
                        start_idx += 1
                    
                    # Пропускаем строку с заголовками
                    if start_idx < len(lines) and any(word in lines[start_idx].upper() for word in ['NO', 'ATOM', 'X', 'Y', 'Z']):
                        start_idx += 1
                    
                    # Читаем координаты до пустой строки
                    section_atoms = []
                    j = start_idx
                    while j < len(lines) and lines[j].strip():
                        parts = lines[j].split()
                        if len(parts) >= 4:
                            try:
                                # Формат: номер атома, элемент, x, y, z
                                if parts[0].isdigit() and parts[1].isalpha():
                                    element = parts[1]
                                    x = float(parts[2])
                                    y = float(parts[3])
                                    z = float(parts[4]) if len(parts) > 4 else 0.0
                                    section_atoms.append((element, x, y, z))
                                
                                # Формат: элемент, x, y, z
                                elif parts[0].isalpha() and len(parts[0]) <= 2:
                                    element = parts[0]
                                    x = float(parts[1])
                                    y = float(parts[2])
                                    z = float(parts[3])
                                    section_atoms.append((element, x, y, z))
                            except (ValueError, IndexError):
                                pass
                        j += 1
                    
                    if section_atoms:
                        cartesian_sections.append(section_atoms)
            
            # Берем последнюю секцию
            if cartesian_sections:
                self.atoms = cartesian_sections[-1]
                return True
            
            # Паттерн 2: Таблица в конце файла после "FINAL POINT"
            for i, line in enumerate(lines):
                if "FINAL POINT" in line.upper():
                    # Ищем координаты в следующих строках
                    j = i + 1
                    while j < len(lines) and lines[j].strip():
                        parts = lines[j].split()
                        if len(parts) >= 4:
                            try:
                                element = parts[0]
                                if element.isalpha() and len(element) <= 2:
                                    x = float(parts[1])
                                    y = float(parts[2])
                                    z = float(parts[3])
                                    self.atoms.append((element, x, y, z))
                            except (ValueError, IndexError):
                                pass
                        j += 1
                    
                    if self.atoms:
                        return True
            
            # Паттерн 3: Простой поиск строк с координатами в конце файла
            coord_lines = []
            for i in range(max(0, len(lines)-100), len(lines)):
                line = lines[i].strip()
                if not line:
                    continue
                
                parts = line.split()
                if len(parts) >= 4:
                    try:
                        element = parts[0]
                        if element.isalpha() and len(element) <= 2:
                            x = float(parts[1])
                            y = float(parts[2])
                            z = float(parts[3])
                            coord_lines.append((element, x, y, z))
                    except (ValueError, IndexError):
                        continue
            
            if coord_lines:
                # Убираем дубликаты
                unique_atoms = {}
                for atom in coord_lines:
                    key = (atom[0], round(atom[1], 4), round(atom[2], 4), round(atom[3], 4))
                    unique_atoms[key] = atom
                
                self.atoms = list(unique_atoms.values())
                return len(self.atoms) > 0
            
            return False
            
        except Exception as e:
            print(f"Error parsing OUT file: {e}")
            return False
    
    def visualize(self, title: str = "Молекула"):
        """
        Создает 3D визуализацию молекулы
        """
        if not self.atoms:
            print("No atoms to visualize")
            return None, None
        
        # Создаем фигуру
        fig = plt.figure(figsize=(10, 8), dpi=100)
        ax = fig.add_subplot(111, projection='3d')
        
        # Подготавливаем данные для отрисовки
        elements = [atom[0] for atom in self.atoms]
        coords = np.array([atom[1:] for atom in self.atoms])
        
        x = coords[:, 0]
        y = coords[:, 1]
        z = coords[:, 2]
        
        # Рисуем атомы
        for i, (element, xi, yi, zi) in enumerate(self.atoms):
            color = ATOM_COLORS.get(element, (0.5, 0.5, 0.5))  # Серый по умолчанию
            size = ATOM_SIZES.get(element, 400)  # Средний размер по умолчанию
            
            ax.scatter(xi, yi, zi, 
                      c=[color], 
                      s=size, 
                      alpha=0.8,
                      edgecolors='black',
                      linewidths=1)
            
            # Подписываем атомы (только для небольших молекул)
            if len(self.atoms) < 50:
                ax.text(xi, yi, zi, element, fontsize=8, ha='center', va='center')
        
        # Рисуем связи ТОЛЬКО если они есть (только для .mol файлов)
        for bond in self.bonds:
            atom1_idx, atom2_idx, bond_type = bond
            if atom1_idx < len(self.atoms) and atom2_idx < len(self.atoms):
                x1, y1, z1 = self.atoms[atom1_idx][1:]
                x2, y2, z2 = self.atoms[atom2_idx][1:]
                
                # Разный стиль линии для разных типов связей
                if bond_type == 1:  # Одинарная
                    style = '-'
                    width = 2
                elif bond_type == 2:  # Двойная
                    style = '--'
                    width = 3
                elif bond_type == 3:  # Тройная
                    style = ':'
                    width = 4
                else:  # Другое
                    style = '-'
                    width = 2
                
                ax.plot([x1, x2], [y1, y2], [z1, z2], 
                       'k-', linewidth=width, linestyle=style, alpha=0.7)
        
        # Настройки графика
        ax.set_xlabel('X (Å)')
        ax.set_ylabel('Y (Å)')
        ax.set_zlabel('Z (Å)')
        ax.set_title(title, fontsize=14, pad=20)
        
        # Делаем оси равномасштабными
        if len(x) > 0:
            max_range = max(max(x)-min(x), max(y)-min(y), max(z)-min(z)) * 0.5
            if max_range == 0:  # Защита от нулевого диапазона
                max_range = 1.0
                
            mid_x = (max(x) + min(x)) * 0.5
            mid_y = (max(y) + min(y)) * 0.5
            mid_z = (max(z) + min(z)) * 0.5
            
            ax.set_xlim(mid_x - max_range, mid_x + max_range)
            ax.set_ylim(mid_y - max_range, mid_y + max_range)
            ax.set_zlim(mid_z - max_range, mid_z + max_range)
        
        # Легенда для цветов атомов
        unique_elements = set(elements)
        legend_elements = []
        for element in sorted(unique_elements):
            color = ATOM_COLORS.get(element, (0.5, 0.5, 0.5))
            legend_elements.append(plt.Line2D([0], [0], marker='o', color='w', 
                                            markerfacecolor=color, markersize=8, label=element))
        
        if len(unique_elements) > 1:
            ax.legend(handles=legend_elements, loc='upper left', bbox_to_anchor=(0, 1))
        
        # Улучшаем производительность
        ax.set_facecolor('white')
        fig.tight_layout()
        
        return fig, ax
    
    def get_molecule_info(self) -> Dict:
        """
        Возвращает информацию о молекуле
        """
        elements = list(set(atom[0] for atom in self.atoms))
        return {
            'atom_count': len(self.atoms),
            'bond_count': len(self.bonds),
            'elements': elements,
            'has_bonds': len(self.bonds) > 0,
            'element_count': len(elements)
        }


def visualize_molecule_file(file_path: str):
    """
    Универсальная функция для визуализации молекулы из файла
    Возвращает (fig, ax) вместо только fig
    """
    visualizer = MoleculeVisualizer()
    success = False
    file_ext = os.path.splitext(file_path)[1].lower()
    
    if file_ext == '.mol':
        success = visualizer.parse_mol_file(file_path)
    elif file_ext == '.mop':
        success = visualizer.parse_mop_file(file_path)
    elif file_ext == '.out':
        success = visualizer.parse_out_file(file_path)
    
    if success:
        title = f"Молекула: {os.path.basename(file_path)}"
        return visualizer.visualize(title)
    else:
        print(f"Failed to parse file: {file_path}")
        return None, None