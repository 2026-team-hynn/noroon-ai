INSERT INTO dataset_catalog (
    dataset_code,
    dataset_name,
    category_key,
    source_org,
    source_type,
    origin_unit,
    refresh_cycle,
    is_active
)
VALUES (
    'housing_cost',
    '주거비',
    'housing',
    'MOLIT',
    'api',
    'krw_month',
    'monthly',
    TRUE
);