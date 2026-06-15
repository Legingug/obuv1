from PIL import Image, ImageDraw, ImageFont

# Создаём заглушку 300x200
img = Image.new('RGB', (300, 200), color='lightgray')
draw = ImageDraw.Draw(img)

# Рисуем рамку
draw.rectangle([5, 5, 294, 194], outline='gray', width=2)

# Текст
try:
    font = ImageFont.truetype("arial.ttf", 30)
except:
    font = ImageFont.load_default()

draw.text((100, 85), "Нет фото", fill='gray', font=font)

img.save('assets/picture.png')
print("Заглушка создана: assets/picture.png")