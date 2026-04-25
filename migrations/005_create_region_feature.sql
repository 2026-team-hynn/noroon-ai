CREATE TABLE region_feature (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    region_code VARCHAR(10) NOT NULL,

    housing_score DECIMAL(5,2) NOT NULL,
    noise_score DECIMAL(5,2) NOT NULL,
    safety_score DECIMAL(5,2) NOT NULL,
    convenience_score DECIMAL(5,2) NOT NULL,
    traffic_score DECIMAL(5,2) NOT NULL,
    population_score DECIMAL(5,2) NOT NULL,
    base_score DECIMAL(5,2) NOT NULL,

    feature_version VARCHAR(30) NOT NULL,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uq_region_feature (region_code, feature_version),
    INDEX idx_feature_region (region_code),
    INDEX idx_feature_version (feature_version),

    CONSTRAINT fk_feature_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE
);