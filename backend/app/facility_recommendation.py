
"""
Healthcare facility recommendation engine.

Supports:
1. Verified treatment facility recommendations.
2. Verified support-service facility recommendations.
3. General facility listings when verified service matches
   are unavailable.

This is a healthcare navigation feature, not a clinical
recommendation or measure of hospital quality.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.facility_models import Facility, FacilityService
from app.utils.distance import calculate_distance_km


def normalize_service_code(code: str) -> str:
    """Normalize a service code."""
    return code.strip().upper()


def normalize_cancer_type(cancer_type: str | None) -> str | None:
    """Normalize cancer type for catalogue applicability checks."""

    if not cancer_type:
        return None

    value = cancer_type.strip().lower()

    if value.startswith("breast"):
        return "Breast"

    if value.startswith("lung"):
        return "Lung"

    return None


def validate_coordinates(
    patient_latitude: float | None,
    patient_longitude: float | None,
) -> bool:
    """Validate patient coordinates."""

    if (patient_latitude is None) != (patient_longitude is None):
        return False

    if patient_latitude is not None:
        try:
            calculate_distance_km(
                patient_latitude,
                patient_longitude,
                patient_latitude,
                patient_longitude,
            )
        except (ValueError, TypeError):
            return False

    return True


def calculate_facility_distance(
    facility: Facility,
    patient_latitude: float | None,
    patient_longitude: float | None,
):
    """Calculate distance when all coordinates are available."""

    if (
        patient_latitude is not None
        and facility.latitude is not None
        and facility.longitude is not None
    ):
        return calculate_distance_km(
            patient_latitude,
            patient_longitude,
            facility.latitude,
            facility.longitude,
        )

    return None


def sort_facility_results(results: list[dict]) -> None:
    """Rank by service coverage, then distance, then name."""

    results.sort(
        key=lambda item: (
            -item["match_percentage"],
            item["distance_km"] is None,
            (
                item["distance_km"]
                if item["distance_km"] is not None
                else float("inf")
            ),
            item["facility_name"].lower(),
        )
    )


def recommend_verified_facilities(
    db: Session,
    required_service_codes: list[str],
    city: str,
    patient_latitude: float | None = None,
    patient_longitude: float | None = None,
) -> dict:
    """
    Find facilities with verified matches for requested treatment
    services.

    Existing treatment recommendation functionality is preserved.
    Unverified facility-service mappings are excluded.
    """

    if not isinstance(required_service_codes, list):
        return {
            "status": "INVALID_REQUIRED_SERVICES",
            "results": [],
            "message": "Required services must be provided as a list.",
        }

    required_codes = {
        normalize_service_code(code)
        for code in required_service_codes
        if isinstance(code, str) and code.strip()
    }

    if not required_codes:
        return {
            "status": "NO_REQUIRED_SERVICES",
            "results": [],
            "message": (
                "No production facility service mapping is "
                "available for the selected treatment."
            ),
        }

    if not isinstance(city, str) or not city.strip():
        return {
            "status": "INVALID_CITY",
            "results": [],
            "message": "Please provide a valid city.",
        }

    if not validate_coordinates(
        patient_latitude,
        patient_longitude,
    ):
        return {
            "status": "INVALID_COORDINATES",
            "results": [],
            "message": "Patient coordinates are invalid.",
        }

    statement = (
        select(Facility)
        .where(
            Facility.city.ilike(city.strip()),
            ~Facility.name.ilike("TEST ONLY%")
        )
        .options(
            selectinload(Facility.services).selectinload(
                FacilityService.service
            )
        )
    )

    facilities = db.scalars(statement).unique().all()

    results = []

    for facility in facilities:
        matched_services = {}

        for mapping in facility.services:
            service = mapping.service

            if service is None or not mapping.is_verified:
                continue

            service_code = normalize_service_code(
                service.service_code
            )

            if service_code in required_codes:
                matched_services[service_code] = service.service_name

        matched_codes = set(matched_services)

        match_count = len(matched_codes)
        required_count = len(required_codes)

        if match_count == 0:
            continue

        match_percentage = round(
            match_count / required_count * 100,
            2,
        )

        distance_km = calculate_facility_distance(
            facility,
            patient_latitude,
            patient_longitude,
        )

        results.append({
            "facility_id": facility.facility_id,
            "facility_name": facility.name,
            "city": facility.city,
            "address": facility.address,
            "matched_services": list(matched_services.values()),
            "matched_service_codes": sorted(matched_codes),
            "match_count": match_count,
            "required_count": required_count,
            "match_percentage": match_percentage,
            "unmatched_service_codes": sorted(
                required_codes - matched_codes
            ),
            "verification_status": "VERIFIED SERVICE MATCHES",
            "latitude": facility.latitude,
            "longitude": facility.longitude,
            "distance_km": distance_km,
        })

    sort_facility_results(results)

    if results:
        status = "VERIFIED_MATCHES_FOUND"
        message = (
            "Facilities are ranked by verified service coverage, "
            "followed by distance when available. This does not "
            "measure clinical quality or treatment outcomes."
        )
    else:
        status = "NO_VERIFIED_MATCHES"
        message = (
            "No facilities with verified service mappings were "
            "found for the selected treatment in this city."
        )

    return {
        "status": status,
        "results": results,
        "message": message,
    }


def recommend_verified_support_facilities(
    db: Session,
    required_support_service_codes: list[str],
    city: str,
    cancer_type: str | None = None,
    patient_latitude: float | None = None,
    patient_longitude: float | None = None,
) -> dict:
    """
    Find facilities with verified matches for requested support
    catalogue services.

    Only services belonging to the Support category are considered.
    Unverified facility-service mappings are excluded.

    Cancer applicability:
    - Both: applicable to breast and lung cancer.
    - Breast: applicable to breast cancer.
    - Lung: applicable to lung cancer.

    This function does not assume that a facility offers a service
    simply because the service exists in the catalogue.
    """

    if not isinstance(required_support_service_codes, list):
        return {
            "status": "INVALID_REQUIRED_SERVICES",
            "results": [],
            "message": (
                "Required support services must be provided as a list."
            ),
        }

    required_codes = {
        normalize_service_code(code)
        for code in required_support_service_codes
        if isinstance(code, str) and code.strip()
    }

    if not required_codes:
        return {
            "status": "NO_REQUIRED_SERVICES",
            "results": [],
            "message": "No support services were selected for matching.",
        }

    if not isinstance(city, str) or not city.strip():
        return {
            "status": "INVALID_CITY",
            "results": [],
            "message": "Please provide a valid city.",
        }

    if not validate_coordinates(
        patient_latitude,
        patient_longitude,
    ):
        return {
            "status": "INVALID_COORDINATES",
            "results": [],
            "message": "Patient coordinates are invalid.",
        }

    normalized_cancer_type = normalize_cancer_type(cancer_type)

    statement = (
        select(Facility)
        .where(
            Facility.city.ilike(city.strip()),
            ~Facility.name.ilike("TEST ONLY%")
        )
        .options(
            selectinload(Facility.services).selectinload(
                FacilityService.service
            )
        )
    )

    facilities = db.scalars(statement).unique().all()

    results = []

    for facility in facilities:
        matched_services = {}

        for mapping in facility.services:
            service = mapping.service

            # A service must exist and have a verified facility mapping.
            if service is None or not mapping.is_verified:
                continue

            # Only the new Support catalogue entries are considered.
            if service.service_category != "Support":
                continue

            service_code = normalize_service_code(
                service.service_code
            )

            if service_code not in required_codes:
                continue

            # Check cancer applicability when cancer type is known.
            applicability = (
                service.cancer_applicability or "Both"
            ).strip()

            if (
                normalized_cancer_type is not None
                and applicability not in [
                    "Both",
                    normalized_cancer_type
                ]
            ):
                continue

            matched_services[service_code] = service.service_name

        matched_codes = set(matched_services)

        match_count = len(matched_codes)
        required_count = len(required_codes)

        # Do not call a facility a verified match without
        # at least one verified matching support service.
        if match_count == 0:
            continue

        match_percentage = round(
            match_count / required_count * 100,
            2,
        )

        distance_km = calculate_facility_distance(
            facility,
            patient_latitude,
            patient_longitude,
        )

        results.append({
            "facility_id": facility.facility_id,
            "facility_name": facility.name,
            "city": facility.city,
            "address": facility.address,
            "matched_support_services": list(
                matched_services.values()
            ),
            "matched_support_service_codes": sorted(
                matched_codes
            ),
            "match_count": match_count,
            "required_count": required_count,
            "match_percentage": match_percentage,
            "unmatched_support_service_codes": sorted(
                required_codes - matched_codes
            ),
            "verification_status": "VERIFIED SUPPORT SERVICE MATCHES",
            "latitude": facility.latitude,
            "longitude": facility.longitude,
            "distance_km": distance_km,
        })

    sort_facility_results(results)

    if results:
        status = "VERIFIED_SUPPORT_MATCHES_FOUND"
        message = (
            "Facilities are ranked by verified support-service "
            "coverage, followed by distance when available. "
            "This does not measure clinical quality or outcomes."
        )
    else:
        status = "NO_VERIFIED_SUPPORT_MATCHES"
        message = (
            "No facilities with verified mappings for the requested "
            "support services were found in this city."
        )

    return {
        "status": status,
        "results": results,
        "message": message,
    }


def list_general_facilities(
    db: Session,
    city: str,
    required_support_services: list[str] | None = None,
) -> list[dict]:
    """
    Return general facility listings for a city.

    These are not verified support-service recommendations.
    """

    if not isinstance(city, str) or not city.strip():
        return []

    required_support_services = required_support_services or []

    statement = (
        select(Facility)
        .where(
            Facility.city.ilike(city.strip()),
            ~Facility.name.ilike("TEST ONLY%")
        )
        .order_by(Facility.name)
    )

    facilities = db.scalars(statement).all()

    return [
        {
            "facility_id": facility.facility_id,
            "facility_name": facility.name,
            "city": facility.city,
            "address": facility.address,
            "contact_number": None,
            "facility_type": facility.facility_type,
            "matched_support_services": [],
            "unmatched_support_services": required_support_services,
            "match_count": 0,
            "required_count": len(required_support_services),
            "match_percentage": 0,
            "match_explanation": (
                "General healthcare facility listing. "
                "Support services have not been independently "
                "verified for this facility."
            ),
            "verification_status": (
                "GENERAL_LISTING_NOT_SERVICE_VERIFIED"
            ),
        }
        for facility in facilities
    ]
