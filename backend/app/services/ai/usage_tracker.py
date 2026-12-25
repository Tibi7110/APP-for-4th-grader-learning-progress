"""Transactional request reservations, token tracking and estimated cost limits."""
import os
import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path


def _positive_number(value, default=0.0):
    try:
        result = float(value)
        return result if 0 <= result < float("inf") else default
    except (ValueError, TypeError):
        return default


def _day():
    return datetime.now(timezone.utc).date().isoformat()


class UsageTracker:
    def __init__(self, db_path=None, *, connect_factory=None):
        self.db_path = str(db_path or os.getenv("RAISA_DB_PATH") or "data/ai_usage.sqlite")
        self.connect_factory = connect_factory
        if not connect_factory:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._transaction() as con:
            numeric_type = 'DOUBLE PRECISION' if connect_factory else 'REAL'
            con.execute(f"""CREATE TABLE IF NOT EXISTS ai_usage_events (
                id TEXT PRIMARY KEY, day TEXT NOT NULL, created_at TEXT NOT NULL,
                task TEXT NOT NULL, model TEXT NOT NULL, prompt_version TEXT NOT NULL,
                input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0,
                reserved_cost {numeric_type} NOT NULL DEFAULT 0, estimated_cost {numeric_type} NOT NULL DEFAULT 0,
                input_price {numeric_type} NOT NULL DEFAULT 0, output_price {numeric_type} NOT NULL DEFAULT 0,
                status TEXT NOT NULL
            )""")
            con.execute("CREATE INDEX IF NOT EXISTS ai_usage_events_day ON ai_usage_events(day)")
            con.execute("""CREATE TABLE IF NOT EXISTS ai_generic_cache (
                cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL
            )""")

    def _connect(self):
        return self.connect_factory() if self.connect_factory else sqlite3.connect(self.db_path, timeout=10)

    @contextmanager
    def _transaction(self):
        with closing(self._connect()) as con, con:
            yield con

    def reserve(self, settings, task, estimated_input_tokens, max_output_tokens,
                model, prompt_version):
        limit = int(settings.get("daily_request_limit", os.getenv("AI_DAILY_REQUEST_LIMIT", 100)))
        budget = _positive_number(settings.get("budget", settings.get("daily_budget_usd", 0)))
        input_price = _positive_number(settings.get("input_price_per_million"))
        output_price = _positive_number(settings.get("output_price_per_million"))
        # When a cost cap is requested, unknown prices cannot produce a
        # meaningful estimate. Use local fallback until adult configures rates.
        if budget > 0 and (input_price <= 0 or output_price <= 0):
            return None
        reserved = (estimated_input_tokens * input_price + max_output_tokens * output_price) / 1_000_000
        identifier = uuid.uuid4().hex
        with self._transaction() as con:
            if self.connect_factory:
                con.execute("LOCK TABLE ai_usage_events IN SHARE ROW EXCLUSIVE MODE")
            else:
                con.execute("BEGIN IMMEDIATE")
            count, committed = con.execute(
                """SELECT count(*), coalesce(sum(
                     CASE WHEN status IN ('reserved', 'retryable','provider_error','api_error','invalid_response')
                     THEN reserved_cost ELSE estimated_cost END), 0)
                   FROM ai_usage_events WHERE day=?""", (_day(),)
            ).fetchone()
            if limit <= 0 or count >= limit or (budget > 0 and committed + reserved > budget):
                return None
            con.execute("""INSERT INTO ai_usage_events
                        (id, day, created_at, task, model, prompt_version, reserved_cost,
                         input_price, output_price, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (identifier, _day(), datetime.now(timezone.utc).isoformat(),
                         task, model[:150], prompt_version, reserved, input_price,
                         output_price, "reserved"))
        return identifier

    def complete(self, identifier, input_tokens=0, output_tokens=0, status="ok"):
        with self._transaction() as con:
            con.execute("""UPDATE ai_usage_events
                SET input_tokens=?, output_tokens=?, status=?,
                    estimated_cost=(?*input_price+?*output_price)/1000000.0
                WHERE id=? AND status='reserved'""",
                (input_tokens, output_tokens, status, input_tokens, output_tokens, identifier))

    def summary(self):
        with self._transaction() as con:
            row = con.execute(
                """SELECT count(*), coalesce(sum(input_tokens),0),coalesce(sum(output_tokens),0),
                   coalesce(sum(estimated_cost),0),coalesce(sum(CASE WHEN status IN
                   ('reserved','retryable','provider_error','api_error','invalid_response')
                   THEN reserved_cost ELSE estimated_cost END),0)
                   FROM ai_usage_events WHERE day=?""", (_day(),)
            ).fetchone()
        return dict(zip(("requests", "input_tokens", "output_tokens",
                         "estimated_cost_usd", "committed_cost_usd"), row), day_utc=_day())

    def get_cached_explanation(self, key):
        import json
        with self._transaction() as con:
            row = con.execute("SELECT payload FROM ai_generic_cache WHERE cache_key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def cache_explanation(self, key, payload):
        import json
        with self._transaction() as con:
            con.execute("INSERT INTO ai_generic_cache VALUES(?,?,?) ON CONFLICT(cache_key) DO UPDATE SET payload=excluded.payload, created_at=excluded.created_at",
                        (key, json.dumps(payload, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))
            con.execute("""DELETE FROM ai_generic_cache WHERE cache_key IN (
                SELECT cache_key FROM ai_generic_cache ORDER BY created_at DESC LIMIT -1 OFFSET 250
            )""")
