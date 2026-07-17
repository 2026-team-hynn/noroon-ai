CREATE TABLE region_similarity (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,

    region_code VARCHAR(10) NOT NULL,

    similar_region_code VARCHAR(10) NOT NULL,

    rank_order TINYINT NOT NULL,

    similarity_score DECIMAL(5,2) NOT NULL,

    feature_version VARCHAR(30) NOT NULL,
    model_version VARCHAR(30) NOT NULL,

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uq_similarity_pair (
        region_code,
        similar_region_code,
        feature_version,
        model_version
    ),

    UNIQUE KEY uq_similarity_rank (
        region_code,
        rank_order,
        feature_version,
        model_version
    ),

    INDEX idx_similarity_region (
        region_code
    ),

    INDEX idx_similarity_target (
        similar_region_code
    ),

    CONSTRAINT fk_similarity_region
        FOREIGN KEY (region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE,

    CONSTRAINT fk_similarity_target
        FOREIGN KEY (similar_region_code)
        REFERENCES region(region_code)
        ON DELETE CASCADE,

    CONSTRAINT chk_not_same_region
        CHECK (
            region_code <> similar_region_code
        )    
);