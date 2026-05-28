# Sample Prompts — AI-Powered ETL Copilot

A collection of example prompts demonstrating what the platform can generate.

---

## Basic Data Loading

### 1. CSV to PostgreSQL (Full Load)
```
Load customer data from customers.csv into the customers table.
Remove duplicate records by email address.
Fill null phone numbers with 'UNKNOWN'.
Schedule to run daily at 2 AM UTC.
```

### 2. JSON API Response Ingestion
```
Load JSON data from the /api/orders endpoint into the orders_raw table.
Flatten the nested 'customer' object into individual columns.
Parse the 'order_date' field as a timestamp.
```

### 3. Parquet File Load
```
Load all Parquet files from /data/transactions/*.parquet into transactions_warehouse.
Infer schema automatically from the files.
Add a pipeline_loaded_at timestamp column set to NOW().
```

---

## Data Cleaning

### 4. Email Validation and Cleaning
```
Process the customer_staging table.
Validate email addresses match RFC 5322 format.
Move invalid email records to the customer_invalid table.
Load valid records into customers_clean.
```

### 5. Phone Number Standardization
```
Clean the contacts table.
Standardize all phone numbers in the 'phone' column to E.164 format (+1XXXXXXXXXX).
Remove records where phone number cannot be standardized.
Log rejected records to contacts_rejected with reason.
```

### 6. Address Normalization
```
Process the addresses staging table.
Trim whitespace from all text columns.
Convert state_code to 2-letter uppercase abbreviation.
Validate postal_code is 5 digits for US addresses.
Load cleaned records to addresses_warehouse.
```

---

## Incremental Loads

### 7. Daily Incremental Load
```
Create a daily incremental load from orders_staging to orders_warehouse.
Use the updated_at column as the watermark.
Upsert records using order_id as the primary key.
Skip records with null order_id.
Send email alert on failure.
```

### 8. CDC-Style Load
```
Load only new and modified customer records from customer_source since last run.
Use created_at for inserts and modified_at for updates.
Track watermark in Airflow Variables.
Run hourly between 8 AM and 8 PM UTC.
```

### 9. Lookback Window Load
```
Load orders from the last 7 days from orders_api into orders_recent.
Overwrite the target table on each run.
Schedule to run every 6 hours.
```

---

## Aggregations and Transformations

### 10. Weekly Sales Summary
```
Create a weekly sales aggregation pipeline.
Source: orders table with columns order_id, customer_id, product_id, revenue, order_date.
Target: weekly_sales_summary.
Group by: week (date_trunc('week', order_date)), product_category, region.
Metrics: SUM(revenue), COUNT(DISTINCT order_id), AVG(order_value).
Calculate week-over-week growth percentage.
Schedule weekly on Sunday midnight.
```

### 11. Customer Lifetime Value
```
Calculate customer lifetime value from the orders table.
Group by customer_id.
Compute: total_orders, total_revenue, avg_order_value, first_order_date, last_order_date.
Classify customers as: PLATINUM (>$10K), GOLD ($5K-10K), SILVER ($1K-5K), BRONZE (<$1K).
Load to customer_ltv table, refresh daily.
```

### 12. Product Inventory Snapshot
```
Create a daily snapshot of the products table.
Add snapshot_date = CURRENT_DATE as a partition column.
Include: product_id, sku, name, stock_quantity, reorder_level, last_updated.
Flag products where stock_quantity < reorder_level as 'REORDER'.
Store in product_inventory_history.
```

---

## Data Quality Pipelines

### 13. Comprehensive Customer Validation
```
Validate the customer_raw table with these rules:
- customer_id: must not be null, must be unique
- email: must match email regex pattern, must not be null
- age: must be between 18 and 120
- signup_date: must not be in the future
- country_code: must be a valid 2-letter ISO code
Route passing records to customers_validated.
Route failing records to customers_quarantine with failure_reason.
Generate a validation report with pass/fail counts per rule.
```

### 14. Revenue Anomaly Detection
```
After each load to daily_revenue table, run anomaly detection.
Check if today's total revenue is more than 3 standard deviations from the 30-day rolling average.
If anomaly detected, send alert to Slack and create an entry in revenue_anomalies table.
```

---

## Complex Multi-Step Pipelines

### 15. Full Customer 360 Pipeline
```
Build a customer 360 pipeline that:
1. Loads customer profiles from CRM CSV export
2. Loads transaction history from transactions_staging
3. Loads support tickets from support_api JSON
4. Joins all three on customer_id
5. Calculates: total_spend, ticket_count, satisfaction_score, ltv_segment
6. Loads to customer_360_view
7. Invalidates Redis cache for customer profile API
Schedule daily at 3 AM, retry 3 times on failure.
```

### 16. Multi-Source Order Reconciliation
```
Reconcile orders from two systems:
- Source A: ecommerce_orders (PostgreSQL)
- Source B: erp_orders (CSV daily export)
Match records on order_reference_id.
Identify: matched, only_in_A, only_in_B, amount_mismatch.
Load reconciliation results to order_reconciliation table.
Alert ops team if mismatch rate exceeds 1%.
```

### 17. Schema Mapping with Transformations
```
Map legacy CRM data to new data warehouse schema:
Source fields: cust_no, f_name, l_name, ph_1, ph_2, email_addr, street, city_nm, zip_cd
Target fields: customer_id, first_name, last_name, primary_phone, secondary_phone, email, street_address, city, postal_code
Transform: 
  - Combine ph_1 and ph_2 into primary/secondary
  - Standardize all phones to E.164
  - Convert zip_cd to string with leading zeros preserved
```

---

## Streaming / Near-Real-Time

### 18. Kafka Event Stream to Warehouse
```
Create a pipeline to consume page_view events from Kafka topic 'user-events'.
Parse the JSON payload with fields: user_id, page_url, session_id, timestamp, device_type.
Aggregate into 5-minute buckets: count per page_url per device_type.
Upsert aggregated results to page_view_metrics table every 5 minutes.
```

---

## Documentation / Metadata

### 19. Generate Pipeline Documentation
```
Generate comprehensive documentation for the orders_daily_etl pipeline.
Include: overview, data flow diagram, column descriptions, SLA requirements,
dependency documentation, runbook for common failures, and rollback procedures.
```

### 20. Schema Auto-Documentation
```
Analyze the schema of the customers table and generate:
- Column-level documentation with inferred business meaning
- Data quality assessment summary
- Recommended indexes based on common query patterns
- Suggested partitioning strategy for scale
```
