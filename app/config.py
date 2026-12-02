from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    gemini_api_key: str
    database_url: str
    embedding_model: str = "gemini-embedding-001"
    chat_model: str = "gemini-2.5-flash"
    embedding_dim: int = 768

    class Config:
        env_file = ".env"

settings = Settings()