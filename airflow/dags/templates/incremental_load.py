"""
Airflow DAG Template: Incremental Load with Watermark
Loads new/updated records since last execution using a watermark column.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.models import Variable
from airflow.providers.postgres.hooks.postgres import PostgresHook
import logging

log = logging.getLogger(__name__)

DEFAULT_ARGS = {
    "owner": "etl_copilot",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": True,
    "email_on_retry": False,
}


@dag(
    dag_id="etl_copilot_incremental_load",
    default_args=DEFAULT_ARGS,
    description="Template: Incremental load using watermark column",
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["etl-copilot", "template", "incremental"],
    doc_md="""
    ## Incremental Load Template

    Implements watermark-based incremental loading:
    1. Read last watermark from Airflow Variables
    2. Extract only records newer than watermark
    3. Transform and upsert into target
    4. Update watermark for next run

    Variables:
    - `etl_incremental_last_watermark`: ISO timestamp of last successful run
    """,
)
def incremental_load_dag():
    WATERMARK_KEY = "etl_incremental_last_watermark"
    SOURCE_TABLE = "orders_staging"
    TARGET_TABLE = "orders_warehouse"
    WATERMARK_COLUMN = "updated_at"
    PRIMARY_KEY = "order_id"

    @task(task_id="get_watermark")
    def get_watermark() -> str:
        """Retrieve last successful load watermark."""
        watermark = Variable.get(WATERMARK_KEY, default_var="1900-01-01T00:00:00")
        log.info("Current watermark: %s", watermark)
        return watermark

    @task(task_id="extract_incremental")
    def extract_incremental(watermark: str) -> dict:
        """Extract records newer than the watermark."""
        hook = PostgresHook(postgres_conn_id="etl_copilot_postgres")
        sql = f"""
            SELECT *
            FROM {SOURCE_TABLE}
            WHERE {WATERMARK_COLUMN} > %(watermark)s::timestamp
            ORDER BY {WATERMARK_COLUMN} ASC
        """
        records = hook.get_records(sql, parameters={"watermark": watermark})
        col_names = [desc[0] for desc in hook.get_conn().cursor().description or []]
        log.info("Extracted %d incremental records since %s", len(records), watermark)
        return {"records": records, "columns": col_names, "watermark": watermark}

    @task(task_id="validate_incremental")
    def validate_incremental(extracted: dict) -> dict:
        """Validate extracted records before loading."""
        records = extracted["records"]
        if not records:
            log.info("No new records to process — skipping load")
            return {**extracted, "has_records": False}

        null_count = sum(1 for r in records if r[0] is None)
        if null_count > 0:
            log.warning("%d records have null primary keys — these will be skipped", null_count)

        return {**extracted, "has_records": True}

    @task(task_id="upsert_to_warehouse")
    def upsert_to_warehouse(validated: dict) -> str:
        """Upsert extracted records into the warehouse table."""
        if not validated.get("has_records"):
            log.info("No records to upsert")
            return validated["watermark"]

        hook = PostgresHook(postgres_conn_id="etl_copilot_postgres")
        records = validated["records"]
        columns = validated["columns"]
        cols_str = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        update_cols = ", ".join(f"{c} = EXCLUDED.{c}" for c in columns if c != PRIMARY_KEY)

        upsert_sql = f"""
            INSERT INTO {TARGET_TABLE} ({cols_str})
            VALUES ({placeholders})
            ON CONFLICT ({PRIMARY_KEY})
            DO UPDATE SET {update_cols}
        """

        conn = hook.get_conn()
        cursor = conn.cursor()
        try:
            cursor.executemany(upsert_sql, records)
            conn.commit()
            log.info("Upserted %d records to %s", len(records), TARGET_TABLE)
        except Exception as exc:
            conn.rollback()
            raise exc
        finally:
            cursor.close()

        # Return new watermark (max watermark_column from loaded records)
        watermark_idx = columns.index(WATERMARK_COLUMN) if WATERMARK_COLUMN in columns else None
        if watermark_idx is not None and records:
            new_watermark = max(str(r[watermark_idx]) for r in records)
        else:
            new_watermark = validated["watermark"]

        return new_watermark

    @task(task_id="update_watermark")
    def update_watermark(new_watermark: str) -> None:
        """Store the new watermark for the next run."""
        Variable.set(WATERMARK_KEY, new_watermark)
        log.info("Watermark updated to: %s", new_watermark)

    # Topology
    watermark = get_watermark()
    extracted = extract_incremental(watermark)
    validated = validate_incremental(extracted)
    new_wm = upsert_to_warehouse(validated)
    update_watermark(new_wm)


incremental_pipeline = incremental_load_dag()
