DELETE FROM cleaned_dataset_value
WHERE dataset_code = 'housing_cost';

DELETE FROM dataset_catalog
WHERE dataset_code = 'housing_cost';