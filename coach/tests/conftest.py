import threading
from collections.abc import Iterator

import pytest

from server.app import create_server
from tests.client import Client


@pytest.fixture
def coach() -> Iterator[Client]:
    """실제 HTTP로 이야기하는 코치 서버예요. 비어 있는 포트를 써요."""
    server = create_server(port=0)
    thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    yield Client(server.server_address[1])
    server.shutdown()
    server.server_close()
    thread.join()
