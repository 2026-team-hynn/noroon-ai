CREATE TABLE raw_dataset_value (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    dataset_code VARCHAR(50) NOT NULL,

    source_region_code VARCHAR(30),
    source_region_name VARCHAR(100),

    region_code VARCHAR(10),

    metric_key VARCHAR(50) NOT NULL,
    metric_value DECIMAL(14,4),

    extra_payload JSON,

    collected_at DATETIME,

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_raw_dataset (dataset_code),
    INDEX idx_raw_region (region_code),
    INDEX idx_raw_metric (metric_key),
    INDEX idx_raw_collected (collected_at),

    CONSTRAINT fk_raw_dataset_catalog
        FOREIGN KEY (dataset_code)
        REFERENCES dataset_catalog(dataset_code)
        ON DELETE CASCADE,

    CONSTRAINT fk_raw_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE SET NULL
);