from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    CHROMA_DB_PATH: str = "./chroma_db"

    model_config = {"env_file": ".env"}


settings = Settings()

