
"""
Treatment-based healthcare service mapping.

Maps patient-selected treatment categories to exact
facility database service codes.

Unmapped treatment requirements are reported separately.

This module does not diagnose or prescribe treatment.
"""

TREATMENT_SERVICE_MAP = {
    "Chemotherapy": ["CHEMOTHERAPY"],

    "Radiation therapy": ["RADIATION"],

    "Immunotherapy": ["IMMUNOTHERAPY"],

    "Surgery (lumpectomy)": ["SURGICAL_ONCOLOGY"],

    "Surgery (mastectomy)": ["SURGICAL_ONCOLOGY"],

    "Surgery (lobectomy or segmentectomy)": [
        "SURGICAL_ONCOLOGY"
    ],

    "Chemoradiation": [
        "CHEMOTHERAPY",
        "RADIATION"
    ],

    "Chemotherapy + Immunotherapy": [
        "CHEMOTHERAPY",
        "IMMUNOTHERAPY"
    ],

    "Chemotherapy + Radiation therapy": [
        "CHEMOTHERAPY",
        "RADIATION"
    ],

    "Chemotherapy + Targeted therapy": [
        "CHEMOTHERAPY"
    ],

    "Hormone therapy": [],

    "Targeted therapy (HER2)": [],

    "Targeted therapy (EGFR/ALK)": [],

    "Follow-up only (treatment completed)": [],

    "Not started yet (newly diagnosed)": [],

    "Palliative / supportive care": []
}


# Treatments for which the current facility database
# does not have a corresponding service-code mapping.
UNMAPPED_TREATMENTS = {
    "Chemotherapy + Targeted therapy": [
        "Targeted Therapy"
    ],
    "Hormone therapy": [
        "Hormone Therapy"
    ],
    "Targeted therapy (HER2)": [
        "Targeted Therapy"
    ],
    "Targeted therapy (EGFR/ALK)": [
        "Targeted Therapy"
    ],
    "Follow-up only (treatment completed)": [
        "Follow-up Care"
    ],
    "Palliative / supportive care": [
        "Palliative Care",
        "Supportive Care"
    ]
}


def map_treatment_requirements(current_treatment: str) -> dict:
    """
    Map the selected treatment to facility service codes.

    Returns service codes and any unmapped requirements.
    """

    if not isinstance(current_treatment, str):
        raise TypeError("Current treatment must be a string.")

    treatment = current_treatment.strip()

    if not treatment:
        return {
            "status": "NO_TREATMENT_PROVIDED",
            "required_services": [],
            "unmapped_services": [],
            "message": "No current treatment was provided."
        }

    required_services = TREATMENT_SERVICE_MAP.get(treatment)

    if required_services is None:
        return {
            "status": "UNMAPPED_TREATMENT",
            "required_services": [],
            "unmapped_services": [treatment],
            "message": (
                "No treatment-service mapping is configured "
                "for the selected treatment."
            )
        }

    unmapped_services = UNMAPPED_TREATMENTS.get(
        treatment, []
    ).copy()

    if unmapped_services:
        status = "PARTIALLY_MAPPED" if required_services else "UNMAPPED_TREATMENT"

        message = (
            "Some treatment requirements do not have "
            "corresponding facility database service codes."
        )

    elif not required_services:
        status = "NO_REQUIRED_SERVICES"

        message = (
            "No facility service codes are configured "
            "for this treatment selection."
        )

    else:
        status = "MAPPED"

        message = (
            "Treatment mapped to facility service codes "
            "for healthcare navigation only. Facility "
            "verification is checked separately."
        )

    return {
        "status": status,
        "required_services": required_services.copy(),
        "unmapped_services": unmapped_services,
        "message": message
    }


def map_treatment_services(current_treatment: str) -> dict:
    """
    Backward-compatible function name.
    """

    return map_treatment_requirements(current_treatment)
