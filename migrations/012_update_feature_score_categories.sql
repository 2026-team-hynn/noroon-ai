ALTER TABLE region_feature
    CHANGE COLUMN commercial_score convenience_score DECIMAL(5,2) NOT NULL,
    ADD COLUMN education_score DECIMAL(5,2) NOT NULL DEFAULT 0,
    ADD COLUMN traffic_score DECIMAL(5,2) NOT NULL DEFAULT 0,
    DROP COLUMN living_score;

ALTER TABLE region_score_snapshot
    CHANGE COLUMN commercial_score convenience_score DECIMAL(5,2) NOT NULL,
    ADD COLUMN education_score DECIMAL(5,2) NOT NULL DEFAULT 0,
    ADD COLUMN traffic_score DECIMAL(5,2) NOT NULL DEFAULT 0,
    DROP COLUMN living_score;