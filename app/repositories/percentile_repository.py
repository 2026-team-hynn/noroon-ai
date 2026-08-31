from sqlalchemy.orm import Session

from app.models.region_category_percentile_snapshot import (
    RegionCategoryPercentileSnapshot,
)
from app.models.region_metric_percentile_snapshot import (
    RegionMetricPercentileSnapshot,
)


class PercentileRepository:
    @staticmethod
    def replace_metric_snapshots(
        db: Session,
        metric_key: str,
        data_version: str,
        calculation_version: str,
        snapshots: list[dict],
    ) -> int:
        (
            db.query(RegionMetricPercentileSnapshot)
            .filter(
                RegionMetricPercentileSnapshot.metric_key == metric_key,
                RegionMetricPercentileSnapshot.data_version == data_version,
                RegionMetricPercentileSnapshot.calculation_version
                == calculation_version,
            )
            .delete(synchronize_session=False)
        )

        db.add_all(RegionMetricPercentileSnapshot(**snapshot) for snapshot in snapshots)
        db.flush()
        return len(snapshots)

    @staticmethod
    def replace_category_snapshots(
        db: Session,
        category_key: str,
        feature_version: str,
        calculation_version: str,
        snapshots: list[dict],
    ) -> int:
        (
            db.query(RegionCategoryPercentileSnapshot)
            .filter(
                RegionCategoryPercentileSnapshot.category_key == category_key,
                RegionCategoryPercentileSnapshot.feature_version == feature_version,
                RegionCategoryPercentileSnapshot.calculation_version
                == calculation_version,
            )
            .delete(synchronize_session=False)
        )

        db.add_all(
            RegionCategoryPercentileSnapshot(**snapshot) for snapshot in snapshots
        )
        db.flush()
        return len(snapshots)
