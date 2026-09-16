import sys
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql import functions as F
from pyspark.sql.window import Window

args = getResolvedOptions(sys.argv, ["JOB_NAME", "S3_BUCKET"])
bucket = args["S3_BUCKET"]
sc = SparkContext()
glue_context = GlueContext(sc)
spark = glue_context.spark_session
job = Job(glue_context)
job.init(args["JOB_NAME"], args)

DATASETS = {
    "orders": {
        "key": ["order_id"],
        "critical_text": ["order_id", "product_id"],
        "numeric": {"quantity": "int", "gross_amount": "double"},
    },
    "transactions": {
        "key": ["transaction_id"],
        "critical_text": ["transaction_id", "account_id"],
        "numeric": {"amount": "double"},
    },
    "payments": {
        "key": ["payment_id"],
        "critical_text": ["payment_id", "transaction_id"],
        "numeric": {"amount": "double"},
    },    "vending_sales": {
        "key": ["sale_id"],
        "critical_text": ["sale_id", "machine_id"],
        "numeric": {"quantity": "int", "amount": "double"},
    },
    "campaign_daily": {
        "key": ["business_date", "campaign_id"],
        "critical_text": ["business_date", "campaign_id"],
        "numeric": {"spend": "double", "revenue": "double"},
    },
    "shop_daily": {
        "key": ["business_date", "shop_id"],
        "critical_text": ["business_date", "shop_id"],
        "numeric": {"orders": "int", "revenue": "double"},
    },
}


def classify_text_status(column_name):
    c = F.col(column_name)
    return (
        F.when(c.isNull(), F.lit("MISSING"))
        .when(c == "", F.lit("EMPTY_STRING"))
        .when(F.trim(c) == "", F.lit("WHITESPACE_ONLY"))
        .otherwise(F.lit("OBSERVED"))
    )


def required_columns(cfg):
    return set(cfg["key"] + cfg["critical_text"] + list(cfg["numeric"].keys()))

def add_audit_columns(df, dataset):
    run_id = F.regexp_extract(F.input_file_name(), r"run_id=([^/]+)", 1)
    run_ts = F.regexp_extract(run_id, r"^(\d{8}T\d{6}Z)", 1)
    return (
        df.withColumn("__source", F.lit(dataset))
        .withColumn("__source_file", F.input_file_name())
        .withColumn("__run_id", run_id)
        .withColumn("__ingested_at", F.to_timestamp(run_ts, "yyyyMMdd'T'HHmmss'Z'"))
        .withColumn("__processed_at", F.current_timestamp())
    )


for dataset, cfg in DATASETS.items():
    raw_path = f"s3://{bucket}/raw/{dataset}/"
    bronze_path = f"s3://{bucket}/bronze/{dataset}/"
    silver_path = f"s3://{bucket}/silver/{dataset}/"
    quarantine_path = f"s3://{bucket}/quarantine/{dataset}/"
    metrics_path = f"s3://{bucket}/silver/_metrics/{dataset}/"

    raw_df = spark.read.option("header", True).csv(raw_path)
    missing_columns = sorted(required_columns(cfg) - set(raw_df.columns))
    if missing_columns:
        schema_error = spark.createDataFrame(
            [(dataset, "MISSING_REQUIRED_COLUMN", ",".join(missing_columns))],
            ["source", "error_code", "error_reason"],
        ).withColumn("detected_at", F.current_timestamp())
        schema_error.write.mode("overwrite").json(f"{quarantine_path}_schema/")
        raise RuntimeError(f"{dataset}: missing required columns {missing_columns}")
    bronze = add_audit_columns(raw_df, dataset)
    bronze.write.mode("overwrite").parquet(bronze_path)

    work = bronze
    for field in cfg["critical_text"]:
        work = work.withColumn(f"{field}__raw", F.col(field))
        work = work.withColumn(f"{field}__value_status", classify_text_status(field))
        work = work.withColumn(
            field,
            F.when(F.col(field).isNull(), None)
            .when(F.trim(F.col(field)) == "", None)
            .otherwise(F.trim(F.col(field))),
        )

    numeric_status_columns = []
    for field, target_type in cfg["numeric"].items():
        raw_col = f"{field}__raw"
        status_col = f"{field}__value_status"
        work = work.withColumn(raw_col, F.col(field))
        work = work.withColumn(status_col, classify_text_status(field))
        numeric_status_columns.append(status_col)
        work = work.withColumn(field, F.expr(f"try_cast(`{field}` as {target_type})"))

    error_conditions = []
    for field in cfg["critical_text"]:
        status = F.col(f"{field}__value_status")
        error_conditions.append(
            F.when(status != "OBSERVED", F.concat(F.lit(f"INVALID_REQUIRED:{field}:"), status))
        )
    for field in cfg["numeric"]:
        raw_col = F.col(f"{field}__raw")
        status = F.col(f"{field}__value_status")
        error_conditions.append(
            F.when(status != "OBSERVED", F.concat(F.lit(f"INVALID_REQUIRED:{field}:"), status))
        )
        error_conditions.append(
            F.when(
                (status == "OBSERVED") & raw_col.isNotNull() & F.col(field).isNull(),
                F.lit(f"PARSE_TO_NULL:{field}"),
            )
        )

    work = work.withColumn("__dq_errors", F.filter(F.array(*error_conditions), lambda x: x.isNotNull()))
    record_key_cols = [F.coalesce(F.col(k).cast("string"), F.lit("<NULL>")) for k in cfg["key"]]
    work = work.withColumn("__record_key", F.concat_ws("|", *record_key_cols))

    duplicate_window = Window.partitionBy(*cfg["key"]).orderBy(F.col("__source_file"))
    work = work.withColumn("__duplicate_rank", F.row_number().over(duplicate_window))
    work = work.withColumn(
        "__dq_errors",
        F.when(
            F.col("__duplicate_rank") > 1,
            F.array_union(F.col("__dq_errors"), F.array(F.lit("DUPLICATE_KEY"))),
        ).otherwise(F.col("__dq_errors")),
    )

    bad = work.filter(F.size(F.col("__dq_errors")) > 0)
    good = work.filter(F.size(F.col("__dq_errors")) == 0).drop("__duplicate_rank")
    quarantine = (
        bad.withColumn("source", F.lit(dataset))
        .withColumn("run_id", F.col("__run_id"))
        .withColumn("record_key", F.col("__record_key"))
        .withColumn("error_code", F.element_at(F.col("__dq_errors"), 1))
        .withColumn("error_reason", F.array_join(F.col("__dq_errors"), ";"))
        .withColumn("detected_at", F.current_timestamp())
        .withColumn("original_payload_reference", F.col("__source_file"))
        .withColumn("resolution_status", F.lit("PENDING"))
    )

    quarantine.write.mode("overwrite").parquet(quarantine_path)
    good.write.mode("overwrite").parquet(silver_path)

    input_rows = bronze.count()
    silver_rows = good.count()
    quarantine_rows = bad.count()
    duplicate_rows = work.filter(F.col("__duplicate_rank") > 1).count()
    parse_to_null_rows = work.filter(
        F.exists(F.col("__dq_errors"), lambda x: x.startswith("PARSE_TO_NULL:"))
    ).count()

    metrics = spark.createDataFrame(
        [(dataset, input_rows, silver_rows, quarantine_rows, duplicate_rows, parse_to_null_rows)],
        [
            "dataset",
            "input_rows",
            "silver_rows",
            "quarantine_rows",
            "duplicate_rows",
            "parse_to_null_rows",
        ],
    ).withColumn("measured_at", F.current_timestamp())
    metrics.coalesce(1).write.mode("overwrite").json(metrics_path)

job.commit()
