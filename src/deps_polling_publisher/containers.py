from typing import Any, Dict, Optional, Type, Union

from dependency_injector import containers, providers, resources
from deps_asb import ASBClient, ASBProducer
from deps_kafka import KafkaClient, KafkaProducer
from deps_message_flow import MessagingDriverEnum
from deps_message_flow.messaging.producer import IMessageProducer
from deps_rabbitmq import RabbitMQClient, RabbitMQProducer
from polling_publisher import PollingPublisher
from transactional_messaging import IMessageRepository, MessageRepository

from deps_polling_publisher.extras.datasource.connection_provider import (
    ConnectionProvider,
)
from deps_polling_publisher.extras.datasource.constants import DBDialect, DBDriver
from deps_polling_publisher.extras.datasource.datasource import Database
from deps_polling_publisher.extras.datasource.uow import DatabaseUoW
from deps_polling_publisher.extras.interfaces import IUoW

MessagingClient = Union[ASBClient, KafkaClient, RabbitMQClient]


class DatabaseResource(resources.Resource):
    def init(
        self, username: str, password: str, host: str, port: int, database: str, dialect: DBDialect, driver: DBDriver
    ) -> Database:
        db = Database(
            username=username, password=password, host=host, port=port, database=database, dialect=dialect, driver=driver
        )
        db.connect()
        return db

    def shutdown(self, resource: Database) -> None:
        resource.close()


class MessageBrokerResource(resources.Resource):
    def init(
        self,
        driver_type: str,
        expected_driver: str,
        client: Type[MessagingClient],
        message_connection_string: str,
        **kwargs: Dict[str, Any],
    ) -> Optional[MessagingClient]:
        return client(message_connection_string, **kwargs) if driver_type == expected_driver else None

    def shutdown(self, resource: Optional[MessagingClient]) -> None:
        if resource:
            resource.close()


class Core(containers.DeclarativeContainer):
    config = providers.Configuration()
    build_info: providers.Provider[Dict] = providers.Dict(
        {
            "build_tag": config.info.tag,
            "build_date": config.info.date,
            "commit_hash": config.info.hash,
        },
    )


class MessageBrokers(containers.DeclarativeContainer):
    config = providers.Configuration()
    messaging_driver_settings = providers.Dependency(instance_of=object)

    broker_client: providers.Provider[MessagingClient] = providers.Selector(
        config.messaging.messaging_driver,
        asb=providers.Resource(
            MessageBrokerResource,
            driver_type=MessagingDriverEnum.ASB.value,
            expected_driver=config.messaging.messaging_driver,
            client=ASBClient,
            message_connection_string=config.messaging.message_broker_connection_string,
            asb_settings=messaging_driver_settings,
        ),
        kafka=providers.Resource(
            MessageBrokerResource,
            driver_type=MessagingDriverEnum.KAFKA.value,
            expected_driver=config.messaging.messaging_driver,
            client=KafkaClient,
            message_connection_string=config.messaging.message_broker_connection_string,
            settings=messaging_driver_settings,
        ),
        rabbitmq=providers.Resource(
            MessageBrokerResource,
            driver_type=MessagingDriverEnum.RABBITMQ.value,
            expected_driver=config.messaging.messaging_driver,
            client=RabbitMQClient,
            message_connection_string=config.messaging.message_broker_connection_string,
            settings=messaging_driver_settings,
        ),
    )


class Datasources(containers.DeclarativeContainer):
    config = providers.Configuration()

    postgres_datasource: providers.Provider[Database] = providers.Resource(
        DatabaseResource,
        username=config.user,
        password=config.password,
        host=config.host,
        port=config.port,
        database=config.db,
        dialect=config.dialect,
        driver=config.driver,
    )

    connection_provider: providers.Provider[ConnectionProvider] = providers.Singleton(
        ConnectionProvider,
        database=postgres_datasource,
    )

    database_uow: providers.Provider[IUoW] = providers.Singleton(
        DatabaseUoW,
        connection_provider=connection_provider,
    )


class Messaging(containers.DeclarativeContainer):
    config = providers.Configuration()
    message_brokers = providers.DependenciesContainer()
    datasources = providers.DependenciesContainer()

    producer: providers.Provider[IMessageProducer] = providers.Selector(
        config.messaging.messaging_driver,
        asb=providers.Singleton(
            ASBProducer,
            client=message_brokers.broker_client,
            topic_name=config.messaging.messaging_driver_settings.topic_name,
        ),
        kafka=providers.Singleton(
            KafkaProducer,
            client=message_brokers.broker_client,
        ),
        rabbitmq=providers.Singleton(
            RabbitMQProducer,
            client=message_brokers.broker_client,
        ),
    )

    message_repo: providers.Singleton[IMessageRepository] = providers.Singleton(
        MessageRepository,
        connection_provider=datasources.connection_provider,
    )
    polling_publisher: providers.Singleton[PollingPublisher] = providers.Singleton(
        PollingPublisher,
        repository=message_repo,
        uow=datasources.database_uow,
        producer=producer,
        polling_period=config.messaging.polling_period,
        batch_size=config.messaging.batch_size,
    )


class Application(containers.DeclarativeContainer):
    config = providers.Configuration()
    messaging_driver_settings = providers.Dependency(instance_of=object)
    core: providers.Container[Core] = providers.Container(
        Core,
        config=config,
    )
    datasources: providers.Container[Datasources] = providers.Container(
        Datasources,
        config=config.database,
    )

    message_brokers: providers.Container[MessageBrokers] = providers.Container(
        MessageBrokers,
        config=config,
        messaging_driver_settings=messaging_driver_settings,
    )
    messaging: providers.Container[Messaging] = providers.Container(
        Messaging,
        config=config,
        message_brokers=message_brokers,
        datasources=datasources,
    )
