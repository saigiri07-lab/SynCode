
import os

from dotenv import load_dotenv
from google import genai


load_dotenv()


def create_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not configured"
        )

    return genai.Client(api_key=api_key)


def get_gemini_model():
    model = os.getenv("GEMINI_MODEL")

    if not model:
        raise ValueError(
            "GEMINI_MODEL is not configured"
        )

    return model
