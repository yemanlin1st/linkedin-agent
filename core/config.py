from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"

    # Apify
    apify_api_token: str

    # Twilio
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    your_whatsapp_number: str

    # LinkedIn
    linkedin_access_token: str
    linkedin_urn: str

    # Redis
    redis_url: str = "redis://localhost:6379"

    # App
    webhook_base_url: str
    app_env: str = "development"

    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    return Settings()