import os
from PIL import Image, ImageFilter, ImageEnhance
import customtkinter as ctk

class BackgroundManager:
    def __init__(self, parent, label_widget, width=1150, height=800):
        self.parent = parent
        self.label = label_widget
        self.width = width
        self.height = height
        self._load_image()

    def _load_image(self):
        bg_file = "bg.png"
        if not os.path.exists(bg_file):
            return

        try:
            img = Image.open(bg_file)
            processed_img = self._process_image(img)
            ctk_img = ctk.CTkImage(light_image=processed_img, dark_image=processed_img, size=(self.width, self.height))
            self.label.configure(image=ctk_img)
        except Exception as e:
            print(f"Hata: {e}")

    def _process_image(self, img):
        img = img.convert("RGBA")
        img_ratio = img.width / img.height
        target_ratio = self.width / self.height
        
        if img_ratio > target_ratio:
            new_height = self.height
            new_width = int(new_height * img_ratio)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            left = (new_width - self.width) / 2
            img = img.crop((left, 0, left + self.width, self.height))
        else:
            new_width = self.width
            new_height = int(new_width / img_ratio)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            top = (new_height - self.height) / 2
            img = img.crop((0, top, self.width, top + self.height))

        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(0.4) 
        img = img.filter(ImageFilter.GaussianBlur(radius=4))
        return img