CREATE TABLE region_metric_percentile_snapshot (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    region_code VARCHAR(10) NOT NULL,
    category_key VARCHAR(30) NOT NULL,
    metric_key VARCHAR(50) NOT NULL,
    data_version VARCHAR(30) NOT NULL,
    calculation_version VARCHAR(30) NOT NULL,
    display_value DECIMAL(18,6) NOT NULL,
    comparison_value DECIMAL(18,6) NOT NULL,
    direction VARCHAR(30) NOT NULL,
    rank_order INT NOT NULL,
    cohort_size INT NOT NULL,
    top_percent DECIMAL(5,2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_region_metric_percentile_snapshot (
        region_code,
        metric_key,
        data_version,
        calculation_version
    ),
    INDEX idx_metric_percentile_region (region_code),
    INDEX idx_metric_percentile_metric (metric_key),
    INDEX idx_metric_percentile_version (calculation_version),
    CONSTRAINT fk_metric_percentile_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE
);

CREATE TABLE region_category_percentile_snapshot (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    region_code VARCHAR(10) NOT NULL,
    category_key VARCHAR(30) NOT NULL,
    category_score DECIMAL(5,2) NOT NULL,
    feature_version VARCHAR(30) NOT NULL,
    calculation_version VARCHAR(30) NOT NULL,
    rank_order INT NOT NULL,
    cohort_size INT NOT NULL,
    top_percent DECIMAL(5,2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_region_category_percentile_snapshot (
        region_code,
        category_key,
        feature_version,
        calculation_version
    ),
    INDEX idx_category_percentile_region (region_code),
    INDEX idx_category_percentile_category (category_key),
    INDEX idx_category_percentile_version (calculation_version),
    CONSTRAINT fk_category_percentile_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE
);
