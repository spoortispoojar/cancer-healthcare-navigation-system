
"""
Production treatment-to-service mapping.

Maps patient-selected treatment options to facility database
service codes. This supports healthcare navigation only.
It does not diagnose or prescribe treatment.
"""

TREATMENT_SERVICE_MAP = {
    "Chemotherapy": ["CHEMOTHERAPY"],
    "Radiation therapy": ["RADIATION"],

    "Surgery (lumpectomy)": ["SURGICAL_ONCOLOGY"],
    "Surgery (mastectomy)": ["SURGICAL_ONCOLOGY"],
    "Surgery (lobectomy or segmentectomy)": ["SURGICAL_ONCOLOGY"],

    "Immunotherapy": ["IMMUNOTHERAPY"],

    "Chemoradiation": [
        "CHEMOTHERAPY",
        "RADIATION",
    ],

    "Chemotherapy + Immunotherapy": [
        "CHEMOTHERAPY",
        "IMMUNOTHERAPY",
    ],

    "Chemotherapy + Radiation therapy": [
        "CHEMOTHERAPY",
        "RADIATION",
    ],
}


def map_treatment_requirements(current_treatment: str) -> dict:
    """
    Map a patient's selected treatment to production service codes.

    Treatments without a configured service mapping return an
    empty list. No substitute service is automatically selected.
    """

    if not isinstance(current_treatment, str):
        raise TypeError("Current treatment must be a string.")

    treatment = current_treatment.strip()

    if not treatment:
        return {
            "required_services": [],
            "message": "No current treatment was provided.",
        }

    required_services = TREATMENT_SERVICE_MAP.get(treatment)

    if required_services is None:
        return {
            "required_services": [],
            "message": (
                "No production facility service mapping is "
                "configured for this treatment. "
                "Further review is required."
            ),
        }

    return {
        "required_services": required_services.copy(),
        "message": (
            "Treatment mapped to facility service categories "
            "for healthcare navigation only. "
            "The database may not contain verified facilities "
            "for every mapped service."
        ),
    }
