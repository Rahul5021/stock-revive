
import csv
import sqlite3
import tempfile
import unittest

from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import database


class TestDatabase(unittest.TestCase):

    def setUp(self):
        """Create an isolated database for each test."""
        self.temp_folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_folder.cleanup)

        self.data_dir = Path(self.temp_folder.name)

        data_patch = patch.object(
            database, "DATA_DIR", self.data_dir
        )

        db_patch = patch.object(
            database, "DB_PATH", self.data_dir / "test.db"
        )

        data_patch.start()
        self.addCleanup(data_patch.stop)

        db_patch.start()
        self.addCleanup(db_patch.stop)

    def create_test_data(self, sale_date="2026-10-05"):
        """Generate reusable inventory and sales data."""

        inventory = [{
            "snapshot_date": "2026-10-06",
            "sku": "TEST-7",
            "style_id": "TEST",
            "category": "Trainers",
            "size": 7,
            "received_date": "2026-10-01",
            "initial_quantity": 5,
            "quantity_remaining": 4,
            "unit_cost_gbp": 20,
            "selling_price_gbp": 35,
        }]

        sales = [{
            "date": sale_date,
            "sku": "TEST-7",
            "quantity": 1,
            "unit_sale_price_gbp": 35,
        }]

        for filename, rows in [
            ("inventory.csv", inventory),
            ("sales.csv", sales),
        ]:
            with (self.data_dir / filename).open(
                "w", newline="", encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file, fieldnames=list(rows[0])
                )

                writer.writeheader()
                writer.writerows(rows)

    def initialise_test_database(self):
        """Import valid test data."""
        self.create_test_data()
        database.initialise_database()

    def get_database_state(self):
        """Return inventory, sales count and snapshot date."""

        with closing(database.connect()) as connection:

            remaining = connection.execute(
                """
                SELECT quantity_remaining
                FROM inventory
                WHERE sku = ?
                """,
                ("TEST-7",)
            ).fetchone()[0]

            sales_count = connection.execute(
                "SELECT COUNT(*) FROM sales"
            ).fetchone()[0]

            snapshot = connection.execute(
                """
                SELECT value FROM metadata
                WHERE key = 'snapshot_date'
                """
            ).fetchone()[0]

        return remaining, sales_count, snapshot

    def test_sale_before_arrival_rejected_without_partial_import(self):
        """Invalid historical sales must not partially import."""

        self.create_test_data(sale_date="2026-09-30")

        with self.assertRaisesRegex(
            ValueError, "precedes stock arrival"
        ):
            database.initialise_database()

        with closing(database.connect()) as connection:
            for table in ["inventory", "sales", "metadata"]:

                count = connection.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]

                self.assertEqual(count, 0, table)

    def test_successful_sale_reduces_inventory(self):
        """A valid sale must update inventory and sales."""

        self.initialise_test_database()

        sale_id = database.record_sale(
            "TEST-7", 2, 35, "2026-10-07"
        )

        self.assertIsNotNone(sale_id)

        self.assertEqual(
            self.get_database_state(),
            (2, 2, "2026-10-07")
        )

        with closing(database.connect()) as connection:

            sale = connection.execute(
                """
                SELECT *
                FROM sales
                WHERE sale_id = ?
                """,
                (sale_id,)
            ).fetchone()

            self.assertIsNotNone(sale)
            self.assertEqual(sale["sku"], "TEST-7")
            self.assertEqual(sale["quantity"], 2)
            self.assertEqual(sale["unit_sale_price_pence"], 3500)
            self.assertEqual(sale["unit_cost_pence"], 2000)
            self.assertEqual(sale["date"], "2026-10-07")

    def test_overselling_is_rejected(self):
        """Selling more than available stock must fail."""

        self.initialise_test_database()

        before = self.get_database_state()

        with self.assertRaisesRegex(
            ValueError, "Only 4 pairs are available"
        ):
            database.record_sale(
                "TEST-7", 6, 35, "2026-10-07"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_selling_all_available_stock(self):
        """Selling exactly the available quantity is valid."""

        self.initialise_test_database()

        database.record_sale(
            "TEST-7", 4, 35, "2026-10-07"
        )

        self.assertEqual(
            self.get_database_state(),
            (0, 2, "2026-10-07")
        )

    def test_sale_when_out_of_stock_is_rejected(self):
        """Additional sales must fail when stock reaches zero."""

        self.initialise_test_database()

        database.record_sale(
            "TEST-7", 4, 35, "2026-10-07"
        )

        before = self.get_database_state()

        with self.assertRaisesRegex(
            ValueError, "Only 0 pairs are available"
        ):
            database.record_sale(
                "TEST-7", 1, 35, "2026-10-07"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_invalid_quantities_are_rejected(self):
        """Reject invalid quantity types and values."""

        self.initialise_test_database()

        before = self.get_database_state()

        invalid_quantities = [
            0, -1, 2.5, 3.0, "2", True, False, None
        ]

        for quantity in invalid_quantities:

            with self.subTest(quantity=quantity):

                with self.assertRaisesRegex(
                    ValueError,
                    "Quantity must be a positive whole number"
                ):
                    database.record_sale(
                        "TEST-7",
                        quantity,
                        35,
                        "2026-10-07"
                    )

                self.assertEqual(
                    self.get_database_state(), before
                )

    def test_unknown_sku_is_rejected(self):
        """Sales cannot reference nonexistent inventory."""

        self.initialise_test_database()

        before = self.get_database_state()

        with self.assertRaisesRegex(
            ValueError, "does not exist"
        ):
            database.record_sale(
                "UNKNOWN", 1, 35, "2026-10-07"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_backdated_sale_is_rejected(self):
        """New sales cannot precede the inventory snapshot."""

        self.initialise_test_database()

        before = self.get_database_state()

        with self.assertRaisesRegex(
            ValueError, "Sale date must be on or after"
        ):
            database.record_sale(
                "TEST-7", 1, 35, "2026-10-05"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_future_sale_is_rejected(self):
        """Future sales must not be recorded."""

        self.initialise_test_database()

        before = self.get_database_state()

        tomorrow = (
            date.today() + timedelta(days=1)
        ).isoformat()

        with self.assertRaisesRegex(
            ValueError, "Sale date cannot be in the future"
        ):
            database.record_sale(
                "TEST-7", 1, 35, tomorrow
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_invalid_date_format_is_rejected(self):
        """Malformed dates must not modify the database."""

        self.initialise_test_database()

        before = self.get_database_state()

        with self.assertRaises(ValueError):
            database.record_sale(
                "TEST-7", 1, 35, "invalid-date"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_negative_price_is_rejected(self):
        """Negative sale prices must fail validation."""

        self.initialise_test_database()

        before = self.get_database_state()

        with self.assertRaisesRegex(
            ValueError, "non-negative amount"
        ):
            database.record_sale(
                "TEST-7", 1, -35, "2026-10-07"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_transaction_rolls_back_when_sale_insert_fails(self):
        """Inventory must be restored if sales insertion fails."""

        self.initialise_test_database()

        before = self.get_database_state()

        # Simulate a database failure during sales insertion.
        with closing(database.connect()) as connection, connection:

            connection.execute("""
                CREATE TRIGGER reject_sale_insert
                BEFORE INSERT ON sales
                BEGIN
                    SELECT RAISE(
                        ABORT, 'Simulated sales failure'
                    );
                END;
            """)

        with self.assertRaisesRegex(
            sqlite3.IntegrityError,
            "Simulated sales failure"
        ):
            database.record_sale(
                "TEST-7", 2, 35, "2026-10-07"
            )

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_database_initialisation_is_idempotent(self):
        """Repeated initialisation must not duplicate records."""

        self.initialise_test_database()

        before = self.get_database_state()

        database.initialise_database()

        self.assertEqual(
            self.get_database_state(), before
        )

    def test_money_conversion(self):
        """Monetary values must convert accurately to pence."""

        test_cases = [
            (35, 3500),
            (49.99, 4999),
            ("19.99", 1999),
            ("10.005", 1001),
            ("10.004", 1000),
            (0, 0),
        ]

        for value, expected in test_cases:

            with self.subTest(value=value):

                self.assertEqual(
                    database.to_pence(value),
                    expected
                )


if __name__ == "__main__":
    unittest.main()
