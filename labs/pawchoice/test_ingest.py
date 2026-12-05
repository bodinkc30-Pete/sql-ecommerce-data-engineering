import csv, tempfile, unittest, sqlite3, zipfile, calendar
from contextlib import closing
from datetime import date
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring
import ingest


def sales(path, year=2026, month=8, bad=False, drift=False):
    ns = ingest.NS["s"]
    workbook = Element("workbook", xmlns=ns)
    SubElement(SubElement(workbook, "sheets"), "sheet", name="Sheet1")
    sheet = Element("worksheet", xmlns=ns)
    data = SubElement(sheet, "sheetData")
    cols = [chr(i) for i in range(66, 91)] + ["AA", "AB", "AC"]
    headers = ["GMV"] + [f"metric_{i}" for i in range(1, 28)]
    if drift:
        headers[-1] = "changed"
    n = calendar.monthrange(year, month)[1]

    def row(i, vals):
        r = SubElement(data, "row", r=str(i))
        for col, val in vals.items():
            c = SubElement(r, "c", r=col + str(i), t="inlineStr")
            SubElement(SubElement(c, "is"), "t").text = str(val)

    row(1, {"A": f"01/{month:02}/{year}-{n:02}/{month:02}/{year}"})
    row(3, dict(zip(cols, headers)))
    row(9, {"A": "date", **dict(zip(cols, headers))})
    row(
        4,
        {"A": "total", **{c: (str(n * 10 + (1 if bad else 0)) if c == "B" else "0") for c in cols}},
    )
    for i in range(1, n + 1):
        row(
            i + 9,
            {
                "A": f"{i:02}/{month:02}/{year}",
                **{c: ("10" if c == "B" else "10%" if c == "K" else "0") for c in cols},
            },
        )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", tostring(workbook))
        z.writestr("xl/worksheets/sheet1.xml", tostring(sheet))


def row(o, s, refund="", status="Completed"):
    r = dict.fromkeys(ingest.FIELDS, "")
    r.update(
        {
            "Order ID": o,
            "SKU ID": s,
            "Order Status": status,
            "Quantity": "1",
            "Sku Quantity of return": "0",
            "SKU Subtotal After Discount": "10.00",
            "Order Amount": "20.00",
            "Order Refund Amount": refund,
            "Created Time": "01/08/2026 12:00:00\t",
        }
    )
    return r


def csvfile(path, rows, extra="Recipient"):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[*ingest.FIELDS, extra])
        w.writeheader()
        for r in rows:
            w.writerow({**r, extra: "SYNTHETIC_DO_NOT_STORE"})


class PawchoiceTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.root = Path(self.t.name)
        self.db = self.root / "test.sqlite"
        self.key = b"a" * 32

    def tearDown(self):
        self.t.cleanup()

    def query(self, q):
        with closing(sqlite3.connect(self.db)) as c:
            return c.execute(q).fetchall()

    def sale(self, name="a.xlsx", month=8, **kw):
        p = self.root / name
        sales(p, month=month, **kw)
        return ingest.load(self.db, p, "sales")

    def order(self, rows, day="2026-08-31", name="a.csv", key=None, extra="Recipient"):
        p = self.root / name
        csvfile(p, rows, extra)
        return ingest.load(self.db, p, "orders", day, key or self.key)

    def test_month_incremental_and_reconcile(self):
        self.assertEqual(self.sale()["status"], "PASS")
        self.assertEqual(self.sale("b.xlsx", 9)["status"], "PASS")
        s = ingest.summary(self.db)
        self.assertEqual(s["days"], 61)
        self.assertTrue(s["monthly_gmv_reconciled"])

    def test_replay(self):
        self.sale()
        self.assertEqual(ingest.load(self.db, self.root / "a.xlsx", "sales")["status"], "SKIP")
        self.assertEqual(ingest.summary(self.db)["days"], 31)

    def test_mismatch_rolls_back(self):
        self.assertEqual(self.sale(bad=True)["error_code"], "MONTH_GMV_MISMATCH")
        self.assertEqual(ingest.summary(self.db)["sources"], 0)

    def test_schema_drift(self):
        self.sale()
        self.assertEqual(self.sale("b.xlsx", 9, drift=True)["error_code"], "SCHEMA_DRIFT")
        self.assertEqual(ingest.summary(self.db)["months"], 1)

    def test_missing_file_and_recovery(self):
        self.assertEqual(
            ingest.load(self.db, self.root / "missing.xlsx", "sales")["error_code"],
            "SOURCE_MISSING",
        )
        self.assertEqual(self.sale()["status"], "PASS")
        self.assertEqual(
            self.query("select status from runs order by started_at"), [("FAIL",), ("PASS",)]
        )

    def test_order_grain_and_refund_conflict(self):
        self.assertEqual(self.order([row("o", "s1"), row("o", "s2", "1")])["status"], "PASS")
        self.assertEqual(
            self.query("select count(*),sum(amount_satang),refund_flag from latest_orders"),
            [(1, 2000, "CONFLICT")],
        )
        self.assertEqual(self.query("select count(*) from latest_items"), [(2,)])

    def test_snapshot_update(self):
        self.order([row("o", "s1"), row("o", "s2")])
        self.assertEqual(
            self.order([row("o", "s1", status="Cancelled")], "2026-09-01", "b.csv")["status"],
            "PASS",
        )
        self.assertEqual(
            self.query("select count(*),status from latest_orders"), [(1, "Cancelled")]
        )
        self.assertEqual(self.query("select count(*) from latest_items"), [(1,)])

    def test_same_scope_review(self):
        self.order([row("o", "s")])
        self.assertEqual(
            self.order([row("o", "s", status="Cancelled")], name="b.csv")["error_code"],
            "SCOPE_ALREADY_LOADED_REVIEW_REQUIRED",
        )

    def test_duplicate_pair_blocks(self):
        self.assertEqual(
            self.order([row("o", "s"), row("o", "s")])["error_code"],
            "DUPLICATE_OR_AMBIGUOUS_ORDER_SKU",
        )
        self.assertEqual(ingest.summary(self.db)["orders"], 0)

    def test_order_conflict_blocks(self):
        self.assertEqual(
            self.order([row("o", "a"), row("o", "b", status="Cancelled")])["error_code"],
            "ORDER_HEADER_CONFLICT",
        )

    def test_privacy_and_key_change(self):
        self.order([row("raw-order", "raw-sku")])
        self.assertNotIn(b"SYNTHETIC_DO_NOT_STORE", self.db.read_bytes())
        self.assertNotIn(b"raw-order", self.db.read_bytes())
        self.assertEqual(
            self.order([row("o", "s")], "2026-09-01", "b.csv", key=b"b" * 32)["error_code"],
            "TOKEN_KEY_CHANGED",
        )

    def test_csv_schema_drift(self):
        self.order([row("o", "s")])
        self.assertEqual(
            self.order([row("x", "s")], "2026-09-01", "b.csv", extra="Different")["error_code"],
            "SCHEMA_DRIFT",
        )

    def test_percent_preserves_unit(self):
        self.sale()
        v = self.query("select metrics_json from sales_daily limit 1")[0][0]
        import json

        self.assertEqual(
            json.loads(v)["metric_9"], {"value": "0.1", "unit": "explicit_percent_fraction"}
        )


if __name__ == "__main__":
    unittest.main()
