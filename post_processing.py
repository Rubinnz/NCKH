import os
import io
import json
from typing import List, Union
from PIL import Image

try:
    import google.generativeai as genai
except Exception:
    genai = None

def _load_gemini_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    if os.path.exists("key.env"):
        with open("key.env", "r", encoding="utf-8") as f:
            first = f.readline().strip()
            if first:
                return first
    return ""

class ImageTextExtractor:

    def __init__(self, image_source: Union[Image.Image, str]):
        self.image_source = image_source
        self.api_key = _load_gemini_key()
        if not self.api_key:
            raise RuntimeError("Chưa cấu hình GEMINI_API_KEY (env) hoặc key.env.")
        if genai is None:
            raise RuntimeError("Chưa cài 'google-generativeai'. Hãy `pip install google-generativeai`.")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel("gemini-2.5-flash")

    def _image_to_bytes(self) -> bytes:
        if isinstance(self.image_source, Image.Image):
            img = self.image_source
        else:
            img = Image.open(self.image_source)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        return buf.getvalue()

    def extract_scores(self) -> List[str]:
        image_bytes = self._image_to_bytes()

        prompt = (
            "Bạn là hệ thống OCR bảng điểm học bạ. "
            "Trích xuất điểm theo đúng thứ tự 5 môn: Toán, Vật lý, Hóa học, Ngữ văn, Ngoại ngữ. "
            "Với mỗi môn, trả về 3 giá trị theo thứ tự: HK1, HK2, CN. "
            "Kết quả trả về DẠNG JSON mảng 15 phần tử (chuỗi), ví dụ: "
            '["8.0","8.5","8.2","7.5","7.8","7.7","..."] '
            "nêu điểm số lớn hơn 10 thì chia 10 ra ví dụ (98 -> 9.8, 72 -> 7.2). "
            "nếu điểm số bé hơn 5 thì phải kiểm tra lại điểm đó, vì không thể điểm thấp hơn 5 được"
            "Không kèm giải thích. Đồng thời kiểm tra chắc chắn kết quả là đúng giá trị"
        )

        parts = [
            {"mime_type": "image/jpeg", "data": image_bytes},
            prompt
        ]

        resp = self.model.generate_content(parts)
        text = resp.text.strip()

        try:
            data = json.loads(text)
            if isinstance(data, list):
                return [str(x) for x in data]
        except Exception:
            pass

        import re
        tokens = re.findall(r"\d+(?:[.,]\d+)?", text)
        tokens = [t.replace(",", ".") for t in tokens][:15]
        return tokens
