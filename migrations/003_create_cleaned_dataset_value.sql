CREATE TABLE cleaned_dataset_value (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    dataset_code VARCHAR(50) NOT NULL,

    region_code VARCHAR(10) NOT NULL,

    metric_key VARCHAR(50) NOT NULL,
    metric_value DECIMAL(14,4) NOT NULL,

    aggregation_method VARCHAR(30),
    normalization_method VARCHAR(30),

    data_version VARCHAR(30) NOT NULL,

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uq_cleaned_metric (
        dataset_code,
        region_code,
        metric_key,
        data_version
    ),

    INDEX idx_cleaned_region (region_code),
    INDEX idx_cleaned_dataset (dataset_code),

    CONSTRAINT fk_cleaned_dataset_catalog
        FOREIGN KEY (dataset_code)
        REFERENCES dataset_catalog(dataset_code)
        ON DELETE CASCADE,

    CONSTRAINT fk_cleaned_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE
);