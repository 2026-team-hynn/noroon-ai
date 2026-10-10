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

    MOIS_CCTV_API_KEY: str = ""
    MOIS_FLOOD_API_KEY: str = ""
    MOIS_CONSTRUCTION_API_KEY: str = ""
    
    MOIS_ELEMENTARY_SCHOOL_API_KEY: str = ""
    MOIS_MIDDLE_SCHOOL_API_KEY: str = ""
    MOIS_HIGH_SCHOOL_API_KEY: str = ""

    SEMAS_API_KEY: str = ""
    MOIS_API_KEY: str = ""
        # Batch

    DATA_VERSION: str = "2025"
    FEATURE_VERSION: str = "2026.10"
    POPULATION_DATA_VERSION: str = "202607"
    MODEL_VERSION: str = "basic-v2"
    SIMILARITY_MODEL_VERSION: str = "similarity-v2"
    SIMILARITY_TOP_N: int = 10
    HOUSING_DEAL_YMD: str = "202507"
    COMMERCIAL_STANDARD_YM: str = "202503"
    REQUEST_TIMEOUT: int = 30
    RETRY_COUNT: int = 3
    PAGE_SIZE: int = 1000

    BE_SERVER_URL: str

    SEOUL_BUS_API_KEY: str = ""
    SEOUL_DISTRICT_API_KEY: str = ""
    SUBWAY_SNAPSHOT_PATH: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-flash-lite-latest"
    GEMINI_FILE_SEARCH_STORE_NAME: str = ""
    GEMINI_TIMEOUT_SECONDS: int = 90
    SUMMARY_SNAPSHOT_VERSION: str = "2026.10-summary-v1"
    SUMMARY_RAG_VERSION: str = "rag-v2"
    SUMMARY_PROMPT_VERSION: str = "single-summary-v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
