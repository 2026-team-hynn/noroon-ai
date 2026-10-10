from datetime import datetime

from sqlalchemy.orm import Session

from app.models.region_analysis_summary_snapshot import (
    RegionAnalysisSummarySnapshot,
)


class AnalysisSummarySnapshotRepository:
    @staticmethod
    def replace_snapshot(db: Session, values: dict) -> RegionAnalysisSummarySnapshot:
        (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.region_code == values["region_code"],
                RegionAnalysisSummarySnapshot.snapshot_version
                == values["snapshot_version"],
            )
            .delete(synchronize_session=False)
        )
        snapshot = RegionAnalysisSummarySnapshot(**values)
        db.add(snapshot)
        db.flush()
        return snapshot

    @staticmethod
    def get_active_snapshots(
        db: Session,
        region_codes: list[str],
    ) -> list[RegionAnalysisSummarySnapshot]:
        latest = (
            db.query(RegionAnalysisSummarySnapshot.snapshot_version)
            .filter(RegionAnalysisSummarySnapshot.status == "active")
            .order_by(
                RegionAnalysisSummarySnapshot.activated_at.desc(),
                RegionAnalysisSummarySnapshot.snapshot_version.desc(),
            )
            .first()
        )
        if latest is None:
            return []
        return (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.snapshot_version == latest[0],
                RegionAnalysisSummarySnapshot.status == "active",
                RegionAnalysisSummarySnapshot.region_code.in_(region_codes),
            )
            .all()
        )

    @staticmethod
    def activate_version(db: Session, snapshot_version: str) -> int:
        target_count = (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version,
                RegionAnalysisSummarySnapshot.status == "validated",
            )
            .count()
        )
        if target_count == 0:
            raise ValueError("활성화할 검증 완료 snapshot이 없습니다.")

        (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(RegionAnalysisSummarySnapshot.status == "active")
            .update(
                {
                    RegionAnalysisSummarySnapshot.status: "inactive",
                    RegionAnalysisSummarySnapshot.activated_at: None,
                },
                synchronize_session=False,
            )
        )
        (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version,
                RegionAnalysisSummarySnapshot.status == "validated",
            )
            .update(
                {
                    RegionAnalysisSummarySnapshot.status: "active",
                    RegionAnalysisSummarySnapshot.activated_at: datetime.now(),
                },
                synchronize_session=False,
            )
        )
        db.flush()
        return target_count
