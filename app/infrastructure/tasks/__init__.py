from app.infrastructure.tasks.worker import celery_app, process_order

__all__ = ['celery_app', 'process_order']
