import json
import sys
import time

import boto3
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

args = getResolvedOptions(
    sys.argv,
    ["JOB_NAME", "SOURCE_URI", "OUTPUT_URI", "METRICS_BUCKET", "METRICS_KEY"],
)
sc = SparkContext()
glue = GlueContext(sc)
spark = glue.spark_session
job = Job(glue)
job.init(args["JOB_NAME"], args)

spark.conf.set("spark.sql.shuffle.partitions", "10")
df = spark.read.parquet(args["SOURCE_URI"])
rows = df.count()
source_partitions = df.rdd.getNumPartitions()
repartitioned = df.repartition(10, "event_date")
repartitioned_partitions = repartitioned.rdd.getNumPartitions()
started = time.perf_counter()
(
    repartitioned.write
    .mode("overwrite")
    .partitionBy("event_date")
    .parquet(args["OUTPUT_URI"])
)
write_seconds = time.perf_counter() - started

metrics = {
    "rows": rows,
    "source_partitions": source_partitions,
    "repartitioned_partitions": repartitioned_partitions,
    "target_partitions": 10,
    "write_seconds": write_seconds,
    "spark_shuffle_partitions": int(spark.conf.get("spark.sql.shuffle.partitions")),
}
boto3.client("s3").put_object(
    Bucket=args["METRICS_BUCKET"],
    Key=args["METRICS_KEY"],
    Body=json.dumps(metrics).encode("utf-8"),
    ContentType="application/json",
)
print("PART9_SPARK_METRICS=" + json.dumps(metrics, sort_keys=True))
job.commit()
