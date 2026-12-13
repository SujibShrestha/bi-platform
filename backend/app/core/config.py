from pydantic_settings import BaseSettings, SettingsConfigDict

class Setting(BaseSettings):

    model_config = SettingsConfigDict(env_file=".env")
    database_url: str
    direct_url: str
    llm_reader_url :str
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"

settings = Setting()
