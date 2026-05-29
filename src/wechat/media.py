"""WeChat media upload: cover images for articles."""

import io
from typing import Optional
import httpx
from PIL import Image, ImageDraw, ImageFont
from loguru import logger
from .token_manager import TokenManager


class MediaUploader:
    """Handles cover image generation and upload for WeChat articles."""

    UPLOAD_URL = "https://api.weixin.qq.com/cgi-bin/material/add_material"
    COVER_WIDTH = 900
    COVER_HEIGHT = 500

    def __init__(self, token_manager: TokenManager, dry_run: bool = True):
        self.token_manager = token_manager
        self.dry_run = dry_run

    def generate_cover_image(self, title: str, topic: str) -> bytes:
        img = Image.new("RGB", (self.COVER_WIDTH, self.COVER_HEIGHT), color=(41, 128, 185))
        draw = ImageDraw.Draw(img)
        try:
            font_title = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 48)
            font_topic = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 28)
        except (IOError, OSError):
            try:
                font_title = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 48)
                font_topic = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", 28)
            except (IOError, OSError):
                font_title = ImageFont.load_default()
                font_topic = ImageFont.load_default()
        draw.text((50, 30), topic, fill=(255, 255, 255, 180), font=font_topic)
        wrapped = self._wrap_text(title, font_title, self.COVER_WIDTH - 100)
        y_offset = 150
        for line in wrapped:
            draw.text((50, y_offset), line, fill=(255, 255, 255), font=font_title)
            y_offset += 60
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def _wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list:
        lines = []
        current = ""
        for char in text:
            test = current + char
            bbox = font.getbbox(test)
            if bbox[2] - bbox[0] > max_width and current:
                lines.append(current)
                current = char
            else:
                current = test
        if current:
            lines.append(current)
        return lines[:4]

    def upload_image(self, image_data: bytes) -> Optional[str]:
        if self.dry_run:
            logger.info("[DRY-RUN] Would upload cover image")
            return "DRY_RUN_MEDIA_ID"
        token = self.token_manager.get_token()
        url = f"{self.UPLOAD_URL}?access_token={token}&type=image"
        try:
            files = {"media": ("cover.png", io.BytesIO(image_data), "image/png")}
            resp = httpx.post(url, files=files, timeout=30)
            data = resp.json()
            if "media_id" in data:
                logger.info(f"Cover image uploaded: media_id={data['media_id']}")
                return data["media_id"]
            else:
                logger.error(f"Image upload failed: {data}")
                return None
        except httpx.RequestError as e:
            logger.error(f"HTTP error uploading image: {e}")
            return None

    def create_cover(self, title: str, topic: str) -> Optional[str]:
        image_data = self.generate_cover_image(title, topic)
        return self.upload_image(image_data)
