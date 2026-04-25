CREATE TABLE region (
    region_code VARCHAR(10) PRIMARY KEY,
    region_name VARCHAR(100) NOT NULL,
    sigungu_code VARCHAR(10) NOT NULL,
    sigungu_name VARCHAR(100),
    sido_code VARCHAR(10),
    sido_name VARCHAR(100),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);