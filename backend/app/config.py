from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./healthbrain.db"
    database_url_sync: str = "sqlite:///./healthbrain.db"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    model_weights_dir: str = "./model_weights"
    anomaly_default_threshold: float = 70.0
    log_level: str = "INFO"
    mock_exporter_url: str = "http://localhost:9100"
    use_local_mode: bool = True

    # Vercel (1 token covers all projects)
    vercel_token: str = ""

    # Supabase
    supabase_access_token: str = ""
    supabase_trackbing_url: str = "https://dnplpaoxgpajbbunscdg.supabase.co"
    supabase_trackbing_anon_key: str = ""
    supabase_lakbay_url: str = "https://vkbncqegskrnqrqwjkpv.supabase.co"
    supabase_lakbay_anon_key: str = ""

    # Render
    render_api_key: str = ""
    render_genesis_service_id: str = "srv-d6udsihj16oc73fs9gc0"

    class Config:
        env_file = ".env"


settings = Settings()
