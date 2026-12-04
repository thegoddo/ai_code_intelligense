from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    gemini_api_key: str = ""
    answer_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    database_url: str = "postgresql://postgres:postgres@127.0.0.1:5434/code"


settings = Settings()
