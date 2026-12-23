from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file=".env",case_sensitive=False,extra="ignore")
    openai_api_key: str=""
    openai_model: str="gpt-4o-mini"
    apify_api_token: str=""
    twilio_account_sid: str=""
    twilio_auth_token: str=""
    twilio_whatsapp_from: str=""
    your_whatsapp_number: str=""
    linkedin_access_token: str=""
    linkedin_urn: str=""
    redis_url: str="redis://localhost:6379"
    webhook_base_url: str=""
    app_env: str="development"
@lru_cache()
def get_settings(): return Settings()
