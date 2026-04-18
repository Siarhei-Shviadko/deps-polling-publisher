from threading import Timer

import pytest

POLLING_PERIOD = 0.01


@pytest.fixture
def polling_publisher(application, messaging, config):
    with config.messaging.polling_period.override(POLLING_PERIOD):
        application.reset_singletons()
        yield messaging.polling_publisher()


@pytest.fixture
def run_polling_step(polling_publisher):
    def run_polling_on(polling_time: float = 2 * POLLING_PERIOD):
        t = Timer(polling_time, polling_publisher.disable)
        t.start()

        polling_publisher.run_polling()

        t.cancel()

    yield run_polling_on
