
import sys
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.facility_database import get_facility_db
from app.facility_recommendation import recommend_verified_facilities
from app.schemas import AssessmentRequest
from app.service_mapping import map_support_services
from app.recommendation import recommend_facilities
from app.treatment_mapping import map_treatment_requirements

router = APIRouter()


def get_support_predictor():
    """
    Load and return the trained ML prediction function.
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
    facility_db: Session = Depends(get_facility_db),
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

    # 3. Identify patient support services.
    support_result = map_support_services(
        patient_data,
        support_requirement
    )

    required_support_services = [
        item["service"]
        for item in support_result["services"]
    ]

    # 4. Recommend facilities for patient support services.
    support_facilities = recommend_facilities(
        db=db,
        city=request.city,
        cancer_type=patient_data["cancer_type"],
        required_support_services=required_support_services,
        patient_latitude=request.latitude,
        patient_longitude=request.longitude
    )

    # 5. Map the patient's selected treatment.
    treatment_mapping = map_treatment_requirements(
        patient_data["current_treatment"]
    )

    required_treatment_services = treatment_mapping[
        "required_services"
    ]

    required_service_codes = required_treatment_services

    unmapped_services = treatment_mapping.get(
        "unmapped_services", []
    )

    # 6. Recommend facilities only when the treatment mapping
    # is complete and corresponding service codes are available.
    if unmapped_services:
        treatment_facilities = {
            "status": "PARTIAL_SERVICE_MAPPING",
            "results": [],
            "message": (
                "Some treatment requirements do not have "
                "configured facility database service codes. "
                "Treatment facility matching was withheld "
                "to avoid incomplete recommendations."
            )
        }

    elif not required_service_codes:
        treatment_facilities = {
            "status": "NO_REQUIRED_SERVICES",
            "results": [],
            "message": treatment_mapping["message"]
        }

    else:
        treatment_facilities = recommend_verified_facilities(
            db=facility_db,
            required_service_codes=required_service_codes,
            city=request.city,
            patient_latitude=request.latitude,
            patient_longitude=request.longitude
        )

    # 7. Return both recommendation categories separately.
    return {
        "status": "success",

        "patient_summary": {
            "cancer_type": patient_data["cancer_type"],
            "current_treatment": patient_data["current_treatment"],
            "city": request.city
        },

        "support_requirement": support_requirement,

        "coordination_guidance": support_result[
            "coordination_guidance"
        ],

        "support_services": support_result["services"],

        "recommended_facilities": support_facilities,

        "treatment_service_mapping": {
            "required_services": required_treatment_services,
            "required_service_codes": required_service_codes,
            "unmapped_services": unmapped_services,
            "message": treatment_mapping["message"]
        },

        "treatment_facility_recommendations": treatment_facilities,

        "message": (
            "Healthcare navigation results generated successfully. "
            "Patient support services and verified treatment-facility "
            "matches are presented separately."
        ),

        "disclaimer": support_result["disclaimer"]
    }
