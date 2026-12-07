from deep_translator import GoogleTranslator
from functools import lru_cache

LANGUAGES = {"en": "en", "hi": "hi", "mr": "mr"}

@lru_cache(maxsize=10000)
def translate_text(text, language):
    if not text or language == "en":
        return text
    if language not in ("hi", "mr"):
        return text
    try:
        return GoogleTranslator(source="auto", target=language).translate(str(text)) or text
    except Exception:
        return text

def translate_data(value, language):
    if language == "en":
        return value
    if isinstance(value, str):
        return translate_text(value, language)
    if isinstance(value, list):
        return [translate_data(x, language) for x in value]
    if isinstance(value, dict):
        return {k: translate_data(v, language) for k, v in value.items()}
    return value
