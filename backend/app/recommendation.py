
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Facility
from app.utils.distance import calculate_distance_km


CANCER_TYPE_MAP = {
    "Breast Cancer": "Breast",
    "Lung Cancer": "Lung",
}


def normalize_service(service: str) -> str:
    """Normalize service names for comparison."""
    return " ".join(service.strip().casefold().split())


def get_city_facilities(
    db: Session,
    city: str,
    cancer_type: str
):
    """Retrieve facilities matching city and cancer type."""

    if not isinstance(city, str) or not city.strip():
        raise ValueError("A valid city is required.")

    if cancer_type not in CANCER_TYPE_MAP:
        raise ValueError(
            "Cancer type must be Breast Cancer or Lung Cancer."
        )

    database_cancer_type = CANCER_TYPE_MAP[cancer_type]

    facilities = (
        db.query(Facility)
        .filter(
            func.lower(Facility.city) == city.strip().lower()
        )
        .all()
    )

    return [
        facility
        for facility in facilities
        if database_cancer_type.casefold() in {
            item.casefold()
            for item in (facility.cancer_types or [])
        }
    ]


def recommend_facilities(
    db: Session,
    city: str,
    cancer_type: str,
    required_support_services: list[str] | None = None,
    patient_latitude: float | None = None,
    patient_longitude: float | None = None
) -> list[dict]:
    """Recommend facilities based on patient support requirements."""

    if required_support_services is None:
        required_support_services = []

    if not isinstance(required_support_services, list):
        raise TypeError("Required support services must be a list.")

    if any(
        not isinstance(service, str) or not service.strip()
        for service in required_support_services
    ):
        raise ValueError(
            "Every requested support service must be a non-empty string."
        )

    if (patient_latitude is None) != (patient_longitude is None):
        raise ValueError(
            "Both patient latitude and longitude must be provided together."
        )

    database_cancer_type = CANCER_TYPE_MAP.get(cancer_type)

    if database_cancer_type is None:
        raise ValueError(
            "Cancer type must be Breast Cancer or Lung Cancer."
        )

    facilities = get_city_facilities(db, city, cancer_type)

    recommendations = []

    for facility in facilities:
        available_support_services = facility.support_services or []

        available_lookup = {
            normalize_service(service): service
            for service in available_support_services
        }

        matched_services = [
            available_lookup[normalize_service(service)]
            for service in required_support_services
            if normalize_service(service) in available_lookup
        ]

        unmatched_services = [
            service
            for service in required_support_services
            if normalize_service(service) not in available_lookup
        ]

        match_count = len(matched_services)
        required_count = len(required_support_services)

        percentage = (
            round(match_count / required_count * 100, 2)
            if required_count else 0
        )

        distance_km = None

        if (
            patient_latitude is not None
            and patient_longitude is not None
            and facility.latitude is not None
            and facility.longitude is not None
        ):
            distance_km = calculate_distance_km(
                patient_latitude,
                patient_longitude,
                facility.latitude,
                facility.longitude
            )

        explanation = [
            f"Located in {facility.city}.",
            f"Lists support for {database_cancer_type} cancer."
        ]

        if matched_services:
            explanation.append(
                "Matching support services: "
                + ", ".join(matched_services) + "."
            )
        elif required_support_services:
            explanation.append(
                "No requested support services are currently "
                "listed for this facility."
            )
        else:
            explanation.append(
                "No additional support services were requested."
            )

        if distance_km is not None:
            explanation.append(
                f"Approximately {distance_km} km from the patient's location."
            )

        recommendations.append({
            "facility_id": facility.id,
            "facility_name": facility.facility_name,
            "city": facility.city,
            "address": facility.address,
            "contact_number": facility.contact_number,
            "facility_type": facility.facility_type,
            "cancer_types": facility.cancer_types,
            "services": facility.services,
            "support_services": available_support_services,
            "matched_support_services": matched_services,
            "unmatched_support_services": unmatched_services,
            "match_score": match_count,
            "match_count": match_count,
            "required_count": required_count,
            "match_percentage": percentage,
            "latitude": facility.latitude,
            "longitude": facility.longitude,
            "distance_km": distance_km,
            "match_explanation": " ".join(explanation),
            "verification_status": "NOT_INDEPENDENTLY_VERIFIED"
        })

    recommendations.sort(
        key=lambda item: (
            -item["match_percentage"],
            item["distance_km"] is None,
            item["distance_km"] if item["distance_km"] is not None else float("inf"),
            item["facility_name"].casefold()
        )
    )

    return recommendations


def recommend_treatment_facilities(
    db: Session,
    city: str,
    cancer_type: str,
    required_treatment_services: list[str] | None = None
) -> dict:
    """
    Recommend facilities based on treatment service matches.

    A database match does not establish independent
    verification or clinical suitability.
    """

    if required_treatment_services is None:
        required_treatment_services = []

    if not isinstance(required_treatment_services, list):
        raise TypeError("Treatment services must be a list.")

    facilities = get_city_facilities(db, city, cancer_type)

    if not required_treatment_services:
        return {
            "status": "NO_REQUIRED_SERVICES",
            "results": [],
            "message": "No treatment services are configured."
        }

    recommendations = []

    for facility in facilities:
        available_services = facility.services or []

        available_lookup = {
            normalize_service(service): service
            for service in available_services
        }

        matched_services = [
            available_lookup[normalize_service(service)]
            for service in required_treatment_services
            if normalize_service(service) in available_lookup
        ]

        unmatched_services = [
            service
            for service in required_treatment_services
            if normalize_service(service) not in available_lookup
        ]

        match_count = len(matched_services)
        required_count = len(required_treatment_services)

        percentage = round(
            match_count / required_count * 100, 2
        )

        recommendations.append({
            "facility_id": facility.id,
            "facility_name": facility.facility_name,
            "city": facility.city,
            "address": facility.address,
            "contact_number": facility.contact_number,
            "facility_type": facility.facility_type,
            "match_count": match_count,
            "required_count": required_count,
            "match_percentage": percentage,
            "matched_services": matched_services,
            "unmatched_service_codes": unmatched_services,
            "verification_status": "NOT_INDEPENDENTLY_VERIFIED",
            "distance_km": None
        })

    recommendations.sort(
        key=lambda item: (
            -item["match_percentage"],
            item["facility_name"].casefold()
        )
    )

    matching_facilities = [
        item for item in recommendations
        if item["match_count"] > 0
    ]

    if matching_facilities:
        status = "DATABASE_MATCHES_FOUND"
        message = (
            "Matching service names were found in the facility "
            "database. Independent verification is still required."
        )
    else:
        status = "NO_MATCHES_FOUND"
        message = (
            "No matching treatment service names were found "
            "in the available facility database."
        )

    return {
        "status": status,
        "results": matching_facilities,
        "message": message
    }
