SELECT
    dataset_code,
    metric_key,
    COUNT(*) AS cnt
FROM cleaned_dataset_value
GROUP BY dataset_code, metric_key;