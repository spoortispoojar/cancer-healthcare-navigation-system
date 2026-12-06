
import sys
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.facility_database import get_facility_db
from app.facility_recommendation import (
    recommend_verified_facilities,
    recommend_verified_support_facilities,
    list_general_facilities,
)
from app.schemas import AssessmentRequest
from app.service_mapping import map_support_services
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

    # 3. Identify patient support services using rule-based mapping.
    support_result = map_support_services(
        patient_data,
        support_requirement
    )

    support_services = support_result["services"]

    # Extract only actual catalogue service codes.
    # Navigation-only services have service_code=None
    # and must not be sent to the facility database.
    required_support_service_codes = [
        item["service_code"]
        for item in support_services
        if item.get("service_code")
    ]

    # 4. Find facilities with verified support-service mappings.
    if required_support_service_codes:
        support_facilities = recommend_verified_support_facilities(
            db=facility_db,
            required_support_service_codes=required_support_service_codes,
            city=request.city,
            cancer_type=patient_data["cancer_type"],
            patient_latitude=request.latitude,
            patient_longitude=request.longitude
        )

    else:
        support_facilities = {
            "status": "NO_REQUIRED_SUPPORT_SERVICES",
            "results": [],
            "required_support_service_codes": [],
            "matched_support_service_codes": [],
            "unmatched_support_service_codes": [],
            "message": (
                "No catalogue-based support services were identified "
                "for this assessment."
            )
        }

    # 5. Retrieve general facilities separately.
    # These are not verified support-service recommendations.
    general_facilities = list_general_facilities(
        db=facility_db,
        city=request.city,
        required_support_services=[
            item["service"]
            for item in support_services
        ]
    )

    # 6. Map the patient's selected treatment.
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

    # 7. Recommend facilities only when treatment mapping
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

    # 8. Return support and treatment recommendations separately.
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

        "support_services": support_services,

        # Backward-compatible field for the existing frontend.
        # Contains only verified support-facility matches.
        "recommended_facilities": general_facilities,

        # Complete support recommendation result, including
        # match status and unmatched service codes.
        "support_facility_recommendations": support_facilities,

        # General listings are kept separate because their
        # support services have not been verified.
        "general_facility_listings": general_facilities,

        "treatment_service_mapping": {
            "required_services": required_treatment_services,
            "required_service_codes": required_service_codes,
            "unmapped_services": unmapped_services,
            "message": treatment_mapping["message"]
        },

        "treatment_facility_recommendations": treatment_facilities,

        "message": (
            "Healthcare navigation results generated successfully. "
            "Support services, verified support-facility matches, "
            "general facility listings, and treatment-facility "
            "recommendations are presented separately."
        ),

        "disclaimer": support_result["disclaimer"]
    }
