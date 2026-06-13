from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Noroon AI Server"
    API_VERSION: str = "v1"

    DB_HOST: str = ""
    DB_PORT: int = 3306
    DB_NAME: str = ""
    DB_USER: str = ""
    DB_PASSWORD: str = ""

    MOLIT_OFFICETEL_API_KEY: str = ""
    MOLIT_ROWHOUSE_API_KEY: str = ""
    MOLIT_APARTMENT_API_KEY: str = ""

    SEMAS_API_KEY: str = ""
    MOIS_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()