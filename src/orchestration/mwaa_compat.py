from __future__ import annotations

import importlib

MWAA_331_OPERATOR_PATHS = {
    "s3_sensor": "airflow.providers.amazon.aws.sensors.s3:S3KeySensor",
    "glue_job": "airflow.providers.amazon.aws.operators.glue:GlueJobOperator",
    "athena_query": "airflow.providers.amazon.aws.operators.athena:AthenaOperator",
    "redshift_data": "airflow.providers.amazon.aws.operators.redshift_data:RedshiftDataOperator",
}


def import_symbol(path: str):
    module_name, symbol_name = path.split(":", 1)
    module = importlib.import_module(module_name)
    return getattr(module, symbol_name)


def validate_operator_imports() -> dict[str, str]:
    results: dict[str, str] = {}
    for name, path in MWAA_331_OPERATOR_PATHS.items():
        symbol = import_symbol(path)
        results[name] = f"{symbol.__module__}.{symbol.__name__}"
    return results
