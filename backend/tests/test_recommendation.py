
import pytest

from app.database import SessionLocal
from app.models import Facility
from app.recommendation import recommend_facilities


def test_bengaluru_facility_filtering():
    with SessionLocal() as db:
        results = recommend_facilities(
            db,
            city="Bengaluru",
            cancer_type="Breast Cancer"
        )

    assert len(results) == 1
    assert results[0]["facility_name"] == "Sample Cancer Care Centre"


def test_mysuru_facility_filtering():
    with SessionLocal() as db:
        results = recommend_facilities(
            db,
            city="Mysuru",
            cancer_type="Lung Cancer"
        )

    assert len(results) == 1
    assert results[0]["facility_name"] == "Sample Oncology Hospital"


def test_city_filter_is_case_insensitive():
    with SessionLocal() as db:
        results = recommend_facilities(
            db,
            city="bengaluru",
            cancer_type="Breast Cancer"
        )

    assert len(results) == 1
    assert results[0]["city"] == "Bengaluru"


def test_unsupported_city_returns_empty_list():
    with SessionLocal() as db:
        results = recommend_facilities(
            db,
            city="Chennai",
            cancer_type="Breast Cancer"
        )

    assert results == []


def test_invalid_cancer_type_is_rejected():
    with SessionLocal() as db:
        with pytest.raises(ValueError):
            recommend_facilities(
                db,
                city="Bengaluru",
                cancer_type="Other Cancer"
            )


def test_existing_facilities_do_not_claim_unverified_support():
    with SessionLocal() as db:
        results = recommend_facilities(
            db,
            city="Bengaluru",
            cancer_type="Breast Cancer",
            required_support_services=["Psychological support"]
        )

    assert len(results) == 1
    assert results[0]["matched_support_services"] == []
    assert results[0]["unmatched_support_services"] == [
        "Psychological support"
    ]
    assert results[0]["match_score"] == 0


def test_verified_support_services_are_matched_and_ranked():
    with SessionLocal() as db:
        try:
            facility_one = Facility(
                facility_name="Test Facility One",
                city="Test City",
                cancer_types=["Breast"],
                services=[],
                support_services=["Psychological support"],
                address="Test Address One",
                verified_support_services=["Psychological support"],
            )

            facility_two = Facility(
                facility_name="Test Facility Two",
                city="Test City",
                cancer_types=["Breast"],
                services=[],
                support_services=[
                    "Psychological support",
                    "Nutrition support"
                ],
                address="Test Address Two",
                verified_support_services=[
                   "Psychological support",
                   "Nutrition support"
                ],
            )

            db.add_all([facility_one, facility_two])
            db.flush()

            results = recommend_facilities(
                db,
                city="Test City",
                cancer_type="Breast Cancer",
                required_support_services=[
                    "Psychological support",
                    "Nutrition support"
                ]
            )

            assert len(results) == 2
            assert results[0]["facility_name"] == "Test Facility Two"
            assert results[0]["match_score"] == 2
            assert results[1]["facility_name"] == "Test Facility One"
            assert results[1]["match_score"] == 1

        finally:
            db.rollback()


def test_facilities_are_ranked_by_distance():
    with SessionLocal() as db:
        try:
            closer_facility = Facility(
                facility_name="Closer Test Hospital",
                city="Distance Test City",
                cancer_types=["Breast"],
                services=[],
                support_services=["Psychological support"],
                address="Closer Address",
                latitude=12.001,
                longitude=77.000
            )

            farther_facility = Facility(
                facility_name="Farther Test Hospital",
                city="Distance Test City",
                cancer_types=["Breast"],
                services=[],
                support_services=["Psychological support"],
                address="Farther Address",
                latitude=12.010,
                longitude=77.000
            )

            db.add_all([closer_facility, farther_facility])
            db.flush()

            results = recommend_facilities(
                db,
                city="Distance Test City",
                cancer_type="Breast Cancer",
                required_support_services=["Psychological support"],
                patient_latitude=12.000,
                patient_longitude=77.000
            )

            assert len(results) == 2
            assert results[0]["facility_name"] == "Closer Test Hospital"
            assert results[1]["facility_name"] == "Farther Test Hospital"
            assert results[0]["distance_km"] < results[1]["distance_km"]

        finally:
            db.rollback()


def test_facilities_without_coordinates_are_still_recommended():
    with SessionLocal() as db:
        try:
            facility = Facility(
                facility_name="No Coordinates Hospital",
                city="No Coordinates City",
                cancer_types=["Breast"],
                services=[],
                support_services=[],
                address="Test Address"
            )

            db.add(facility)
            db.flush()

            results = recommend_facilities(
                db,
                city="No Coordinates City",
                cancer_type="Breast Cancer",
                patient_latitude=12.000,
                patient_longitude=77.000
            )

            assert len(results) == 1
            assert results[0]["distance_km"] is None

        finally:
            db.rollback()


def test_incomplete_patient_coordinates_are_rejected():
    with SessionLocal() as db:
        with pytest.raises(ValueError):
            recommend_facilities(
                db,
                city="Bengaluru",
                cancer_type="Breast Cancer",
                patient_latitude=12.9716,
                patient_longitude=None
            )
