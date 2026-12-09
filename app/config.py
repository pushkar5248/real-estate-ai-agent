from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    gemini_api_key: str
    database_url: str
    embedding_model: str = "gemini-embedding-001"
    chat_model: str = "gemini-3.5-flash-lite"
    embedding_dim: int = 768

    class Config:
        env_file = ".env"

settings = Settings()