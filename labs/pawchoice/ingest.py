"""Private TikTok export adapter. Standard-library only; no personal fields retained."""

import argparse, calendar, csv, hashlib, hmac, io, json, re, secrets, sqlite3, uuid, zipfile
from contextlib import closing
from datetime import datetime, timezone, date
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
FIELDS = (
    "Order ID",
    "SKU ID",
    "Order Status",
    "Order Substatus",
    "Quantity",
    "Sku Quantity of return",
    "SKU Subtotal After Discount",
    "Order Amount",
    "Order Refund Amount",
    "Created Time",
    "Paid Time",
    "Shipped Time",
    "Delivered Time",
    "Cancelled Time",
)
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS token_contract(key_fingerprint TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS sources(hash TEXT PRIMARY KEY,kind TEXT NOT NULL,scope TEXT NOT NULL,header_hash TEXT NOT NULL,loaded_at TEXT NOT NULL,row_count INTEGER NOT NULL,UNIQUE(kind,scope));
CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY,started_at TEXT NOT NULL,finished_at TEXT,status TEXT NOT NULL,kind TEXT NOT NULL,source_hash TEXT,rows INTEGER,error_code TEXT);
CREATE TABLE IF NOT EXISTS sales_daily(day TEXT PRIMARY KEY,source_hash TEXT NOT NULL REFERENCES sources(hash),gmv_satang INTEGER NOT NULL,metrics_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sales_monthly(month TEXT PRIMARY KEY,source_hash TEXT NOT NULL REFERENCES sources(hash),gmv_satang INTEGER NOT NULL,metrics_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS order_snapshot(as_of TEXT NOT NULL,order_key TEXT NOT NULL,source_hash TEXT NOT NULL REFERENCES sources(hash),status TEXT NOT NULL,substatus TEXT,created_at TEXT NOT NULL,paid_at TEXT,shipped_at TEXT,delivered_at TEXT,cancelled_at TEXT,amount_satang INTEGER NOT NULL,refund_satang INTEGER,refund_flag TEXT NOT NULL,PRIMARY KEY(as_of,order_key));
CREATE TABLE IF NOT EXISTS order_item_snapshot(as_of TEXT NOT NULL,order_key TEXT NOT NULL,sku_key TEXT NOT NULL,quantity INTEGER NOT NULL,return_quantity INTEGER NOT NULL,subtotal_satang INTEGER NOT NULL,refund_field_satang INTEGER,PRIMARY KEY(as_of,order_key,sku_key),FOREIGN KEY(as_of,order_key) REFERENCES order_snapshot(as_of,order_key));
CREATE INDEX IF NOT EXISTS ix_order_created ON order_snapshot(created_at);
CREATE INDEX IF NOT EXISTS ix_order_key_asof ON order_snapshot(order_key,as_of DESC);
CREATE VIEW IF NOT EXISTS latest_orders AS SELECT o.* FROM order_snapshot o WHERE as_of=(SELECT max(s.as_of) FROM order_snapshot s WHERE s.order_key=o.order_key);
CREATE VIEW IF NOT EXISTS latest_items AS SELECT i.* FROM order_item_snapshot i JOIN latest_orders o USING(as_of,order_key);
CREATE VIEW IF NOT EXISTS daily_orders AS SELECT substr(created_at,1,10) day,count(*) orders,sum(amount_satang) order_amount_satang,sum(CASE WHEN refund_flag='CONFLICT' THEN 1 ELSE 0 END) refund_conflicts FROM latest_orders GROUP BY 1;
CREATE VIEW IF NOT EXISTS daily_comparison AS SELECT s.day,s.gmv_satang,o.orders,o.order_amount_satang,o.refund_conflicts FROM sales_daily s LEFT JOIN daily_orders o USING(day);
"""


class DataError(ValueError):
    pass


def fail(code):
    raise DataError(code)


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def number(v, blank=False):
    v = str(v).strip()
    if not v and blank:
        return None
    try:
        d = Decimal(v)
    except Exception:
        fail("INVALID_NUMERIC")
    if not d.is_finite():
        fail("INVALID_NUMERIC")
    return d


def money(v, blank=False):
    d = number(v, blank)
    if d is None:
        return None
    if d < 0 or d * 100 != (d * 100).to_integral_value():
        fail("INVALID_MONEY")
    return int(d * 100)


def qty(v):
    d = number(v)
    if d < 0 or d != d.to_integral_value():
        fail("INVALID_QUANTITY")
    return int(d)


def timestamp(v, optional=False):
    s = v.strip()
    if not s and optional:
        return None
    try:
        return datetime.strptime(s, "%d/%m/%Y %H:%M:%S").isoformat()
    except ValueError:
        fail("INVALID_TIMESTAMP")


def token(key, v, domain):
    v = v.strip()
    if not v:
        fail("MISSING_KEY")
    return hmac.new(key, (domain + ":" + v).encode(), hashlib.sha256).hexdigest()


def report_rows(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        workbook = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = workbook.findall("s:sheets/s:sheet", NS)
        if len(sheets) != 1:
            fail("UNEXPECTED_WORKBOOK_SHEETS")
        ss = []
        if "xl/sharedStrings.xml" in z.namelist():
            ss = [
                "".join(t.text or "" for t in x.findall(".//s:t", NS))
                for x in ET.fromstring(z.read("xl/sharedStrings.xml"))
            ]

        def cell(c):
            v = c.find("s:v", NS)
            if c.get("t") == "s" and v is not None:
                return ss[int(v.text)]
            if c.get("t") == "inlineStr":
                return "".join(t.text or "" for t in c.findall(".//s:t", NS))
            if c.find("s:f", NS) is not None and v is None:
                fail("MISSING_FORMULA_CACHE")
            return v.text or "" if v is not None else ""

        # Supported source contract: a single sheet in sheet1.xml.
        rows = {
            int(r.get("r")): {re.sub(r"\d", "", c.get("r")): cell(c) for c in r.findall("s:c", NS)}
            for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).findall(
                "s:sheetData/s:row", NS
            )
        }
    cols = [chr(i) for i in range(66, 91)] + ["AA", "AB", "AC"]
    head = [rows.get(9, {}).get(c, "").strip() for c in cols]
    if (
        len(set(head)) != 28
        or not all(head)
        or head[0] != "GMV"
        or head != [rows.get(3, {}).get(c, "").strip() for c in cols]
    ):
        fail("SALES_SCHEMA_DRIFT")
    period = re.search(r"(\d\d/\d\d/\d{4})-(\d\d/\d\d/\d{4})", rows.get(1, {}).get("A", ""))
    if not period:
        fail("MISSING_REPORT_PERIOD")
    start, end = [datetime.strptime(x, "%d/%m/%Y").date() for x in period.groups()]
    if start.day != 1 or end != date(
        start.year, start.month, calendar.monthrange(start.year, start.month)[1]
    ):
        fail("INVALID_MONTH_SCOPE")

    def metrics(row):
        result = {}
        for c, k in zip(cols, head):
            v = row.get(c, "").strip()
            if v.endswith("%"):
                result[k] = {
                    "value": str(number(v[:-1]) / 100),
                    "unit": "explicit_percent_fraction",
                }
            else:
                result[k] = {"value": str(number(v)), "unit": "source_numeric"}
        return json.dumps(result, ensure_ascii=False, sort_keys=True)

    daily = []
    for i, r in sorted(rows.items()):
        if i < 10:
            continue
        v = r.get("A", "").strip()
        if not v and not any(r.values()):
            continue
        try:
            d = datetime.strptime(v, "%d/%m/%Y").date()
        except ValueError:
            fail("UNEXPECTED_DAILY_ROW")
        daily.append((d.isoformat(), money(r["B"]), metrics(r)))
    expected = [date(start.year, start.month, i).isoformat() for i in range(1, end.day + 1)]
    if sorted(r[0] for r in daily) != expected:
        fail("DAILY_COMPLETENESS")
    monthly = money(rows[4]["B"])
    if sum(r[1] for r in daily) != monthly:
        fail("MONTH_GMV_MISMATCH")
    return start.strftime("%Y-%m"), head, daily, (monthly, metrics(rows[4]))


def orders(data, key, as_of):
    rd = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    head = rd.fieldnames or []
    if len(set(head)) != len(head) or not set(FIELDS) <= set(head):
        fail("ORDER_SCHEMA_DRIFT")
    groups = {}
    items = {}
    for r in rd:
        if None in r or any(v is None for v in r.values()):
            fail("CSV_ROW_WIDTH")
        oid = token(key, r["Order ID"], "order")
        sku = token(key, r["SKU ID"], "sku")
        values = (
            r["Order Status"].strip(),
            r["Order Substatus"].strip(),
            timestamp(r["Created Time"]),
            *[
                timestamp(r[k], True)
                for k in ("Paid Time", "Shipped Time", "Delivered Time", "Cancelled Time")
            ],
            money(r["Order Amount"]),
        )
        if not values[0] or values[2][:10] > as_of:
            fail("ORDER_SCOPE_OR_STATUS")
        refund = money(r["Order Refund Amount"], True)
        if oid in groups:
            if groups[oid][0] != values:
                fail("ORDER_HEADER_CONFLICT")
            groups[oid][1].add(refund)
        else:
            groups[oid] = (values, {refund})
        item = (
            qty(r["Quantity"]),
            qty(r["Sku Quantity of return"]),
            money(r["SKU Subtotal After Discount"]),
            refund,
        )
        if item[1] > item[0]:
            fail("RETURN_QUANTITY_EXCEEDS_ORDER")
        if (oid, sku) in items:
            fail("DUPLICATE_OR_AMBIGUOUS_ORDER_SKU")
        items[oid, sku] = item
    if not groups:
        fail("EMPTY_EXPORT")
    return head, groups, items


def load(db, path, kind, as_of=None, key=None):
    rid = str(uuid.uuid4())
    sha = None
    with closing(sqlite3.connect(db, timeout=30)) as c:
        c.executescript(SCHEMA)
        with c:
            c.execute(
                "INSERT INTO runs(run_id,started_at,status,kind,source_hash) VALUES(?,?,?,?,?)",
                (rid, utc(), "RUNNING", kind, sha),
            )
        try:
            with c:
                c.execute("BEGIN IMMEDIATE")
                try:
                    data = Path(path).read_bytes()
                except FileNotFoundError:
                    fail("SOURCE_MISSING")
                sha = digest(data)
                if kind == "orders":
                    if not key or not as_of:
                        fail("MISSING_ORDER_SCOPE_OR_KEY")
                    fingerprint = hmac.new(
                        key, b"pawchoice-order-key-contract-v1", hashlib.sha256
                    ).hexdigest()
                    old = c.execute("SELECT key_fingerprint FROM token_contract").fetchall()
                    if old and old != [(fingerprint,)]:
                        fail("TOKEN_KEY_CHANGED")
                    if not old:
                        c.execute("INSERT INTO token_contract VALUES(?)", (fingerprint,))
                existing = c.execute(
                    "SELECT kind,scope,row_count FROM sources WHERE hash=?", (sha,)
                ).fetchone()
                if existing:
                    if existing[0] != kind or (kind == "orders" and existing[1] != as_of):
                        fail("SOURCE_SCOPE_CONFLICT")
                    status = "SKIP"
                    n = existing[2]
                else:
                    if kind == "sales":
                        scope, head, daily, month = report_rows(data)
                        n = len(daily)
                    elif kind == "orders":
                        if not key or not as_of:
                            fail("MISSING_ORDER_SCOPE_OR_KEY")
                        scope = date.fromisoformat(as_of).isoformat()
                        head, group, items = orders(data, key, scope)
                        n = len(items)
                    else:
                        fail("UNKNOWN_SOURCE")
                    header = digest(json.dumps(head, ensure_ascii=False).encode())
                    prev = c.execute(
                        "SELECT DISTINCT header_hash FROM sources WHERE kind=?", (kind,)
                    ).fetchall()
                    if prev and prev != [(header,)]:
                        fail("SCHEMA_DRIFT")
                    if c.execute(
                        "SELECT 1 FROM sources WHERE kind=? AND scope=?", (kind, scope)
                    ).fetchone():
                        fail("SCOPE_ALREADY_LOADED_REVIEW_REQUIRED")
                    c.execute(
                        "INSERT INTO sources VALUES(?,?,?,?,?,?)",
                        (sha, kind, scope, header, utc(), n),
                    )
                    if kind == "sales":
                        c.executemany(
                            "INSERT INTO sales_daily VALUES(?,?,?,?)",
                            [(d, sha, a, m) for d, a, m in daily],
                        )
                        c.execute("INSERT INTO sales_monthly VALUES(?,?,?,?)", (scope, sha, *month))
                    else:
                        for oid, (v, refunds) in group.items():
                            flag = (
                                "CONFLICT"
                                if len(refunds) > 1
                                else "MISSING"
                                if refunds == {None}
                                else "CONSISTENT"
                            )
                            refund = next(iter(refunds)) if flag == "CONSISTENT" else None
                            c.execute(
                                "INSERT INTO order_snapshot VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (scope, oid, sha, *v, refund, flag),
                            )
                        c.executemany(
                            "INSERT INTO order_item_snapshot VALUES(?,?,?,?,?,?,?)",
                            [(scope, o, s, *v) for (o, s), v in items.items()],
                        )
                    status = "PASS"
                c.execute(
                    "UPDATE runs SET finished_at=?,status=?,rows=?,source_hash=? WHERE run_id=?",
                    (utc(), status, n, sha, rid),
                )
            return {"run_id": rid, "status": status, "kind": kind, "rows": n}
        except Exception as e:
            code = str(e) if isinstance(e, DataError) else type(e).__name__
            with c:
                c.execute(
                    "UPDATE runs SET finished_at=?,status='FAIL',error_code=?,source_hash=? WHERE run_id=?",
                    (utc(), code, sha, rid),
                )
            return {"run_id": rid, "status": "FAIL", "kind": kind, "error_code": code}


def key_for(root):
    p = root / "order-token.key"
    if not p.exists():
        db = root / "pawchoice.sqlite"
        if db.exists():
            with closing(sqlite3.connect(db)) as c:
                if (
                    c.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='order_snapshot'"
                    ).fetchone()
                    and c.execute("SELECT 1 FROM order_snapshot LIMIT 1").fetchone()
                ):
                    fail("EXISTING_ORDER_KEY_MISSING")
        with p.open("xb") as f:
            f.write(secrets.token_bytes(32))
    key = p.read_bytes()
    if len(key) != 32:
        fail("INVALID_TOKEN_KEY")
    return key


def summary(db):
    with closing(sqlite3.connect(db)) as c:

        def scalar(q):
            return c.execute(q).fetchone()[0]

        return {
            "sources": scalar("SELECT count(*) FROM sources"),
            "months": scalar("SELECT count(*) FROM sales_monthly"),
            "days": scalar("SELECT count(*) FROM sales_daily"),
            "orders": scalar("SELECT count(*) FROM latest_orders"),
            "items": scalar("SELECT count(*) FROM latest_items"),
            "refund_conflicts": scalar(
                "SELECT count(*) FROM latest_orders WHERE refund_flag='CONFLICT'"
            ),
            "monthly_gmv_reconciled": not scalar(
                "SELECT count(*) FROM sales_monthly m WHERE m.gmv_satang != (SELECT sum(d.gmv_satang) FROM sales_daily d WHERE substr(d.day,1,7)=m.month)"
            ),
            "orphan_items": scalar(
                "SELECT count(*) FROM order_item_snapshot i LEFT JOIN order_snapshot o USING(as_of,order_key) WHERE o.order_key IS NULL"
            ),
            "overlap_days": scalar(
                "SELECT count(*) FROM daily_comparison WHERE orders IS NOT NULL"
            ),
            "integrity": scalar("PRAGMA integrity_check"),
            "foreign_key_violations": len(c.execute("PRAGMA foreign_key_check").fetchall()),
        }


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("root", type=Path)
    a.add_argument("source", type=Path)
    a.add_argument("kind", choices=["sales", "orders"])
    a.add_argument("--as-of")
    args = a.parse_args()
    root = args.root.resolve()
    repo = Path(__file__).resolve().parents[2]
    if root == repo or repo in root.parents:
        fail("PRIVATE_ROOT_MUST_BE_OUTSIDE_REPOSITORY")
    root.mkdir(parents=True, exist_ok=True)
    result = load(
        root / "pawchoice.sqlite",
        args.source,
        args.kind,
        args.as_of,
        key_for(root) if args.kind == "orders" else None,
    )
    print(json.dumps(result))
    raise SystemExit(result["status"] == "FAIL")
