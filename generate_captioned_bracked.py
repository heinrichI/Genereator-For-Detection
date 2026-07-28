import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math

# Константы
MAX_IMAGES = 1500
# Шрифты, которые рисуют только заглавные буквы — для них текст нужно приводить к uppercase
ALL_CAPS_FONTS = {'jaws-comic-pro-jy.ttf', 'v_CCAstroCity_Int_v1.01.ttf', 'v_CCAstroCity_Int_Dbld_v1.01.ttf'}
PANEL_MARGIN = (5, 10, 5, 10)  # left, top, right, bottom
ELLIPSE_MARGIN = (8, 12, 8, 12)
BACKGROUND_PADDING = (5, 15)  # min, max padding
IMAGE_SIZE = (512, 512)  # Начальный размер изображений
TEXT_COLOR = (0, 0, 0)
MIN_BOX_SIZE = (100, 60)  # Минимальные размеры панели/пузыря
MAX_BOX_SIZE = (400, 300)  # Максимальные размеры панели/пузыря
PANEL_CORNER_RADIUS = (5, 15)
BLOB_AMPLITUDE = (5, 15)
BLOB_FREQUENCY = (3, 8)
LINE_SPACING_MULTIPLIER = (1.1, 1.3)  # Множитель межстрочного интервала


def load_fonts(font_dir):
    fonts = []
    if os.path.exists(font_dir):
        for root, dirs, files in os.walk(font_dir):
            for file in files:
                if file.lower().endswith(('.ttf', '.otf', '.fon', '.pfb')):
                    fonts.append(os.path.join(root, file))
    return fonts if fonts else [None]


def load_backgrounds(bg_dir):
    backgrounds = []
    if os.path.exists(bg_dir):
        for root, dirs, files in os.walk(bg_dir):
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    backgrounds.append(os.path.join(root, file))
    return backgrounds if backgrounds else [os.path.join(bg_dir, "default_bg.jpg")]


def create_panel(size, corner_radius):
    """Создает прямоугольную панель"""
    size = (int(size[0]), int(size[1]))
    corner_radius = int(corner_radius)
    
    panel = Image.new('RGBA', size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(panel)
    
    draw.rounded_rectangle(
        [0, 0, size[0]-1, size[1]-1],
        radius=corner_radius,
        fill=(255, 255, 255, 255),
        outline=(100, 100, 100, 255)
    )
    
    return panel


def add_punctuation(text: str) -> str:
    """Adds a random punctuation mark/string to the input text with 70% probability."""
    if random.random() < 0.7:
        if random.random() < 0.1:
            transformation = random.choice(["double_first", "add_quotes"])
            if transformation == "double_first":
                text = f'{text[0]}-{text}'
            elif transformation == "add_quotes":
                text = f'"{text}'
        else:
            punctuation_options = [",", ".", "!", "?", "?!", "...", "...!", "/", "--", "!\""]
            chosen_punctuation = random.choice(punctuation_options)
            text = f"{text}{chosen_punctuation}"
    
    return text


def add_random_brackets(text: str) -> str:
    """
    Оборачивает одно случайное слово в тексте квадратными скобками [ ],
    сохраняя переносы строк.
    Пример: "The quick\nbrown fox" -> "The [quick]\nbrown fox"
    """
    lines = text.split('\n')
    all_words = text.split()
    if not all_words:
        return text
    
    # Выбираем случайное слово среди всех слов в тексте
    total_words = len(all_words)
    target_idx = random.randint(0, total_words - 1)
    
    # Проходим по строкам и находим, в какой строке и на какой позиции целевое слово
    word_counter = 0
    result_lines = []
    bracket_added = False
    
    for line in lines:
        words = line.split()
        if not words:
            result_lines.append(line)
            continue
        
        if not bracket_added:
            # Проверяем, есть ли целевое слово в этой строке
            line_word_count = len(words)
            if word_counter + line_word_count > target_idx:
                # Целевое слово в этой строке
                local_idx = target_idx - word_counter
                words[local_idx] = f"[{words[local_idx]}]"
                bracket_added = True
            
            word_counter += line_word_count
        
        result_lines.append(' '.join(words))
    
    # Если по какой-то причине скобка не добавлена (например, пустые строки),
    # добавляем в последнюю непустую строку
    if not bracket_added:
        for i in range(len(result_lines) - 1, -1, -1):
            if result_lines[i].strip():
                rev_words = result_lines[i].split()
                rev_words[-1] = f"[{rev_words[-1]}]"
                result_lines[i] = ' '.join(rev_words)
                break
    
    return '\n'.join(result_lines)


def get_font_line_height(font, sample_words=None):
    """
    Вычисляет оптимальную высоту строки для шрифта.
    Использует реальные размеры текста, а не метаданные шрифта.
    """
    test_strings = ["Hg", "Ay", "Qp", "Áý", "HELLO", "hello"]
    
    if sample_words:
        test_strings.extend(sample_words[:5])
    
    max_height = 0
    for test in test_strings:
        try:
            bbox = font.getbbox(test)
            height = bbox[3] - bbox[1]
            max_height = max(max_height, height)
        except:
            pass
    
    if max_height <= 0:
        try:
            ascent, descent = font.getmetrics()
            max_height = ascent + descent
        except:
            max_height = 20
    
    return max_height


def calculate_text_layout(text, font, max_line_width, margin, line_spacing_mult=1.2):
    """
    Рассчитывает расположение слов и итоговый размер текстового блока.
    """
    words = text.split()
    if not words:
        return [], margin[0] + margin[2], margin[1] + margin[3]
    
    base_line_height = get_font_line_height(font, words)
    line_height_with_spacing = int(base_line_height * line_spacing_mult)
    
    word_layouts = []
    cur_x = margin[0]
    cur_y = margin[1]
    current_line_num = 0
    max_x = 0
    
    random.seed()
    
    for i, word in enumerate(words):
        processed_word = add_punctuation(word)
        
        bbox = font.getbbox(processed_word)
        w_w = bbox[2] - bbox[0]
        
        if cur_x + w_w > max_line_width + margin[0] and cur_x > margin[0]:
            cur_x = margin[0]
            current_line_num += 1
            cur_y = margin[1] + current_line_num * line_height_with_spacing
        
        word_layouts.append({
            'word': processed_word,
            'original_word': word,
            'x': cur_x,
            'y': int(cur_y),
            'width': w_w,
            'height': base_line_height,
            'original_bbox': bbox
        })
        
        max_x = max(max_x, cur_x + w_w)
        
        try:
            bbox_space = font.getbbox(' ')
            space_w = bbox_space[2] - bbox_space[0]
            if space_w <= 0:
                space_w = max(3, w_w // 5)
        except:
            space_w = 5
        
        cur_x += w_w + space_w
    
    total_height = margin[1] + current_line_num * line_height_with_spacing + base_line_height + margin[3]
    total_width = max_x + margin[2]
    
    return word_layouts, int(total_width), int(total_height)


def place_container_adaptive(bg, bg_size, text, font_path, margin):
    """
    Создаёт панель адаптивного размера под текст.
    """
    container_type = 'panel'
    
    try:
        font_size = random.randint(18, 26)
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except:
        font = ImageFont.load_default()
    
    max_line_width = random.randint(
        max(80, MIN_BOX_SIZE[0] - margin[0] - margin[2]),
        min(MAX_BOX_SIZE[0] - margin[0] - margin[2], bg_size[0] - 60)
    )
    
    line_spacing_mult = random.uniform(*LINE_SPACING_MULTIPLIER)
    
    word_layouts, text_width, text_height = calculate_text_layout(
        text, font, max_line_width, margin, line_spacing_mult
    )
    
    if not word_layouts:
        return None, None, None, margin, [], font
    
    panel_width = max(MIN_BOX_SIZE[0], min(text_width, MAX_BOX_SIZE[0], bg_size[0] - 40))
    panel_height = max(MIN_BOX_SIZE[1], min(text_height, MAX_BOX_SIZE[1], bg_size[1] - 40))
    
    max_x = bg_size[0] - panel_width - 20
    max_y = bg_size[1] - panel_height - 20
    
    if max_x < 20 or max_y < 20:
        return None, None, None, margin, [], font
    
    x = random.randint(20, max_x)
    y = random.randint(20, max_y)
    
    corner_radius = random.randint(*PANEL_CORNER_RADIUS)
    container = create_panel((panel_width, panel_height), corner_radius)
    
    container_points = [
        (x, y),
        (x + panel_width, y),
        (x + panel_width, y + panel_height),
        (x, y + panel_height)
    ]
    
    rect = (x, y, panel_width, panel_height)
    bg.paste(container, (x, y), container)
    
    return container_type, container_points, rect, margin, word_layouts, font


def draw_words_from_layout(bg, container_points, word_layouts, font):
    """
    Отрисовывает слова по заранее рассчитанной раскладке.
    """
    int_pts = [(int(px), int(py)) for px, py in container_points]
    x0 = min(p[0] for p in int_pts)
    y0 = min(p[1] for p in int_pts)
    
    word_bboxes = []
    
    for layout in word_layouts:
        word = layout['word']
        w_x = layout['x']
        w_y = layout['y']
        w_w = layout['width']
        w_h = layout['height']
        original_bbox = layout['original_bbox']
        
        word_img = Image.new('RGBA', (w_w, w_h), (0, 0, 0, 0))
        word_draw = ImageDraw.Draw(word_img)
        
        text_top = original_bbox[1]
        text_height = original_bbox[3] - original_bbox[1]
        
        y_offset = (w_h - text_height) // 2 - text_top
        x_offset = -original_bbox[0] if original_bbox[0] < 0 else 0
        
        word_draw.text((x_offset, y_offset), word, fill=TEXT_COLOR, font=font)
        
        bg.paste(word_img, (x0 + w_x, y0 + w_y), word_img)
        
        word_bboxes.append({
            'word': word,
            'bbox': [w_x, w_y, w_x + w_w, w_y + w_h]
        })
    
    return bg, word_bboxes


def crop_to_container(image, container_points, padding):
    """Обрезает изображение по контуру контейнера"""
    int_points = [(int(p[0]), int(p[1])) for p in container_points]
    
    x1 = min(p[0] for p in int_points) - padding
    y1 = min(p[1] for p in int_points) - padding
    x2 = max(p[0] for p in int_points) + padding
    y2 = max(p[1] for p in int_points) + padding
    
    x1 = max(0, int(round(x1)))
    y1 = max(0, int(round(y1)))
    x2 = min(image.width, int(round(x2)))
    y2 = min(image.height, int(round(y2)))
    
    return image.crop((x1, y1, x2, y2)), x1, y1


def main():
    # Конфигурация
    book_path = "j:/Comic translate/Generation/Catwoman 2 - Tiger Hunt (Lynn Abbey, Robert Asprin).txt"
    font_dir = "j:/Comic translate/Generation/Genereator-For-Detection/font"
    bg_dir = "j:/Comic translate/comic-ocr/data/drawings"
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    
    # Только указанные шрифты
    allowed_fonts = ['jaws-comic-pro-jy.ttf', 'v_CCAstroCity_Int_v1.01.ttf', 'v_CCAstroCity_Int_Dbld_v1.01.ttf']
    all_fonts = load_fonts(font_dir) or [None]
    font_paths = [f for f in all_fonts if f and os.path.basename(f) in allowed_fonts] or [None]
    backgrounds = load_backgrounds(bg_dir) or [os.path.join(bg_dir, "default_bg.jpg")]
    
    # Чтение книги (с сохранением переносов строк)
    try:
        with open(book_path, 'r') as f:
            book_text = f.read()
    except:
        book_text = "Пример текста для генерации изображений."
    
    # Разделяем текст на строки, каждую длинную строку разбиваем на короткие чанки
    text_parts = []
    lines = book_text.split('\n')
    non_empty_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            non_empty_lines.append(stripped)
    
    for line in non_empty_lines:
        words = line.split()
        chunk_size = random.randint(5, 15)
        for i in range(0, len(words), chunk_size):
            text_parts.append(' '.join(words[i:i+chunk_size]))
            chunk_size = random.randint(5, 15)
    
    text_parts = text_parts[:MAX_IMAGES]
    
    for i, text in enumerate(text_parts):
        print(f"Создаем изображение {i+1}/{len(text_parts)}")
        
        # Добавляем скобки [ ] к одному случайному слову
        text_with_brackets = add_random_brackets(text)
        
        # Загрузка фона
        try:
            bg_path = random.choice(backgrounds)
            bg = Image.open(bg_path).resize(IMAGE_SIZE, Image.LANCZOS)
        except:
            bg = Image.new('RGB', IMAGE_SIZE, (230, 230, 230))
        
        font_path = random.choice(font_paths)
        # Если шрифт рисует только заглавные — переводим текст в uppercase
        if os.path.basename(font_path) in ALL_CAPS_FONTS:
            text_with_brackets = text_with_brackets.upper()
        margin = PANEL_MARGIN
        
        # Создаём адаптивный контейнер
        try:
            result = place_container_adaptive(bg, IMAGE_SIZE, text_with_brackets, font_path, margin)
            container_type, container_points, rect, margin, word_layouts, font = result
            
            if container_points is None or not word_layouts:
                print('Не удалось создать контейнер или пустой текст')
                continue
                
        except Exception as e:
            print(f"Ошибка создания контейнера: {str(e)}")
            continue
        
        # Отрисовываем слова
        try:
            bg, word_bboxes = draw_words_from_layout(bg, container_points, word_layouts, font)
            
            if not word_bboxes:
                print('Без текста')
                continue
                
        except Exception as e:
            print(f"Ошибка рисования текста: {str(e)}")
            continue
        
        # Обрезаем изображение
        try:
            padding = random.randint(*BACKGROUND_PADDING)
            cropped, offset_x, offset_y = crop_to_container(bg, container_points, padding)
        except Exception as e:
            print(f"Ошибка обрезки: {str(e)}")
            continue
        
        # Сохраняем изображение
        font_name = os.path.splitext(os.path.basename(font_path))[0] if font_path else "default"
        base_filename = f"{font_name}_{i}"
        img_path = os.path.join(output_dir, f"{base_filename}.jpg")
        
        try:
            cropped.save(img_path, quality=random.randint(20, 100), optimize=True)
        except:
            print("Ошибка сохранения изображения")
            continue
        
        # Восстанавливаем текст с переносами строк по реальной раскладке (как на изображении)
        # Используем word (обработанное add_punctuation), чтобы caption совпадал с текстом на картинке
        # Отбираем только слова, которые поместились в панель (по высоте)
        if word_layouts and rect:
            panel_height = rect[3]  # высота панели
            visible_layouts = [wl for wl in word_layouts if wl['y'] + wl['height'] <= panel_height]
            
            if visible_layouts:
                wrapped_lines = []
                current_line_words = [visible_layouts[0]['word']]
                for j in range(1, len(visible_layouts)):
                    if visible_layouts[j]['y'] != visible_layouts[j-1]['y']:
                        wrapped_lines.append(' '.join(current_line_words))
                        current_line_words = [visible_layouts[j]['word']]
                    else:
                        current_line_words.append(visible_layouts[j]['word'])
                wrapped_lines.append(' '.join(current_line_words))
                wrapped_text = '\n'.join(wrapped_lines)
            else:
                wrapped_text = text_with_brackets
        else:
            wrapped_text = text_with_brackets
        
        # Записываем подпись в отдельный файл для каждого изображения
        captions_path = os.path.join(output_dir, f"{base_filename}.txt")
        with open(captions_path, 'w', encoding='utf-8') as captions_file:
            captions_file.write(f"{wrapped_text}\n")


if __name__ == "__main__":
    main()