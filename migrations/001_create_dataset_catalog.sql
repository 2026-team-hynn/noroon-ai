CREATE TABLE dataset_catalog (
    dataset_code VARCHAR(50) PRIMARY KEY,
    dataset_name VARCHAR(150) NOT NULL,
    category_key VARCHAR(30) NOT NULL,

    source_org VARCHAR(100),
    source_type VARCHAR(30),
    origin_unit VARCHAR(30),

    refresh_cycle VARCHAR(50),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);