SELECT
    r.region_name,
    c.region_code,
    c.dataset_code,
    c.metric_key,
    c.metric_value
FROM cleaned_dataset_value c
JOIN region r
    ON r.region_code = c.region_code
ORDER BY
    c.region_code,
    c.dataset_code,
    c.metric_key
LIMIT 300;