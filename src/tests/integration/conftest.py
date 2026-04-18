import pytest

from tests.fakes import FakeMessageListProducer


@pytest.fixture(autouse=True)
def session(application):
    database = application.datasources.postgres_datasource()
    connection = database.get_connection()

    class TrapForThreadLocalConnections:
        """
        This class is used instead of threading.local in Database, for allowing connection transactions management
        """

        connection = None

    TrapForThreadLocalConnections.connection = connection
    transaction = connection.begin()
    database._registry = TrapForThreadLocalConnections
    try:
        yield
    finally:
        transaction.rollback()
    database.close()


@pytest.fixture
def database_uow(datasources):
    yield datasources.database_uow()


@pytest.fixture
def message_repo(messaging):
    yield messaging.message_repo()


@pytest.fixture
def produced_messages():
    yield []


@pytest.fixture(autouse=True)
def fake_message_producer(application, messaging, produced_messages):
    fake_producer = FakeMessageListProducer(produced_messages)

    with messaging.producer.override(fake_producer):
        application.reset_singletons()
        yield fake_producer
