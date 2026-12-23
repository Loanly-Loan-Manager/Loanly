from loanly.db import PostgresConnection


class FakeConnection:
    def execute(self, query, parameters):
        self.query = query
        self.parameters = parameters
        return "cursor"


def test_postgres_connection_translates_sqlite_placeholders():
    connection = FakeConnection()
    db = PostgresConnection(connection)

    cursor = db.execute("SELECT id FROM users WHERE email = ? AND is_deleted = ?", (
        "alex@example.com",
        0,
    ))

    assert cursor == "cursor"
    assert connection.query == "SELECT id FROM users WHERE email = %s AND is_deleted = %s"
    assert connection.parameters == ("alex@example.com", 0)


def test_postgres_connection_skips_sqlite_only_begin_immediate():
    connection = FakeConnection()
    db = PostgresConnection(connection)

    assert db.execute("BEGIN IMMEDIATE") is None
    assert not hasattr(connection, "query")
