
# Genereator-For-Detection

Генератор синтетических изображений для детекции текста в комиксах. Создаёт изображения со стилизованными текстовыми панелями (как в комиксах) и аннотациями для обучения моделей компьютерного зрения.

## Пример сгенерированного изображения
<img width="173" height="88" alt="jaws-comic-pro-jy_3" src="https://github.com/user-attachments/assets/b9df9ec8-381a-47e9-b453-d8bc872bcd1b" />

## Возможности

- Генерация изображений с текстом на фоне рисунков (из указанной директории)
- Случайные комикс-шрифты из папки `font/`
- Адаптивный размер панели под текст
- Автоматическая расстановка пунктуации и регистра
- Случайные параметры: размер шрифта, скругление углов, padding, качество JPEG
- Word-level аннотации (LabelMe JSON или текстовые caption)
- Поддержка all-caps шрифтов
- Вариант с квадратными скобками `[ ]` вокруг случайного слова
- Вариант с жирным (bold) начертанием

## Версии генераторов

### `main.py` — Основная версия

- Использует все доступные шрифты из папки `font/`
- Создаёт word-level аннотации в формате **LabelMe JSON** (каждое слово — отдельный прямоугольник)
- Генерирует до 10 000 изображений
- Выходные файлы: `{font_name}_{i}.jpg` + `{font_name}_{i}.json`

### `generate_captioned_bracked.py` — Версия со скобками

- Использует **только 3 шрифта**: `jaws-comic-pro-jy.ttf`, `v_CCAstroCity_Int_v1.01.ttf`, `v_CCAstroCity_Int_Dbld_v1.01.ttf`
- Добавляет квадратные скобки `[ ]` к одному случайному слову в тексте
- Для all-caps шрифтов переводит текст в uppercase
- Создаёт текстовые caption (`.txt`) с расстановкой переносов строк как на изображении
- Не создаёт LabelMe JSON
- До 1 500 изображений
- Выходные файлы: `{font_name}_{i}.jpg` + `{font_name}_{i}.txt`

### `mainBold.py` — Версия с жирным шрифтом

- Выделяет 2–4 случайных слова жирным начертанием (наклон + множественная отрисовка)
- Создаёт текстовые caption (`.txt`) с HTML-тегами `<b>` для жирных слов
- Минимальный размер выходного изображения — 200×150 px
- Выходные файлы: `{font_name}_{i}.jpg` + `{font_name}_{i}.txt`

## Установка

```bash
pip install Pillow numpy
```

## Использование

1. Укажите пути в `main()`:
   - `book_path` — путь к текстовому файлу (книга/статья)
   - `font_dir` — папка со шрифтами
   - `bg_dir` — папка с фоновыми изображениями
   - `output_dir` — папка для результатов

2. Запустите:
```bash
python main.py
# или
python generate_captioned_bracked.py
# или
python mainBold.py
```

## Формат выходных данных

### LabelMe JSON (`main.py`)

```json
{
  "version": "5.8.1",
  "shapes": [
    {
      "label": "Hello",
      "points": [[x0, y0], [x1, y1]],
      "shape_type": "rectangle"
    }
  ],
  "imagePath": "font_name_0.jpg",
  "imageHeight": 200,
  "imageWidth": 300
}
```

### Текстовый caption (`generate_captioned_bracked.py`)

```
The [quick] brown fox jumps over the lazy dog
```

### Текстовый caption (`mainBold.py`)

```
The <b>quick brown</b> fox jumps over the <b>lazy</b> dog
```

## Конфигурация

Основные константы (настраиваются в начале каждого скрипта):

| Константа | Описание | Значение по умолчанию |
|-----------|----------|----------------------|
| `MAX_IMAGES` | Максимальное количество изображений | 10000 / 1500 |
| `IMAGE_SIZE` | Размер фонового изображения | (512, 512) |
| `MIN_BOX_SIZE` | Минимальный размер панели | (100, 60) |
| `MAX_BOX_SIZE` | Максимальный размер панели | (400, 300) |
| `PANEL_CORNER_RADIUS` | Диапазон скругления углов | (5, 15) |
| `BACKGROUND_PADDING` | Диапазон отступа при обрезке | (5, 15) |
| `LINE_SPACING_MULTIPLIER` | Множитель межстрочного интервала | (1.1, 1.3) |

## Шрифты

Папка `font/` содержит комикс-шрифты:

- `ccmeanwhile-bold.otf` — жирный комикс-шрифт
- `jaws-comic-pro-jy.ttf` — all-caps комикс-шрифт
- `NachlieliCLM-Bold.otf` — жирный ивритский шрифт
- `NachlieliCLM-BoldOblique.otf` — жирный наклонный ивритский шрифт
- `NachlieliCLM-Light.otf` — светлый ивритский шрифт
- `NachlieliCLM-LightOblique.otf` — светлый наклонный ивритский шрифт
- `TCCM____.TTF` — комикс-шрифт
- `v_CCAstroCity_Int_v1.01.ttf` — all-caps шрифт
- `v_CCAstroCity_Int_Dbld_v1.01.ttf` — all-caps двойной контур
- `v_ccmeanwhile-regular1.ttf` — обычный комикс-шрифт
- `v_SmackAttackBB_v1.6.ttf` — декоративный шрифт
