import os
import json
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import io
import base64

# Константы
MAX_IMAGES = 10000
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
    
    if random.random() < 0.7:
        text = text.upper()
    return text


def get_font_line_height(font, sample_words=None):
    """
    Вычисляет оптимальную высоту строки для шрифта.
    Использует реальные размеры текста, а не метаданные шрифта.
    """
    # Тестируем на типичных символах
    test_strings = ["Hg", "Ay", "Qp", "Áý", "HELLO", "hello"]
    
    if sample_words:
        # Добавляем реальные слова из текста
        test_strings.extend(sample_words[:5])
    
    max_height = 0
    for test in test_strings:
        try:
            bbox = font.getbbox(test)
            height = bbox[3] - bbox[1]
            max_height = max(max_height, height)
        except:
            pass
    
    # Fallback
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
    
    Args:
        text: текст для размещения
        font: объект шрифта
        max_line_width: максимальная ширина строки (без учёта margin)
        margin: (left, top, right, bottom)
        line_spacing_mult: множитель межстрочного интервала (1.0 = без отступа)
    
    Returns:
        word_layouts: список словарей с информацией о каждом слове
        total_width: итоговая ширина текстового блока
        total_height: итоговая высота текстового блока
    """
    words = text.split()
    if not words:
        return [], margin[0] + margin[2], margin[1] + margin[3]
    
    # Предварительно обрабатываем слова для расчёта высоты
    processed_words = [add_punctuation(w) for w in words]
    
    # Получаем высоту строки на основе реальных слов
    base_line_height = get_font_line_height(font, processed_words)
    line_height_with_spacing = int(base_line_height * line_spacing_mult)
    
    word_layouts = []
    cur_x = margin[0]
    cur_y = margin[1]
    current_line_num = 0
    max_x = 0
    
    # Сбрасываем random seed для воспроизводимости пунктуации
    # (уже обработали выше, теперь используем те же слова)
    random.seed()  # Сброс для дальнейшей случайности
    
    for i, word in enumerate(words):
        # Используем заранее обработанное слово для консистентности высоты
        # но генерируем новое для вариативности
        processed_word = add_punctuation(word)
        
        bbox = font.getbbox(processed_word)
        w_w = bbox[2] - bbox[0]
        
        # Проверяем, нужен ли перенос строки
        if cur_x + w_w > max_line_width + margin[0] and cur_x > margin[0]:
            cur_x = margin[0]
            current_line_num += 1
            cur_y = margin[1] + current_line_num * line_height_with_spacing
        
        word_layouts.append({
            'word': processed_word,
            'x': cur_x,
            'y': int(cur_y),
            'width': w_w,
            'height': base_line_height,
            'original_bbox': bbox
        })
        
        max_x = max(max_x, cur_x + w_w)
        
        # Ширина пробела
        try:
            bbox_space = font.getbbox(' ')
            space_w = bbox_space[2] - bbox_space[0]
            if space_w <= 0:
                space_w = max(3, w_w // 5)
        except:
            space_w = 5
        
        cur_x += w_w + space_w
    
    # Итоговые размеры
    total_height = margin[1] + current_line_num * line_height_with_spacing + base_line_height + margin[3]
    total_width = max_x + margin[2]
    
    return word_layouts, int(total_width), int(total_height)


def place_container_adaptive(bg, bg_size, text, font_path, margin):
    """
    Создаёт панель адаптивного размера под текст.
    """
    container_type = 'panel'
    
    # Загружаем шрифт
    try:
        font_size = random.randint(18, 26)
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except:
        font = ImageFont.load_default()
    
    # Максимальная ширина строки
    max_line_width = random.randint(
        max(80, MIN_BOX_SIZE[0] - margin[0] - margin[2]),
        min(MAX_BOX_SIZE[0] - margin[0] - margin[2], bg_size[0] - 60)
    )
    
    # Случайный множитель межстрочного интервала
    line_spacing_mult = random.uniform(*LINE_SPACING_MULTIPLIER)
    
    # Рассчитываем раскладку текста
    word_layouts, text_width, text_height = calculate_text_layout(
        text, font, max_line_width, margin, line_spacing_mult
    )
    
    if not word_layouts:
        return None, None, None, margin, [], font
    
    # Размер панели
    panel_width = max(MIN_BOX_SIZE[0], min(text_width, MAX_BOX_SIZE[0], bg_size[0] - 40))
    panel_height = max(MIN_BOX_SIZE[1], min(text_height, MAX_BOX_SIZE[1], bg_size[1] - 40))
    
    # Позиция панели
    max_x = bg_size[0] - panel_width - 20
    max_y = bg_size[1] - panel_height - 20
    
    if max_x < 20 or max_y < 20:
        return None, None, None, margin, [], font
    
    x = random.randint(20, max_x)
    y = random.randint(20, max_y)
    
    # Создаём панель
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
        
        # Размер изображения слова
        word_img = Image.new('RGBA', (w_w, w_h), (0, 0, 0, 0))
        word_draw = ImageDraw.Draw(word_img)
        
        # Вычисляем смещения для корректной отрисовки
        text_top = original_bbox[1]
        text_height = original_bbox[3] - original_bbox[1]
        
        # Вертикальное выравнивание по базовой линии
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


def create_labelme_annotation_wordwise(image_path, word_bboxes, offset_x, offset_y,
                                       new_width, new_height,
                                       container_min_x, container_min_y):
    """Build a LabelMe JSON that contains one shape per word."""
    shapes = []
    for entry in word_bboxes:
        word_x0, word_y0, word_x1, word_y1 = entry['bbox']
        points = [
            [container_min_x + word_x0, container_min_y + word_y0], 
            [container_min_x + word_x1 - 1, container_min_y + word_y1 - 1]
        ]

        shapes.append({
            "label": entry['word'],
            "points": points,
            "group_id": None,
            "description": "",
            "shape_type": "rectangle",
            "flags": {},
            "mask": None
        })

    return {
        "version": "5.8.1",
        "flags": {},
        "shapes": shapes,
        "imagePath": os.path.basename(image_path),
        "imageData": None,
        "imageHeight": new_height,
        "imageWidth": new_width
    }


def main():
    # Конфигурация
    book_path = "j:/Comic translate/Generation/Catwoman 2 - Tiger Hunt (Lynn Abbey, Robert Asprin).txt"
    font_dir = "j:/Comic translate/Generation/Genereator-For-Detection/font"
    bg_dir = "j:/Comic translate/comic-ocr/data/drawings"
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    
    font_paths = load_fonts(font_dir) or [None]
    backgrounds = load_backgrounds(bg_dir) or [os.path.join(bg_dir, "default_bg.jpg")]
    
    # Чтение книги
    try:
        with open(book_path, 'r') as f:
            book_text = f.read().replace('\n', ' ')
    except:
        book_text = "Пример текста для генерации изображений."
    
    # Разделяем текст
    text_parts = []
    words = book_text.split()
    chunk_size = random.randint(5, 15)
    for i in range(0, len(words), chunk_size):
        text_parts.append(' '.join(words[i:i+chunk_size]))
        chunk_size = random.randint(5, 15)
    
    text_parts = text_parts[:MAX_IMAGES]
    
    for i, text in enumerate(text_parts):
        print(f"Создаем изображение {i+1}/{len(text_parts)}")
        
        # Загрузка фона
        try:
            bg_path = random.choice(backgrounds)
            bg = Image.open(bg_path).resize(IMAGE_SIZE, Image.LANCZOS)
        except:
            bg = Image.new('RGB', IMAGE_SIZE, (230, 230, 230))
        
        font_path = random.choice(font_paths)
        margin = PANEL_MARGIN
        
        # Создаём адаптивный контейнер
        try:
            result = place_container_adaptive(bg, IMAGE_SIZE, text, font_path, margin)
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
        img_path = os.path.join(output_dir, f"{font_name}_{i}.jpg")
        
        try:
            cropped.save(img_path, quality=random.randint(20, 100), optimize=True)
        except:
            print("Ошибка сохранения изображения")
            continue
        
        # Создаём аннотацию
        try:
            container_min_x = min(p[0] for p in container_points) - offset_x
            container_min_y = min(p[1] for p in container_points) - offset_y

            annotation = create_labelme_annotation_wordwise(
                img_path,
                word_bboxes,
                offset_x,
                offset_y,
                cropped.width,
                cropped.height,
                container_min_x,
                container_min_y
            )
            
            json_path = os.path.join(output_dir, f"{font_name}_{i}.json")
            with open(json_path, 'w') as f:
                json.dump(annotation, f, indent=2)
        except Exception as e:
            print(f"Ошибка аннотации: {str(e)}")


if __name__ == "__main__":
    main()