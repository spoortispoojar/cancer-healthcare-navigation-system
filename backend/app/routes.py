
import sys
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AssessmentRequest
from app.service_mapping import map_support_services
from app.treatment_mapping import map_treatment_services

from app.recommendation import (
    recommend_facilities,
    recommend_treatment_facilities
)


router = APIRouter()


def get_support_predictor():
    """
    Load the trained ML prediction function.
    """

    project_root = Path(__file__).resolve().parents[2]

    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    try:
        from src.ml.predict_support import predict_support_requirement
        return predict_support_requirement

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "ML predictor could not be loaded. "
                "Check the model file and ML dependencies."
            )
        ) from exc


@router.post("/assessment")
def create_assessment(
    request: AssessmentRequest,
    db: Session = Depends(get_db),
    predictor: Callable[[dict], dict] = Depends(get_support_predictor)
):

    # 1. Convert validated patient input into ML feature format.
    patient_data = request.patient.model_dump(by_alias=True)

    # 2. Obtain ML prediction.
    prediction = predictor(patient_data)

    if not isinstance(prediction, dict):
        raise HTTPException(
            status_code=500,
            detail="Invalid ML prediction response."
        )

    support_requirement = prediction.get("support_requirement")

    if support_requirement not in {"Low", "Moderate", "High"}:
        raise HTTPException(
            status_code=500,
            detail="Invalid support requirement returned by predictor."
        )

    # 3. Map healthcare support services.
    support_result = map_support_services(
        patient_data,
        support_requirement
    )

    required_support_services = [
        item["service"]
        for item in support_result["services"]
    ]

    # 4. Recommend support-based facilities.
    support_facilities = recommend_facilities(
        db=db,
        city=request.city,
        cancer_type=patient_data["cancer_type"],
        required_support_services=required_support_services
    )

    # 5. Map selected treatment to required services.
    treatment_result = map_treatment_services(
        patient_data["current_treatment"]
    )

    required_treatment_services = (
        treatment_result["required_services"]
    )

    # 6. Recommend treatment-based facilities.
    treatment_facility_result = recommend_treatment_facilities(
        db=db,
        city=request.city,
        cancer_type=patient_data["cancer_type"],
        required_treatment_services=required_treatment_services
    )

    # 7. Debug information.
    print(
        "DEBUG - Support services:",
        required_support_services,
        flush=True
    )

    print(
        "DEBUG - Treatment mapping:",
        treatment_result,
        flush=True
    )

    print(
        "DEBUG - Treatment facility recommendations:",
        treatment_facility_result,
        flush=True
    )

    # 8. Return structured response.
    return {
        "status": "success",

        "patient_summary": {
            "cancer_type": patient_data["cancer_type"],
            "current_treatment": patient_data["current_treatment"],
            "city": request.city
        },

        "support_requirement": support_requirement,

        "coordination_guidance": (
            support_result["coordination_guidance"]
        ),

        "support_services": support_result["services"],

        "recommended_facilities": support_facilities,

        "treatment_service_mapping": treatment_result,

        "treatment_facility_recommendations": (
            treatment_facility_result
        ),

        "message": (
            "Healthcare navigation recommendations "
            "generated successfully."
        ),

        "disclaimer": support_result["disclaimer"]
    }
