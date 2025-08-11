from PIL import Image, ImageDraw, ImageFont
from IPython.display import display

text = "Text,"

# Image
canvas_width = 200
canvas_height = 200
img_center = (canvas_width/2, canvas_height/2)
img = Image.new('RGB', (canvas_width, canvas_height), (0, 0, 0))

# Drawing
draw = ImageDraw.Draw(img)
font = ImageFont.truetype('arial.ttf', 50)
draw.text(img_center, text, (255, 255, 255), font=font, anchor='mm')
draw.rectangle(img.getbbox())
draw = ImageDraw.Draw(img)

print('Text at: ', img.getbbox())

# Display Image
draw = ImageDraw.Draw(img)
display(img)

# Save Image
image_name = text
img.save(image_name+".png")
print("Image Saved as: ", image_name+".png")