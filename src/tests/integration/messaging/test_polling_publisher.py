from contextlib import suppress

import pytest
from transactional_messaging import MessageInfo


@pytest.fixture
def message_info():
    yield MessageInfo(
        destination="faraway",
        payload=b"[someting]",
        headers={"Autorization": "token"},
    )


def test_polling_publisher_basic__message_produced(
    database_uow,
    message_repo,
    run_polling_step,
    message_info,
    produced_messages,
):
    with database_uow:
        message_repo.insert(message_info)
        database_uow.commit()

    run_polling_step()

    assert len(produced_messages) == 1
