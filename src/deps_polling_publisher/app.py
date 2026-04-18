import logging

from deps_polling_publisher.containers import Application
from deps_polling_publisher.infrastructure.access_management.context_vars import user
from deps_polling_publisher.settings import Settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_application(settings: Settings = None) -> Application:
    if settings is None:
        settings = Settings()

    app = Application(messaging_driver_settings=settings.messaging.messaging_driver_settings)
    app.config.from_pydantic(settings)
    app.init_resources()

    app.message_brokers.broker_client().user_context = user
    app.messaging.polling_publisher().user_context = user

    return app


def run_polling_publisher():
    app = init_application()

    logger.info("Polling publisher has been enabled")
    app.messaging.polling_publisher().run_polling()
    logger.info("Polling publisher has been disabled")
