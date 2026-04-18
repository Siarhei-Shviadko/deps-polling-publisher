import pytest

from deps_polling_publisher.app import init_application
from deps_polling_publisher.settings import Settings


@pytest.fixture
def settings():
    yield Settings()


@pytest.fixture
def application(settings):
    yield init_application(settings)


@pytest.fixture
def config(application):
    yield application.config


@pytest.fixture
def datasources(application):
    yield application.datasources


@pytest.fixture
def messaging(application):
    yield application.messaging
