SELECT
    dataset_code,
    region_code,
    metric_key,
    metric_value,
    aggregation_method,
    data_version
FROM cleaned_dataset_value
WHERE dataset_code = 'traffic'
ORDER BY region_code, metric_key;