ALTER TABLE region_feature
    MODIFY COLUMN education_score DECIMAL(5,2) NULL,
    MODIFY COLUMN traffic_score DECIMAL(5,2) NULL;

ALTER TABLE region_score_snapshot
    MODIFY COLUMN education_score DECIMAL(5,2) NULL,
    MODIFY COLUMN traffic_score DECIMAL(5,2) NULL;
