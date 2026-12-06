
import pytest

from app.service_mapping import map_support_services, SYMPTOM_FEATURES


@pytest.fixture
def valid_patient_data():
    patient_data = {
        "cancer_type": "Breast Cancer",
        "needs_caregiver_support": "No",
        "has_transport_to_hospital": "Yes"
    }

    for symptom in SYMPTOM_FEATURES:
        patient_data[symptom] = 0

    return patient_data


def get_service_codes(result):
    return [
        service["service_code"]
        for service in result["services"]
    ]


def get_service_names(result):
    return [
        service["service"]
        for service in result["services"]
    ]


def test_no_specific_support_services(valid_patient_data):
    result = map_support_services(
        valid_patient_data,
        "Low"
    )

    assert result["services"] == []


def test_psychological_support_mapping(valid_patient_data):
    valid_patient_data["Anxiety or low mood"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    assert (
        "PSYCHOLOGICAL_COUNSELLING"
        in get_service_codes(result)
    )


def test_nutrition_support_mapping(valid_patient_data):
    valid_patient_data["Weight loss"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    assert (
        "NUTRITIONAL_COUNSELLING"
        in get_service_codes(result)
    )


def test_transportation_support_mapping(valid_patient_data):
    valid_patient_data["has_transport_to_hospital"] = "No"

    result = map_support_services(
        valid_patient_data,
        "Low"
    )

    assert (
        "SOCIAL_WORK_PATIENT_SUPPORT"
        in get_service_codes(result)
    )

    assert (
        "Transportation Assistance"
        in get_service_names(result)
    )


def test_caregiver_support_mapping(valid_patient_data):
    valid_patient_data["needs_caregiver_support"] = "Sometimes"

    result = map_support_services(
        valid_patient_data,
        "High"
    )

    assert (
        "SOCIAL_WORK_PATIENT_SUPPORT"
        in get_service_codes(result)
    )

    assert (
        "Caregiver Support"
        in get_service_names(result)
    )


def test_symptom_management_mapping(valid_patient_data):
    valid_patient_data["Persistent cough"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    assert (
        "General Symptom-Support Information"
        in get_service_names(result)
    )


def test_rehabilitation_support_mapping(valid_patient_data):
    valid_patient_data["Fatigue"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    assert (
        "PHYSIOTHERAPY_REHABILITATION"
        in get_service_codes(result)
    )


def test_breast_cancer_lymphedema_mapping(valid_patient_data):
    valid_patient_data["cancer_type"] = "Breast Cancer"
    valid_patient_data["Arm swelling (lymphedema)"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    codes = get_service_codes(result)

    assert "LYMPHEDEMA_MANAGEMENT" in codes
    assert "PHYSIOTHERAPY_REHABILITATION" in codes


def test_lung_cancer_pulmonary_rehabilitation_mapping(
    valid_patient_data
):
    valid_patient_data["cancer_type"] = "Lung Cancer"
    valid_patient_data["Persistent cough"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    assert (
        "PULMONARY_REHABILITATION"
        in get_service_codes(result)
    )


def test_pain_management_mapping(valid_patient_data):
    valid_patient_data["Bone pain"] = 1

    result = map_support_services(
        valid_patient_data,
        "Moderate"
    )

    assert "PAIN_MANAGEMENT" in get_service_codes(result)


def test_multiple_services_can_be_returned(valid_patient_data):
    valid_patient_data["Anxiety or low mood"] = 1
    valid_patient_data["Loss of appetite"] = 1
    valid_patient_data["has_transport_to_hospital"] = "No"
    valid_patient_data["needs_caregiver_support"] = "Yes"

    result = map_support_services(
        valid_patient_data,
        "High"
    )

    codes = get_service_codes(result)
    names = get_service_names(result)

    assert "PSYCHOLOGICAL_COUNSELLING" in codes
    assert "NUTRITIONAL_COUNSELLING" in codes
    assert "SOCIAL_WORK_PATIENT_SUPPORT" in codes

    assert "Transportation Assistance" in names
    assert "Caregiver Support" in names


def test_invalid_support_requirement(valid_patient_data):
    with pytest.raises(ValueError):
        map_support_services(
            valid_patient_data,
            "Very High"
        )


def test_missing_mapping_feature(valid_patient_data):
    del valid_patient_data["Fatigue"]

    with pytest.raises(ValueError):
        map_support_services(
            valid_patient_data,
            "Moderate"
        )


def test_invalid_patient_data_type():
    with pytest.raises(TypeError):
        map_support_services(
            [],
            "Low"
        )


def test_disclaimer_is_returned(valid_patient_data):
    result = map_support_services(
        valid_patient_data,
        "Low"
    )

    assert "disclaimer" in result
    assert "not medical diagnoses" in result["disclaimer"]


def test_coordination_guidance_for_all_levels(valid_patient_data):
    for level in ["Low", "Moderate", "High"]:
        result = map_support_services(
            valid_patient_data,
            level
        )

        assert result["support_requirement"] == level
        assert result["coordination_guidance"]
