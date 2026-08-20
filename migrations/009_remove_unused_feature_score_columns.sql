ALTER TABLE region_feature
    DROP COLUMN traffic_score,
    DROP COLUMN population_score;

ALTER TABLE region_score_snapshot
    DROP COLUMN traffic_score,
    DROP COLUMN population_score;