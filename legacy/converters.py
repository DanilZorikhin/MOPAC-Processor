import os
from typing import List, Tuple

def read_mol_atoms(path: str):
    """
    Читает атомы из MOL (V2000).
    Возвращает список: [(atom, x, y, z), ...]
    """

    atoms = []

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    if len(lines) < 4:
        return atoms

    # Counts line (V2000)
    try:
        count_line = lines[3]
        atom_count = int(count_line[:3].strip())

        start = 4
        end = start + atom_count

        for line in lines[start:end]:
            x = float(line[0:10].strip())
            y = float(line[10:20].strip())
            z = float(line[20:30].strip())
            atom = line[31:34].strip()

            atoms.append((atom, x, y, z))

        return atoms

    except Exception:
        pass

    # fallback
    for line in lines:
        parts = line.split()
        if len(parts) >= 4:
            try:
                x = float(parts[0])
                y = float(parts[1])
                z = float(parts[2])
                atom = parts[3]
                atoms.append((atom, x, y, z))
            except:
                pass

    return atoms

def read_atoms_from_file(path: str) -> List[Tuple[str, float, float, float]]:
    """
    Универсальная функция для чтения атомов из файла
    Поддерживает .mol и .cif форматы
    """
    ext = os.path.splitext(path)[1].lower()
    
    if ext == '.mol':
        return read_mol_atoms(path)
    elif ext == '.cif':
        try:
            from legacy.cif_reader import read_cif_atoms
            return read_cif_atoms(path)
        except ImportError:
            # Fallback для тестирования
            try:
                from cif_reader import read_cif_atoms
                return read_cif_atoms(path)
            except ImportError:
                raise ValueError("Поддержка .cif файлов не установлена. Убедитесь, что файл cif_reader.py находится в доступном пути.")
    else:
        raise ValueError(f"Неподдерживаемый формат файла: {ext}. Поддерживаются только .mol и .cif")


def convert_file(
    input_path: str,
    output_dir: str,
    mode: str,
    charge: int,
    include_charge: bool,
    custom_params: str,
    title: str
) -> str:
    """
    Универсальная функция конвертации .mol или .cif в .mop
    """
    # Читаем атомы в зависимости от расширения файла
    atoms = read_atoms_from_file(input_path)
    
    if not atoms:
        raise ValueError(f"Не удалось прочитать атомы из {input_path}")
    
    # Строим заголовок и генерируем текст (используем существующие функции)
    header = build_header_line(mode, charge, include_charge, custom_params)
    flag = get_coord_flag(mode)
    mop_text = generate_mop_text(atoms, header, title, flag)
    
    # Сохраняем файл
    basename = os.path.splitext(os.path.basename(input_path))[0]
    out_path = os.path.join(output_dir, basename + ".mop")
    
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(mop_text)
    
    return out_path
# -------------------------------------------------------------------
# Форматирование атома
# -------------------------------------------------------------------
def format_atom(atom, x, y, z, flag):
    return (
        f"   {atom:<2s}"
        f"{x:15.5f}"
        f"{flag:16d}"
        f"{y:15.5f}"
        f"{flag:16d}"
        f"{z:15.5f}"
        f"{flag:16d}"
    )


def build_header_line(mode: str, charge: int, include_charge: bool, custom_params: str):
    """
    Формирует 1 строку файла .mop корректно.
    """

    parts = []

    if include_charge:
        parts.append(f"CHARGE={charge}")

    if custom_params.strip():
        parts.append(custom_params.strip())

    if mode == "frequencies":
        parts.append("FORCE PM7")
    else:
        parts.append("PM7")

    return " ".join(parts)


def get_coord_flag(mode: str):
    """
    Режим → флаг между координатами
    """
    if mode == "single_point":
        return 0
    else:
        return 1


def generate_mop_text(atoms, header_line: str, title: str, coord_flag: int):
    lines = [header_line, title, ""]

    for atom, x, y, z in atoms:
        lines.append(format_atom(atom, x, y, z, coord_flag))

    return "\n".join(lines) + "\n"


def convert_mol_file(
    input_path: str,
    output_dir: str,
    mode: str,
    charge: int,
    include_charge: bool,
    custom_params: str,
    title: str
):
    """
    Основная точка входа.
    Конвертирует MOL → MOP
    Сейчас использует универсальную функцию для совместимости
    """
    return convert_file(input_path, output_dir, mode, charge, include_charge, custom_params, title)
