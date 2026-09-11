CREATE TABLE region_score_snapshot (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    region_code VARCHAR(10) NOT NULL,

    noise_score DECIMAL(5,2) NOT NULL,
    safety_score DECIMAL(5,2) NOT NULL,
    convenience_score DECIMAL(5,2) NOT NULL,

    base_score DECIMAL(5,2) NOT NULL,

    seoul_rank INT NOT NULL,

    feature_version VARCHAR(30) NOT NULL,
    model_version VARCHAR(30) NOT NULL,

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uq_score_snapshot (
        region_code,
        feature_version,
        model_version
    ),

    INDEX idx_snapshot_region (
        region_code
    ),

    INDEX idx_snapshot_feature_version (
        feature_version
    ),

    INDEX idx_snapshot_model_version (
        model_version
    ),

    CONSTRAINT fk_score_snapshot_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE
);