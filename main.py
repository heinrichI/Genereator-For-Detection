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
    # Используем правильный синтаксис для создания объекта рисования
    draw = ImageDraw.Draw(panel)
    
    # Используем целые числа для координат
    draw.rounded_rectangle(
        [0, 0, size[0]-1, size[1]-1],
        radius=corner_radius,
        fill=(255, 255, 255, 255),
        outline=(100, 100, 100, 255)
    )
    
    return panel

def create_bubble(width, height, amplitude, frequency):
    """Создает текстовый пузырь с целыми координатами"""
    width, height = int(width), int(height)
    bubble = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(bubble)
    
    # Упрощенные координаты пузыря
    points = []
    segments = 12
    for i in range(segments):
        angle = 2 * math.pi * i / segments
        x = width * 0.5 + width * 0.4 * math.cos(angle) + random.uniform(-5, 5)
        y = height * 0.5 + height * 0.4 * math.sin(angle) + random.uniform(-5, 5)
        points.append((x, y))
    
    polygon_points = [(int(p[0]), int(p[1])) for p in points]
    
    if polygon_points:
        draw.polygon(polygon_points, fill=(255, 255, 255, 255), outline=(100, 100, 100, 255))
    
    return bubble, polygon_points

def wrap_text(text, font, max_width):
    """Разбивает текст на строки"""
    if not text: 
        return []
    
    words = text.split()
    lines = []
    current_line = ""
    
    for word in words:
        test_line = current_line + " " + word if current_line else word
        test_width = font.getlength(test_line)
        
        if test_width <= max_width:
            current_line = test_line
        else:
            if current_line: 
                lines.append(current_line)
            current_line = word
    
    if current_line:
        lines.append(current_line)
    
    return lines

def place_container_on_background(bg, bg_size, font_paths, text, backgrounds):
    """Размещает контейнер на фоне"""
    # container_type = random.choice(['panel', 'bubble'])
    container_type = 'panel'
    
    width = random.randint(MIN_BOX_SIZE[0], min(MAX_BOX_SIZE[0], bg_size[0] - 40))
    height = random.randint(MIN_BOX_SIZE[1], min(MAX_BOX_SIZE[1], bg_size[1] - 40))
    
    x = random.randint(20, bg_size[0] - width - 20)
    y = random.randint(20, bg_size[1] - height - 20)
    
    if container_type == 'panel':
        corner_radius = random.randint(*PANEL_CORNER_RADIUS)
        margin = PANEL_MARGIN
        container = create_panel((width, height), corner_radius)
        container_points = [
            (x, y),
            (x + width, y),
            (x + width, y + height),
            (x, y + height)
        ]
    else:
        amplitude = random.randint(*BLOB_AMPLITUDE)
        frequency = random.uniform(0.5, 2.0)
        container, points = create_bubble(width, height, amplitude, frequency)
        container_points = [(x + p[0], y + p[1]) for p in points]
        margin = ELLIPSE_MARGIN
    
    # Размещаем контейнер
    bg.paste(container, (x, y), container)
    
    return container_type, container_points, (x, y, width, height), margin

def draw_text_on_container(container_type, container_points, text, font_paths, bg_size):
    """Рисует текст на контейнере"""
    # Выбор случайного шрифта
    font_path = random.choice(font_paths) if font_paths else None
    try:
        font_size = random.randint(14, 24)
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except:
        font = ImageFont.load_default()
    
    # Преобразуем точки в целые
    int_points = [(int(p[0]), int(p[1])) for p in container_points]
    
    # Границы текстовой области
    x1 = min(p[0] for p in int_points)
    y1 = min(p[1] for p in int_points)
    x2 = max(p[0] for p in int_points)
    y2 = max(p[1] for p in int_points)
    
    width = max(1, int(round(x2 - x1)))
    height = max(1, int(round(y2 - y1)))
    
    text_area = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(text_area)
    
    # Опции форматирования
    vertical_text = random.random() < 0.05
    spacing = random.choice([1.0, 1.1, 1.2])
    rotation = random.uniform(-10, 10) if not vertical_text else 0
    max_width = max(10, width - 20)
    
    # Подготовка текста
    if vertical_text:
        if text:
            words = text.split()
            text = words[0][:15] + "..." if words else "..."
        lines = [text] if text else []
    else:
        lines = wrap_text(text, font, max_width) if text else []
    
    # Отрисовка текста
    if lines:
        total_height = 0
        line_heights = []
        for line in lines:
            line_bbox = font.getbbox(line)
            line_height = line_bbox[3] - line_bbox[1] or 10
            line_heights.append(line_height)
            total_height += int(round(line_height * spacing))
        total_height -= int(round((spacing - 1) * line_heights[-1]))
        
        y_pos = height // 2 - total_height // 2
        
        for i, line in enumerate(lines):
            line_width = font.getlength(line)
            x_pos = width // 2 - line_width // 2
            draw.text((x_pos, y_pos), line, fill=TEXT_COLOR, font=font)
            y_pos += int(round(line_heights[i] * spacing))
    
    # Применяем вращение
    # if rotation != 0:
    #     text_area = text_area.rotate(rotation, expand=True, fillcolor=(0, 0, 0, 0))
    
    return text_area

def add_punctuation(text: str) -> str:
    """
    Adds a random punctuation mark/string to the input text with 70% probability.
    """
    # 70% chance to add punctuation
    if random.random() < 0.7:
        if random.random() < 0.1:  # 10% total modification chance
            # Choose between two transformations (50% each when triggered)
            transformation = random.choice(["double_first", "add_quotes"])
            
            if transformation == "double_first":
                # Double the first character (handles single-character words)
                text = f'{text[0]}-{text}'
            elif transformation == "add_quotes":
                # Add double quotation mark at the beginning
                text = f'"{text}'
        else:
            # List of possible punctuation options
            punctuation_options = [",", ".", "!", "?", "?!", "...", "...!", "/", "--", "!\""]
            # Randomly select one option
            chosen_punctuation = random.choice(punctuation_options)
            # Append the chosen punctuation to the text
            text = f"{text}{chosen_punctuation}"
    
    if random.random() < 0.7:
        text = text.upper()
    return text

def draw_text_word_by_word(container_img, container_points, text,
                           font_path, max_word_width, margin, spacing=1.2):
    """
    Draw the words of *text* inside *container_img* (the image that already
    contains the panel/bubble).  Each word gets its own bounding box which
    we return so that a separate LabelMe annotation can be created.

    Parameters
    ----------
    container_img : PIL.Image
        The background image *with the container already pasted*.
    container_points : list of (x,y)
        Four corner points of the container in the original (full) image.
    text : str
        The whole string that has to be rendered.
    font_path : str or None
        Path to a TTF/OTF font or None → default font.
    max_word_width : int
        How many px a single word is allowed to occupy before we wrap to
        the next line.
    margin : (left, top, right, bottom)
        Amount of free space that should be left inside the container
        before we start drawing.
    spacing : float
        Multiplier for line height (0.1‑0.3 gives a bit of extra
        vertical separation).

    Returns
    -------
    container_img : PIL.Image
        The image with the words pasted onto it.
    word_bboxes : list of dict
        Each element is a dict with keys:
            - 'word'  : the rendered word string
            - 'bbox'  : [x0, y0, x1, y1]  (relative to the cropped image)
    """
    # 1. Resolve font
    try:
        font_size = random.randint(18, 26)
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except Exception as exc:
        font = ImageFont.load_default()

    # 2. Compute container bounds (relative to the image that *will* hold the text)
    int_pts = [(int(px), int(py)) for px, py in container_points]
    x0, y0, x1, y1 = min(int_pts, key=lambda p: p[0])[0], min(int_pts, key=lambda p: p[1])[1], \
                     max(int_pts, key=lambda p: p[0])[0], max(int_pts, key=lambda p: p[1])[1]

    container_w = x1 - x0
    container_h = y1 - y0

    # 3. Word‑by‑word drawing
    words = text.split()
    cur_x = margin[0]
    cur_y = margin[1]
    line_height = None

    word_bboxes = []                     # results to return
    for word in words:
        word = add_punctuation(word)

        ascent2, descent2 = font.getmetrics()
        # w = font.getlength(word)
        # h = ascent + descent

        bbox = font.getbbox(word)
        # Get the ascent (distance from baseline to top of text)
        ascent = -bbox[1]  # Negative because y0 is above baseline
        descent = bbox[3]
        w_w = bbox[2] - bbox[0]
        w_h = bbox[3] - bbox[1] 
        # w_h = ascent2 + descent2  # Полная высота
        # w_w, w_h = font.getsize(word)
        
        # baseline_offset = -bbox[1] if bbox[1] < 0 else 0  # Adjust for ascenders
        # actual_height = max(w_h, baseline_offset) + (baseline_offset if baseline_offset > w_h else 0)

        if cur_x + w_w > container_w - margin[2]:
            # wrap to next line
            cur_x = margin[0]
            cur_y += (line_height or w_h) * spacing
            # cur_y += (line_height or actual_height) * spacing
        cur_y = int(cur_y)
        
        if (cur_y + w_h > container_h - margin[3]):
            print('Выход по высоте')
            break
        if (cur_x + w_w > container_w - margin[2]):
            print('Выход по ширине')
            break

        # 3.1 paste the word
        word_img = Image.new('RGBA', (w_w, w_h), (0,0,0,0))
        word_draw = ImageDraw.Draw(word_img)

        word_draw.text((-bbox[0],ascent), word, fill=TEXT_COLOR, font=font)

        # text_bbox = word_draw.textbbox((0, 0), word, font=font)
        # text_x = -text_bbox[0]  # Adjust for bounding box origin
        # word_draw.text((text_x, text_bbox[1]), word, fill=TEXT_COLOR, font=font)  # Use y1 of bbox

        # начертить рамку
        # word_draw.rectangle([0, 0, w_w - 1, w_h - 1 if w_h > 1 else 0], outline=(255, 0, 0, 255), width=2)
        container_img.paste(word_img, (x0 + cur_x, y0 + cur_y), word_img)

        # 3.2 record bbox (relative to the *cropped* image)
        word_bboxes.append({
            'word': word,
            # 'bbox': [cur_x, cur_y, cur_x + w_w, cur_y + w_h]
            'bbox': [
                cur_x,         # Corrected left
                cur_y,         # Corrected top
                cur_x + w_w,   # Right
                cur_y + w_h + 1    # Bottom
            ]
        })

        bbox_space = font.getbbox(' ')
        space_w = bbox_space[2] - bbox_space[0]
        # w_h = bbox[3] - bbox[1] 
        # cur_x += w_w + (font.getsize(' ')[0])  # add a space
        cur_x += w_w + space_w  # add a space
        line_height = w_h

    return container_img, word_bboxes

def crop_to_container(image, container_points, padding):
    """Обрезает изображение по контуру контейнера"""
    int_points = [(int(p[0]), int(p[1])) for p in container_points]
    
    x1 = min(p[0] for p in int_points) - padding
    y1 = min(p[1] for p in int_points) - padding
    x2 = max(p[0] for p in int_points) + padding
    y2 = max(p[1] for p in int_points) + padding
    
    # Ограничение границ
    x1 = max(0, int(round(x1)))
    y1 = max(0, int(round(y1)))
    x2 = min(image.width, int(round(x2)))
    y2 = min(image.height, int(round(y2)))
    
    return image.crop((x1, y1, x2, y2)), x1, y1

def create_labelme_annotation_wordwise(image_path,
                                       word_bboxes,
                                       offset_x, offset_y,
                                       new_width, new_height,
                                       container_min_x,
                                    container_min_y):
    """
    Build a LabelMe JSON that contains one shape per word.

    Parameters
    ----------
    image_path : str
        Filename of the saved image (used for the "imagePath" field).
    word_bboxes  : list of dict
        Output of `draw_text_word_by_word()` – each element contains
        a 'bbox' list of four numbers.
    offset_x, offset_y : int
        Horizontal / vertical offset that was applied when the container
        was cut out of the big background.  Needed to shift the points
        into the cropped image coordinate system.
    new_width, new_height : int
        Size of the cropped image (the one we are going to save).
    """
    shapes = []
    for entry in word_bboxes:
        # (x0, y0, x1, y1) = entry['bbox']
        # make sure they are ints
        # points2 = [[int(x0 - offset_x), int(y0 - offset_y)],
        #           [int(x1 - offset_x), int(y0 - offset_y)],
        #           [int(x1 - offset_x), int(y1 - offset_y)],
        #           [int(x0 - offset_x), int(y1 - offset_y)]]
        # points = [[x0, y0],  [x1, y1]]
        # poly_np = np.array(entry['bbox'], dtype=float).reshape(-1, 2)
        # points = poly_np.tolist()

        word_x0, word_y0, word_x1, word_y1 = entry['bbox']
        # Переводим координаты слова в систему координат cropped
        points = [[container_min_x + word_x0, container_min_y + word_y0], 
                  [container_min_x + word_x1 - 1, container_min_y + word_y1 - 1]]

        shapes.append({
            "label": entry['word'],
            "points": points,
            "group_id": None,
            "description": "",
            "shape_type": "rectangle",
            # "shape_type": "polygon",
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

def create_labelme_annotation(image_path, container_type, container_points, padding, new_width, new_height, offset_x, offset_y):
    """Создает аннотацию в формате LabelMe"""
    new_points = []
    for point in container_points:
        scaled_x = point[0] - offset_x
        scaled_y = point[1] - offset_y
        new_points.append([scaled_x, scaled_y])
    
    int_points = [(int(p[0]), int(p[1])) for p in new_points]
    
    return {
        "version": "5.8.1",
        "flags": {},
        "shapes": [
            {
                "label": "text",
                "points": int_points,
                "group_id": None,
                "description": "",
                "shape_type": "polygon",
                "flags": {},
                "mask": None
            }
        ],
        "imagePath": os.path.basename(image_path),
        "imageData": None,
        "imageHeight": new_height,
        "imageWidth": new_width
    }

def main():
    # Конфигурация
    book_path = "j:/Comic translate/Generation/Catwoman 2 - Tiger Hunt (Lynn Abbey, Robert Asprin).txt"  # Замените на путь к вашей книге
    # font_dir = "j:/Comic translate/Generation/VRD-image-text-generator/fonts/Empowered"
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
        book_text = "Пример текста для генерации изображений. Этот текст будет использоваться если не удалось загрузить файл книги."
    
    # Разделяем текст
    text_parts = []
    words = book_text.split()
    chunk_size = random.randint(5, 15)
    for i in range(0, len(words), chunk_size):
        text_parts.append(' '.join(words[i:i+chunk_size]))
    
    # Ограничение до MAX_IMAGES
    text_parts = text_parts[:MAX_IMAGES]
    
    for i, text in enumerate(text_parts):
        print(f"Создаем изображение {i+1}/{len(text_parts)}")
        
        # Загрузка фона
        try:
            bg_path = random.choice(backgrounds)
            bg = Image.open(bg_path).resize(IMAGE_SIZE, Image.LANCZOS)
        except:
            bg = Image.new('RGB', IMAGE_SIZE, (230, 230, 230))
        
        # Создаем контейнер
        try:
            container_type, container_points, rect, margin = place_container_on_background(
                bg, IMAGE_SIZE, font_paths, text, backgrounds
            )
        except Exception as e:
            print(f"Ошибка создания контейнера: {str(e)}")
            continue
            
        # Рисуем текст
        # try:
            # text_img = draw_text_on_container(
            #     container_type, container_points, text, font_paths, IMAGE_SIZE
            # )
        int_pts = [(int(px), int(py)) for px, py in container_points]
        x0, y0, x1, y1 = min(int_pts, key=lambda p: p[0])[0], min(int_pts, key=lambda p: p[1])[1], \
                        max(int_pts, key=lambda p: p[0])[0], max(int_pts, key=lambda p: p[1])[1]
        container_w = x1 - x0
        container_h = y1 - y0
        font_path = random.choice(font_paths)
        text_img, word_bboxes = draw_text_word_by_word(
                bg,                         # note: already has the container pasted inside
                container_points,
                text,
                font_path,
                max_word_width=container_w - margin[0] - margin[2],
                margin=margin
        )

        if (len(word_bboxes) == 0):
            print('Без текста')
            continue
        # except Exception as e:
        #     print(f"Ошибка рисования текста: {str(e)}")
        #     continue
        
        # Помещаем текст на изображение
        # try:
        # text_x = rect[0] + margin[0]
        # text_y = rect[1] + margin[1]
        # bg.paste(text_img, (text_x, text_y), text_img)
        # except:
        #     print("Ошибка наложения текста")
        
        # Обрезаем изображение
        try:
            padding = random.randint(*BACKGROUND_PADDING)
            cropped, offset_x, offset_y = crop_to_container(bg, container_points, padding)
        except Exception as e:
            print(f"Ошибка обрезки: {str(e)}")
            continue

        # начертить рамку
        # if word_bboxes:
        #     # Левый-верхний угол контейнера в обрезанном изображении
        #     container_min_x = min(p[0] for p in container_points) - offset_x
        #     container_min_y = min(p[1] for p in container_points) - offset_y

        #     for box in word_bboxes:
        #         bbox = box['bbox']
        #         word_x0, word_y0, word_x1, word_y1 = bbox

        #         # Переводим координаты слова в систему координат cropped
        #         rect_in_cropped = [
        #             container_min_x + word_x0,    # x0
        #             container_min_y + word_y0,    # y0
        #             container_min_x + word_x1 - 1,  # x1 (-1 для корректной отрисовки границы)
        #             container_min_y + word_y1 - 1   # y1
        #         ]

        #         # Рисуем ЗЕЛЁНУЮ рамку (теперь на правильных координатах)
        #         draw = ImageDraw.Draw(cropped)
        #         draw.rectangle(rect_in_cropped, outline='green', width=1)
        
        font_name = os.path.splitext(os.path.basename(font_path))[0]
        # Сохраняем изображение
        img_path = os.path.join(output_dir, f"{font_name}_{i}.jpg")
        try:
            # cropped.save(img_path, quality=90, optimize=True)
            cropped.save(img_path, quality=random.randint(20, 100), optimize=True)
        except:
            print("Ошибка сохранения изображения")
        
        # Создаем аннотацию
        try:
            # annotation = create_labelme_annotation(
            #     img_path,
            #     container_type,
            #     container_points,
            #     padding,
            #     cropped.width,
            #     cropped.height,
            #     offset_x,
            #     offset_y
            # )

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