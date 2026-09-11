ALTER TABLE region_feature
    CHANGE COLUMN convenience_score commercial_score DECIMAL(5,2) NOT NULL,
    ADD COLUMN living_score DECIMAL(5,2) NOT NULL DEFAULT 0,
    DROP COLUMN housing_score;

ALTER TABLE region_score_snapshot
    CHANGE COLUMN convenience_score commercial_score DECIMAL(5,2) NOT NULL,
    ADD COLUMN living_score DECIMAL(5,2) NOT NULL DEFAULT 0,
    DROP COLUMN housing_score;