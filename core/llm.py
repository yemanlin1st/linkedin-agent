from langchain_openai import ChatOpenAI
from core.config import get_settings

settings = get_settings()

def get_llm(temperature: float = 0.7):
    return ChatOpenAI(
        model=settings.openai_model,
        temperature=temperature,
        api_key=settings.openai_api_key,
    )

def get_verifier_llm():
    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.0,
        api_key=settings.openai_api_key,
    )