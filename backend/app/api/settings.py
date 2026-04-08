from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.risk_config import RiskConfig
from app.models.user import User
from app.schemas.settings import AnalysisWeights, RiskConfigSchema, RiskConfigUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_or_create_risk_config(db: Session, user_id: int) -> RiskConfig:
    config = db.query(RiskConfig).filter(RiskConfig.user_id == user_id).first()
    if not config:
        config = RiskConfig(user_id=user_id)
        db.add(config)
        db.commit()
        db.refresh(config)
    return config


@router.get("/risk", response_model=RiskConfigSchema)
def get_risk_config(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_or_create_risk_config(db, user.id)


@router.put("/risk", response_model=RiskConfigSchema)
def update_risk_config(
    data: RiskConfigUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    config = _get_or_create_risk_config(db, user.id)
    changes = data.model_dump(exclude_none=True)
    for key, value in changes.items():
        setattr(config, key, value)
    db.commit()
    db.refresh(config)
    return config


@router.get("/analysis-weights", response_model=AnalysisWeights)
def get_analysis_weights(user: User = Depends(get_current_user)):
    # For now, return defaults. In future, store per-user.
    return AnalysisWeights()


@router.put("/analysis-weights", response_model=AnalysisWeights)
def update_analysis_weights(
    data: AnalysisWeights,
    user: User = Depends(get_current_user),
):
    # Validate weights sum to 1.0
    total = data.technical + data.fundamental + data.sentiment
    if abs(total - 1.0) > 0.01:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=f"Weights must sum to 1.0 (got {total})")
    return data
