import os
import uuid
from PIL import Image, ImageDraw, ImageFont, ImageEnhance


def generate_unique_filename(original_filename):
    """生成唯一文件名"""
    ext = os.path.splitext(original_filename)[1].lower()
    return f"{uuid.uuid4().hex}{ext}"


def allowed_file(filename, allowed_extensions):
    """检查文件扩展名是否允许"""
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in allowed_extensions


def add_watermark(image_path, output_path, text, opacity=0.3, font_size_ratio=0.025):
    """
    给图片添加不可逆的半透明斜向水印
    水印以平铺方式覆盖整张图，确保无法被简单裁剪去除
    """
    img = Image.open(image_path).convert('RGBA')
    width, height = img.size

    # 根据图片宽度计算字体大小
    font_size = max(int(width * font_size_ratio), 12)

    # 尝试加载字体，失败则使用默认
    try:
        font = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial.ttf", font_size
        )
    except (OSError, IOError):
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size
            )
        except (OSError, IOError):
            font = ImageFont.load_default()

    # 计算文字尺寸
    bbox = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # 创建水印图层（透明底）
    watermark_layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark_layer)

    # 水印颜色：白色 + 半透明
    alpha = int(255 * opacity)
    watermark_color = (255, 255, 255, alpha)
    shadow_color = (0, 0, 0, alpha // 2)

    # 平铺斜向水印
    # 斜向 30 度，步长根据文字尺寸计算
    import math
    angle = 30
    step_x = text_width + 80
    step_y = text_height + 120

    # 创建一个更大的水印图，然后旋转，再贴到原图
    # 为了平铺效果，我们在更大的画布上绘制再旋转
    diagonal = int(math.sqrt(width ** 2 + height ** 2)) + max(text_width, text_height) * 2
    tile_layer = Image.new('RGBA', (diagonal * 2, diagonal * 2), (0, 0, 0, 0))
    tile_draw = ImageDraw.Draw(tile_layer)

    for y in range(0, diagonal * 2, step_y):
        offset = (y // step_y) % 2
        for x in range(-text_width, diagonal * 2, step_x):
            x_offset = x + (step_x // 2) * offset
            # 文字阴影
            tile_draw.text((x_offset + 2, y + 2), text, font=font, fill=shadow_color)
            tile_draw.text((x_offset, y), text, font=font, fill=watermark_color)

    # 旋转水印图层
    tile_layer = tile_layer.rotate(angle, resample=Image.BICUBIC, expand=False)

    # 裁剪到原图大小并居中
    crop_x = (tile_layer.width - width) // 2
    crop_y = (tile_layer.height - height) // 2
    watermark_layer = tile_layer.crop((crop_x, crop_y, crop_x + width, crop_y + height))

    # 合成到原图
    result = Image.alpha_composite(img, watermark_layer)

    # 保存为 JPEG（去掉 alpha 通道，白色背景）
    if result.mode == 'RGBA':
        background = Image.new('RGB', result.size, (255, 255, 255))
        background.paste(result, mask=result.split()[3])
        result = background

    # 保存，高质量
    result.save(output_path, 'JPEG', quality=92, optimize=True)
    return output_path


def create_thumbnail(image_path, output_path, max_size=600, quality=85):
    """生成缩略图（概览页用），保持宽高比"""
    img = Image.open(image_path)

    # 如果是 RGBA，转成白底 RGB
    if img.mode == 'RGBA':
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    # 按比例缩放，长边不超过 max_size
    width, height = img.size
    if width > height:
        if width > max_size:
            new_width = max_size
            new_height = int(height * (max_size / width))
        else:
            new_width, new_height = width, height
    else:
        if height > max_size:
            new_height = max_size
            new_width = int(width * (max_size / height))
        else:
            new_width, new_height = width, height

    img = img.resize((new_width, new_height), Image.LANCZOS)
    img.save(output_path, 'JPEG', quality=quality, optimize=True)
    return output_path


def create_detail_image(image_path, output_path, max_width=1200, quality=88):
    """生成详情页展示用的压缩图（高保真）"""
    img = Image.open(image_path)

    if img.mode == 'RGBA':
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    width, height = img.size
    if width > max_width:
        new_width = max_width
        new_height = int(height * (max_width / width))
        img = img.resize((new_width, new_height), Image.LANCZOS)

    img.save(output_path, 'JPEG', quality=quality, optimize=True)
    return output_path
