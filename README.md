*Font Renamer Utility (TTF/OTF)*

[Python 3.6+] | [MIT License]

Утилита для переименования файлов шрифтов | Font renaming utility | Utilidad para renombrar fuentes

––––––––––––––––––––––––––––––––––––––––––––––––––

*Выберите язык / Choose language / Elegir idioma:*

• #English
• #Русский
• #Español

––––––––––––––––––––––––––––––––––––––––––––––––––

*#English*

*Description*
Font Renamer recursively scans a selected folder for .ttf and .otf files, extracts font family, version and style (e.g. Regular, Bold) using fontTools, and creates a copy with new name:

`Family_Version_Style.extension`

Spaces → underscores, unsafe characters (`; : & $ # @` etc.) → `_`. Duplicate names get a numeric suffix (`_1`, `_2`...).

After copying you can *keep* or *permanently delete* the original files (bypasses Recycle Bin).

*Requirements*
- Python 3.6+
- Libraries: PyQt5, fonttools

*Installation*
1. Download the script:
   `font_renamer_eng.py`
2. Install dependencies:
   `pip install PyQt5 fonttools`

*Usage*
Run: `python font_renamer_eng.py`
- Click *Browse* → select folder with fonts.
- Choose delete mode (*NO* by default).
- Click *Start Processing*.

*Features*
▪ Recursive scan of subfolders.
▪ Safe Windows 11 compatible filenames.
▪ Automatic duplicate handling.
▪ Multithreaded – GUI never freezes.
▪ Real‑time log with timestamps and ETA.
▪ Final statistics (copies, errors, deletions, time).

*Notes*
- Only .ttf and .otf (case‑insensitive).
- Corrupted fonts are skipped (error logged).
- Family name truncated to 50 chars, version to 30, style to 40.
- Deletion is *permanent* – use with caution.

––––––––––––––––––––––––––––––––––––––––––––––––––

*#Русский*

*Описание*
Переименователь шрифтов рекурсивно обходит папку, находит .ttf и .otf, извлекает название семейства, версию и стиль (Regular, Bold) через fontTools и создаёт копию с именем:

`Семейство_Версия_Стиль.расширение`

Пробелы → подчёркивания, небезопасные символы (`; : & $ # @` и др.) → `_`. При конфликте имени добавляется суффикс (`_1`, `_2`...).

После копирования можно *оставить* или *безвозвратно удалить* оригиналы (минуя корзину).

*Требования*
- Python 3.6+
- Библиотеки: PyQt5, fonttools

*Установка*
1. Скачайте скрипт:
   `font_renamer_rus.py`
2. Установите зависимости:
   `pip install PyQt5 fonttools`

*Запуск*
Выполните: `python font_renamer_rus.py`
- Нажмите *Обзор* → выберите папку со шрифтами.
- Выберите режим удаления (*Нет* по умолчанию).
- Нажмите *Запустить обработку*.

*Возможности*
▪ Рекурсивный обход подпапок.
▪ Безопасные имена для Windows 11.
▪ Автоматическое разрешение конфликтов.
▪ Фоновая обработка – интерфейс не зависает.
▪ Лог с временными метками и ETA.
▪ Финальная статистика (успешно, ошибки, удаления, время).

*Примечания*
- Обрабатываются только .ttf и .otf (регистр не важен).
- Повреждённые шрифты пропускаются (ошибка в лог).
- Название семейства урезается до 50 символов, версии до 30, стиля до 40.
- Удаление *необратимо* – используйте осторожно.

––––––––––––––––––––––––––––––––––––––––––––––––––

*#Español*

*Descripción*
Renombrador de fuentes recorre recursivamente la carpeta, busca archivos .ttf y .otf, extrae nombre de familia, versión y estilo (p.ej. Regular, Bold) mediante fontTools y crea una copia con el nombre:

`Familia_Versión_Estilo.extensión`

Los espacios → guiones bajos, caracteres no seguros (`; : & $ # @` etc.) → `_`. Si el nombre ya existe, se añade sufijo numérico (`_1`, `_2`...).

Después de copiar puede *conservar* o *eliminar permanentemente* los originales (no van a la Papelera).

*Requisitos*
- Python 3.6+
- Bibliotecas: PyQt5, fonttools

*Instalación*
1. Descargue el script:
   `font_renamer_esp.py`
2. Instale dependencias:
   `pip install PyQt5 fonttools`

*Uso*
Ejecute: `python font_renamer_esp.py`
- Pulse *Elegir* → seleccione la carpeta con fuentes.
- Elija modo de eliminación (*No* por defecto).
- Pulse *Iniciar procesamiento*.

*Características*
▪ Escaneo recursivo de subcarpetas.
▪ Nombres seguros para Windows 11.
▪ Manejo automático de duplicados.
▪ Procesamiento en segundo plano – interfaz no se bloquea.
▪ Registro (log) con marcas de tiempo y tiempo restante.
▪ Estadísticas finales (copias, errores, eliminaciones, tiempo).

*Notas*
- Solo se procesan .ttf y .otf (sin distinción mayúsculas).
- Fuentes dañadas se omiten (error en el log).
- Nombre de familia truncado a 50 caracteres, versión a 30, estilo a 40.
- La eliminación es *permanente* – utilice con precaución.

––––––––––––––––––––––––––––––––––––––––––––––––––

*Licencia*: MIT
*Autor*: Petrovich (2026)
*Contribuciones*: sugerencias bienvenidas (issues / pull requests)
