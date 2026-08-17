ALTER TABLE raw_dataset_value
    ADD COLUMN data_version VARCHAR(30)
    AFTER metric_value;

ALTER TABLE raw_dataset_value
    ADD INDEX idx_raw_data_version (
        data_version
    );