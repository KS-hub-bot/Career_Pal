import os

from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")


def get_client():
    key = os.getenv("LLM_API_KEY")
    if not key:
        raise RuntimeError("Set LLM_API_KEY in .env (free key at console.groq.com).")
    from openai import OpenAI
    return OpenAI(api_key=key, base_url=BASE_URL or None)
