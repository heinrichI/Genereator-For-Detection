import os
import random
from PIL import Image, ImageDraw, ImageFont

# Константы
MAX_IMAGES = 10000
PANEL_MARGIN = (8, 8, 8, 8)
BACKGROUND_PADDING = (5, 15)
IMAGE_SIZE = (512, 512)
TEXT_COLOR = (0, 0, 0)
MIN_BOX_SIZE = (150, 100)  # Увеличил минимальный размер панели
MAX_BOX_SIZE = (400, 300)
PANEL_CORNER_RADIUS = (5, 15)
LINE_SPACING_MULTIPLIER = (1.05, 1.15)
BOLD_WORDS_RANGE = (2, 4)
VERTICAL_PADDING = 1
MIN_OUTPUT_SIZE = (200, 150)  # Минимальный размер выходного изображения
MIN_FONT_SIZE = 20  # Минимальный размер шрифта
MAX_FONT_SIZE = 28  # Максимальный размер шрифта


def load_fonts(font_dir):
    fonts = []
    if os.path.exists(font_dir):
        for root, dirs, files in os.walk(font_dir):
            for file in files:
                if file.lower().endswith(('.ttf', '.otf')):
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


def get_line_height(font):
    """
    Вычисляет высоту строки и смещение для отрисовки.
    """
    test_string = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789|ÁÝĚŽgjypqf\"'`!?/"
    
    try:
        bbox = font.getbbox(test_string)
        top = bbox[1]
        bottom = bbox[3]
        height = bottom - top
        draw_offset = -top if top < 0 else 0
    except:
        height = 24
        draw_offset = 0
    
    height += VERTICAL_PADDING * 2
    draw_offset += VERTICAL_PADDING
    
    return height, draw_offset


def render_word_image(word, font, line_height, draw_offset, is_bold=False, color=TEXT_COLOR):
    """
    Рендерит слово в изображение.
    """
    word_bbox = font.getbbox(word)
    word_left = word_bbox[0]
    word_width = word_bbox[2] - word_bbox[0]
    
    extra_width = 0
    shear_offset = 0
    if is_bold:
        extra_width = 4
        shear_offset = int(line_height * 0.25)
    
    img_width = word_width + extra_width + shear_offset + 4
    img_height = line_height
    
    img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    x_pos = -word_left + 2
    y_pos = draw_offset
    
    if is_bold:
        for dx in range(3):
            for dy in range(2):
                draw.text((x_pos + dx, y_pos + dy), word, fill=color, font=font)
        
        shear_factor = 0.2
        img = img.transform(
            (img.width, img.height),
            Image.AFFINE,
            (1, shear_factor, -shear_offset, 0, 1, 0),
            Image.BICUBIC,
            fillcolor=(0, 0, 0, 0)
        )
    else:
        draw.text((x_pos, y_pos), word, fill=color, font=font)
    
    img = trim_horizontal(img)
    
    return img


def trim_horizontal(img):
    """Обрезает прозрачные пиксели слева и справа."""
    pixels = img.load()
    width, height = img.size
    
    left_edge = width
    right_edge = 0
    
    for x in range(width):
        for y in range(height):
            if pixels[x, y][3] > 0:
                left_edge = min(left_edge, x)
                right_edge = max(right_edge, x)
    
    if left_edge < right_edge:
        left = max(0, left_edge - 1)
        right = min(width, right_edge + 2)
        img = img.crop((left, 0, right, height))
    
    return img


def calculate_text_layout(text, font, max_line_width, margin, line_spacing_mult=1.1):
    words = text.split()
    if not words:
        return [], 0, 0
    
    num_bold_words = random.randint(*BOLD_WORDS_RANGE)
    num_bold_words = min(num_bold_words, len(words))
    
    if len(words) > num_bold_words:
        bold_start_idx = random.randint(0, len(words) - num_bold_words)
    else:
        bold_start_idx = 0
    bold_end_idx = bold_start_idx + num_bold_words
    
    line_height, draw_offset = get_line_height(font)
    line_step = int(line_height * line_spacing_mult)
    
    processed_data = []
    for i, word in enumerate(words):
        is_bold = bold_start_idx <= i < bold_end_idx
        processed_word = add_punctuation(word)
        word_img = render_word_image(processed_word, font, line_height, draw_offset, is_bold)
        
        processed_data.append({
            'word': processed_word,
            'is_bold': is_bold,
            'width': word_img.width,
            'img': word_img
        })
    
    try:
        space_bbox = font.getbbox(' ')
        space_w = space_bbox[2] - space_bbox[0]
        if space_w <= 0:
            space_w = line_height // 4
    except:
        space_w = 5
    
    word_layouts = []
    cur_x = margin[0]
    cur_y = margin[1]
    line_num = 0
    max_x = 0
    
    for data in processed_data:
        w_w = data['width']
        
        if cur_x + w_w > max_line_width + margin[0] and cur_x > margin[0]:
            cur_x = margin[0]
            line_num += 1
            cur_y = margin[1] + line_num * line_step
        
        word_layouts.append({
            'word': data['word'],
            'x': cur_x,
            'y': cur_y,
            'width': w_w,
            'height': line_height,
            'is_bold': data['is_bold'],
            'img': data['img']
        })
        
        max_x = max(max_x, cur_x + w_w)
        cur_x += w_w + space_w
    
    total_width = max_x + margin[2]
    total_height = cur_y + line_height + margin[3]
    
    # Проверяем минимальные размеры
    if total_width < MIN_BOX_SIZE[0]:
        total_width = MIN_BOX_SIZE[0]
    if total_height < MIN_BOX_SIZE[1]:
        total_height = MIN_BOX_SIZE[1]
    
    return word_layouts, int(total_width), int(total_height)


def place_container_adaptive(bg, bg_size, text, font, margin):
    # Гарантируем минимальную ширину строки для читаемости
    min_line_width = max(MIN_BOX_SIZE[0] - margin[0] - margin[2], 120)
    max_line_width_limit = min(MAX_BOX_SIZE[0] - margin[0] - margin[2], bg_size[0] - 60)
    
    if min_line_width > max_line_width_limit:
        return None, None, None
    
    max_line_width = random.randint(min_line_width, max_line_width_limit)
    
    line_spacing_mult = random.uniform(*LINE_SPACING_MULTIPLIER)
    
    word_layouts, text_width, text_height = calculate_text_layout(
        text, font, max_line_width, margin, line_spacing_mult
    )
    
    if not word_layouts:
        return None, None, None
    
    # Применяем минимальные размеры
    panel_width = max(text_width, MIN_BOX_SIZE[0])
    panel_height = max(text_height, MIN_BOX_SIZE[1])
    
    if panel_width > MAX_BOX_SIZE[0] or panel_height > MAX_BOX_SIZE[1]:
        return None, None, None
    
    if panel_width > bg_size[0] - 40 or panel_height > bg_size[1] - 40:
        return None, None, None
    
    max_x = bg_size[0] - panel_width - 20
    max_y = bg_size[1] - panel_height - 20
    
    if max_x < 20 or max_y < 20:
        return None, None, None
    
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
    
    bg.paste(container, (x, y), container)
    
    return container_points, word_layouts, (panel_width, panel_height)


def draw_words_from_layout(bg, container_points, word_layouts, panel_size):
    int_pts = [(int(px), int(py)) for px, py in container_points]
    x0 = min(p[0] for p in int_pts)
    y0 = min(p[1] for p in int_pts)
    panel_w, panel_h = panel_size
    
    word_bboxes = []
    
    for layout in word_layouts:
        word = layout['word']
        w_x = layout['x']
        w_y = layout['y']
        is_bold = layout['is_bold']
        word_img = layout['img']
        
        if w_y + word_img.height > panel_h:
            continue
        
        paste_x = x0 + w_x
        paste_y = y0 + w_y
        
        bg.paste(word_img, (paste_x, paste_y), word_img)
        
        word_bboxes.append({
            'word': word,
            'is_bold': is_bold
        })
    
    return bg, word_bboxes


def crop_to_container(image, container_points, padding):
    int_points = [(int(p[0]), int(p[1])) for p in container_points]
    
    x1 = min(p[0] for p in int_points) - padding
    y1 = min(p[1] for p in int_points) - padding
    x2 = max(p[0] for p in int_points) + padding
    y2 = max(p[1] for p in int_points) + padding
    
    x1 = max(0, int(round(x1)))
    y1 = max(0, int(round(y1)))
    x2 = min(image.width, int(round(x2)))
    y2 = min(image.height, int(round(y2)))
    
    width = x2 - x1
    height = y2 - y1
    
    # Проверяем минимальный размер выходного изображения
    if width < MIN_OUTPUT_SIZE[0] or height < MIN_OUTPUT_SIZE[1]:
        return None, x1, y1
    
    return image.crop((x1, y1, x2, y2)), x1, y1


def create_caption_text(word_bboxes):
    if not word_bboxes:
        return ""
    
    parts = []
    bold_group = []
    
    for entry in word_bboxes:
        word = entry['word']
        is_bold = entry['is_bold']
        
        if is_bold:
            bold_group.append(word)
        else:
            if bold_group:
                parts.append(f"<b>{' '.join(bold_group)}</b>")
                bold_group = []
            parts.append(word)
    
    if bold_group:
        parts.append(f"<b>{' '.join(bold_group)}</b>")
    
    return ' '.join(parts)


def main():
    book_path = "j:/Comic translate/Generation/Catwoman 2 - Tiger Hunt (Lynn Abbey, Robert Asprin).txt"
    font_dir = "j:/Comic translate/Generation/Genereator-For-Detection/font"
    bg_dir = "j:/Comic translate/comic-ocr/data/drawings"
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    
    font_paths = load_fonts(font_dir)
    print(f"Найдено {len(font_paths)} шрифтов")
    
    backgrounds = load_backgrounds(bg_dir)
    
    try:
        with open(book_path, 'r') as f:
            book_text = f.read().replace('\n', ' ')
    except:
        book_text = "Пример текста для генерации изображений."
    
    text_parts = []
    words = book_text.split()
    chunk_size = random.randint(5, 15)
    for i in range(0, len(words), chunk_size):
        text_parts.append(' '.join(words[i:i+chunk_size]))
        chunk_size = random.randint(5, 15)
    
    text_parts = text_parts[:MAX_IMAGES]
    
    generated = 0
    skipped = 0
    
    for i, text in enumerate(text_parts):
        if generated % 100 == 0:
            print(f"Обработано {i}, создано {generated}, пропущено {skipped}")
        
        try:
            bg_path = random.choice(backgrounds)
            bg = Image.open(bg_path).resize(IMAGE_SIZE, Image.LANCZOS)
        except:
            bg = Image.new('RGB', IMAGE_SIZE, (230, 230, 230))
        
        font_path = random.choice(font_paths)
        margin = PANEL_MARGIN
        
        try:
            font_size = random.randint(MIN_FONT_SIZE, MAX_FONT_SIZE)
            font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        try:
            result = place_container_adaptive(bg, IMAGE_SIZE, text, font, margin)
            container_points, word_layouts, panel_size = result
            
            if container_points is None or not word_layouts:
                skipped += 1
                continue
                
        except Exception as e:
            skipped += 1
            continue
        
        try:
            bg, word_bboxes = draw_words_from_layout(bg, container_points, word_layouts, panel_size)
            
            if not word_bboxes:
                skipped += 1
                continue
                
        except Exception as e:
            skipped += 1
            continue
        
        try:
            padding = random.randint(*BACKGROUND_PADDING)
            cropped, _, _ = crop_to_container(bg, container_points, padding)
            
            if cropped is None:
                skipped += 1
                continue
                
        except:
            skipped += 1
            continue
        
        font_name = os.path.splitext(os.path.basename(font_path))[0] if font_path else "default"
        img_path = os.path.join(output_dir, f"{font_name}_{generated}.jpg")
        
        try:
            cropped.save(img_path, quality=random.randint(70, 100), optimize=True)
        except:
            skipped += 1
            continue
        
        try:
            caption = create_caption_text(word_bboxes)
            txt_path = os.path.join(output_dir, f"{font_name}_{generated}.txt")
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(caption)
        except:
            pass
        
        generated += 1
    
    print(f"\nГотово! Создано {generated} изображений, пропущено {skipped}")


if __name__ == "__main__":
    main()