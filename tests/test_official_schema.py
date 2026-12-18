import unittest

from shared.protocol.session import (
    SignalingServer,
    merged_registrations,
    official_schema_sql,
    shared_schema_columns,
)


class OfficialSchemaTests(unittest.TestCase):
    def test_schema_sql_creates_shared_tables(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS accounts", official_schema_sql())
        self.assertIn("CREATE TABLE IF NOT EXISTS devices", official_schema_sql())

    def test_sqlite_store_and_postgres_schema_share_columns(self):
        sqlite_columns = shared_schema_columns("sqlite")
        postgres_columns = shared_schema_columns("postgres")

        self.assertEqual(sqlite_columns["accounts"]["columns"], postgres_columns["accounts"]["columns"])
        self.assertEqual(sqlite_columns["devices"]["columns"], postgres_columns["devices"]["columns"])

    def test_cross_instance_registration_visibility(self):
        primary = SignalingServer()
        replica = SignalingServer()
        code = "ABCD EFGH JKLM"

        primary.handle(
            '{"kind":"register_device","device_code":"ABCD EFGH JKLM"}'
        )
        merged_view = merged_registrations([primary, replica])

        self.assertEqual(merged_view[code], "online")
        from shared.protocol.session import Controller

        self.assertEqual(Controller(replica).query(code), "offline")


if __name__ == "__main__":
    unittest.main()
