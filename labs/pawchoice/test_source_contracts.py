"""Additional synthetic source contracts; no private workbooks or key files."""

import tempfile
import unittest
import sqlite3
from contextlib import closing
from pathlib import Path

import ingest
from test_ingest import csvfile, row, sales


class AdditionalSourceContracts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = self.root / "contract.sqlite"
        self.key = b"fictional-test-key-only-000000000"[:32]

    def query(self, sql):
        with closing(sqlite3.connect(self.db)) as conn:
            return conn.execute(sql).fetchall()

    def load_orders(self, rows, name, scope="2026-08-31"):
        p = self.root / name
        csvfile(p, rows)
        return ingest.load(self.db, p, "orders", scope, self.key)

    def test_missing_refund_is_distinct_from_zero(self):
        result = self.load_orders([row("O1", "S1"), row("O2", "S2", "0")], "first.csv")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(
            self.query("SELECT refund_flag,refund_satang FROM latest_orders ORDER BY refund_flag"),
            [("CONSISTENT", 0), ("MISSING", None)],
        )

    def test_absent_order_is_not_deleted_by_new_snapshot(self):
        self.load_orders([row("O1", "S1"), row("O2", "S2")], "first.csv")
        result = self.load_orders([row("O1", "S1", status="Cancelled")], "second.csv", "2026-09-01")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(self.query("SELECT count(*) FROM latest_orders"), [(2,)])
        self.assertEqual(self.query("SELECT count(*) FROM order_snapshot"), [(3,)])

    def test_money_errors_preserve_previous_scope(self):
        self.load_orders([row("O1", "S1")], "first.csv")
        for i, amount in enumerate(["-0.01", "0.001", "NaN", "Infinity"]):
            with self.subTest(amount=amount):
                r = row("O2", "S2")
                r["Order Amount"] = amount
                result = self.load_orders([r], f"bad-{i}.csv", "2026-09-01")
                self.assertEqual(result["status"], "FAIL")
                self.assertIn(result["error_code"], ("INVALID_MONEY", "INVALID_NUMERIC"))
                self.assertEqual(
                    self.query("SELECT count(*),sum(amount_satang) FROM latest_orders"), [(1, 2000)]
                )
                self.assertEqual(self.query("SELECT count(*) FROM sources"), [(1,)])

    def test_return_quantity_exceeds_order(self):
        r = row("O1", "S1")
        r["Sku Quantity of return"] = "2"
        result = self.load_orders([r], "returns.csv")
        self.assertEqual(result["error_code"], "RETURN_QUANTITY_EXCEEDS_ORDER")
        self.assertEqual(self.query("SELECT count(*) FROM order_item_snapshot"), [(0,)])

    def test_future_created_date_is_rejected(self):
        r = row("O1", "S1")
        r["Created Time"] = "01/09/2026 12:00:00"
        result = self.load_orders([r], "future.csv")
        self.assertEqual(result["error_code"], "ORDER_SCOPE_OR_STATUS")
        self.assertEqual(self.query("SELECT count(*) FROM sources"), [(0,)])

    def test_bad_month_then_corrected_source_reconciles(self):
        a = self.root / "aug.xlsx"
        b = self.root / "sep.xlsx"
        sales(a, month=8)
        sales(b, month=9, bad=True)
        self.assertEqual(ingest.load(self.db, a, "sales")["status"], "PASS")
        self.assertEqual(ingest.load(self.db, b, "sales")["error_code"], "MONTH_GMV_MISMATCH")
        self.assertEqual(
            self.query("SELECT count(*),sum(gmv_satang) FROM sales_daily"), [(31, 31000)]
        )
        sales(b, month=9)
        self.assertEqual(ingest.load(self.db, b, "sales")["status"], "PASS")
        self.assertEqual(
            self.query("SELECT count(*),sum(gmv_satang) FROM sales_daily"), [(61, 61000)]
        )
        self.assertTrue(ingest.summary(self.db)["monthly_gmv_reconciled"])
        self.assertEqual(self.query("PRAGMA foreign_key_check"), [])

    def test_order_sum_is_not_multiplied_by_items(self):
        result = self.load_orders([row("O1", "S1"), row("O1", "S2"), row("O2", "S3")], "multi.csv")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(
            self.query("SELECT count(*),sum(amount_satang) FROM latest_orders"), [(2, 4000)]
        )
        self.assertEqual(
            self.query("SELECT count(*),sum(subtotal_satang) FROM latest_items"), [(3, 3000)]
        )
