from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8')

    app_name: str = 'orders-api'
    debug: bool = False
    environment: str = 'dev'

    database_url: str = 'postgresql+asyncpg://postgres:postgres@db:5432/orders'

    redis_url: str = 'redis://redis:6379/0'

    rabbitmq_url: str = 'amqp://guest:guest@rabbitmq:5672/'
    rabbitmq_queue: str = 'new_order'

    jwt_secret_key: str = 'change-me'
    jwt_algorithm: str = 'HS256'
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    celery_broker_url: str = 'redis://redis:6379/1'
    celery_result_backend: str = 'redis://redis:6379/1'

    outbox_batch_size: int = 100
    outbox_poll_interval_seconds: float = 1.0
    outbox_max_retries: int = 10

    cors_allow_origins: str = 'http://localhost:3000'

    @model_validator(mode='after')
    def validate_security(self) -> 'Settings':
        if (
            self.environment.lower() in {'prod', 'production'}
            and self.jwt_secret_key == 'change-me'
        ):
            raise ValueError(
                'JWT_SECRET_KEY must be changed for production environment'
            )
        return self

    @property
    def cors_allow_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_allow_origins.split(',')
            if origin.strip()
        ]


settings = Settings()
