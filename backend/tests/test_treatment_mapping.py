
import pytest

from app.treatment_mapping import map_treatment_requirements


@pytest.mark.parametrize(
    "treatment, expected_services",
    [
        ("Chemotherapy", ["CHEMOTHERAPY"]),
        ("Radiation therapy", ["RADIATION"]),
        ("Surgery (lumpectomy)", ["SURGICAL_ONCOLOGY"]),
        ("Surgery (mastectomy)", ["SURGICAL_ONCOLOGY"]),
        (
            "Surgery (lobectomy or segmentectomy)",
            ["SURGICAL_ONCOLOGY"],
        ),
        ("Immunotherapy", ["IMMUNOTHERAPY"]),
        (
            "Chemoradiation",
            ["CHEMOTHERAPY", "RADIATION"],
        ),
        (
            "Chemotherapy + Immunotherapy",
            ["CHEMOTHERAPY", "IMMUNOTHERAPY"],
        ),
        (
            "Chemotherapy + Radiation therapy",
            ["CHEMOTHERAPY", "RADIATION"],
        ),
    ],
)
def test_supported_treatments_map_correctly(
    treatment, expected_services
):
    result = map_treatment_requirements(treatment)

    assert result["required_services"] == expected_services
    assert result["message"]


@pytest.mark.parametrize(
    "treatment",
    [
        "Hormone therapy",
        "Targeted therapy (HER2)",
        "Targeted therapy (EGFR/ALK)",
        "Follow-up only (treatment completed)",
        "Not started yet (newly diagnosed)",
        "Palliative / supportive care",
    ],
)
def test_unsupported_treatments_return_no_service_codes(treatment):
    result = map_treatment_requirements(treatment)

    assert result["required_services"] == []
    assert result["message"]


def test_treatment_name_with_extra_spaces_is_handled():
    result = map_treatment_requirements("  Radiation therapy  ")

    assert result["required_services"] == ["RADIATION"]
