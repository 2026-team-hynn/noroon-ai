from sqlalchemy import BigInteger
from sqlalchemy import Boolean
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import UniqueConstraint
from sqlalchemy.sql import func

from app.core.database import Base


class RegionAnalysisSummarySnapshot(Base):
    __tablename__ = "region_analysis_summary_snapshot"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "snapshot_version",
            name="uq_region_analysis_summary_snapshot",
        ),
        Index("idx_analysis_summary_snapshot_region", "region_code"),
        Index("idx_analysis_summary_snapshot_version", "snapshot_version"),
        Index("idx_analysis_summary_snapshot_status", "status"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    region_code = Column(
        String(10),
        ForeignKey("region.region_code", ondelete="CASCADE"),
        nullable=False,
    )
    snapshot_version = Column(String(50), nullable=False)
    calculation_version = Column(String(50), nullable=False)
    feature_version = Column(String(30), nullable=False)
    rag_version = Column(String(30), nullable=False)
    prompt_version = Column(String(30), nullable=False)
    model_name = Column(String(100), nullable=False)
    summaries_json = Column(JSON, nullable=False)
    content_hash = Column(String(64), nullable=False)
    data_warning = Column(Boolean, nullable=False, default=False)
    status = Column(String(20), nullable=False, default="building")
    generated_at = Column(DateTime, server_default=func.now(), nullable=False)
    activated_at = Column(DateTime, nullable=True)
