
"""
Treatment-based healthcare service mapping.

Maps patient-selected treatment categories to facility
service names for healthcare navigation only.

This module does not diagnose or prescribe treatment.
"""

TREATMENT_SERVICE_MAP = {
    "Chemoradiation": [
        "Chemotherapy",
        "Radiation Therapy"
    ],

    "Chemotherapy": [
        "Chemotherapy"
    ],

    "Chemotherapy + Immunotherapy": [
        "Chemotherapy",
        "Immunotherapy"
    ],

    "Chemotherapy + Radiation therapy": [
        "Chemotherapy",
        "Radiation Therapy"
    ],

    "Chemotherapy + Targeted therapy": [
        "Chemotherapy",
        "Targeted Therapy"
    ],

    "Follow-up only (treatment completed)": [
        "Follow-up Care"
    ],

    "Hormone therapy": [
        "Hormone Therapy"
    ],

    "Immunotherapy": [
        "Immunotherapy"
    ],

    "Not started yet (newly diagnosed)": [],

    "Palliative / supportive care": [
        "Palliative Care",
        "Supportive Care"
    ],

    "Radiation therapy": [
        "Radiation Therapy"
    ],

    "Surgery (lobectomy or segmentectomy)": [
        "Lung Surgery"
    ],

    "Surgery (lumpectomy)": [
        "Breast Surgery"
    ],

    "Surgery (mastectomy)": [
        "Breast Surgery"
    ],

    "Targeted therapy (EGFR/ALK)": [
        "Targeted Therapy"
    ],

    "Targeted therapy (HER2)": [
        "Targeted Therapy"
    ]
}


def map_treatment_requirements(current_treatment: str) -> dict:
    """
    Map the patient's selected treatment to facility service names.

    No substitute service is automatically selected.
    """

    if not isinstance(current_treatment, str):
        raise TypeError("Current treatment must be a string.")

    treatment = current_treatment.strip()

    if not treatment:
        return {
            "status": "NO_TREATMENT_PROVIDED",
            "required_services": [],
            "message": "No current treatment was provided."
        }

    required_services = TREATMENT_SERVICE_MAP.get(treatment)

    if required_services is None:
        return {
            "status": "UNMAPPED_TREATMENT",
            "required_services": [],
            "message": (
                "No treatment-service mapping is configured "
                "for the selected treatment. Further review is required."
            )
        }

    if not required_services:
        return {
            "status": "NO_REQUIRED_SERVICES",
            "required_services": [],
            "message": (
                "No treatment facility services are configured "
                "for this selection."
            )
        }

    return {
        "status": "MAPPED",
        "required_services": required_services.copy(),
        "message": (
            "Treatment mapped to facility service categories "
            "for healthcare navigation only. Database matches "
            "are not independently verified."
        )
    }


# Backward-compatible function name for frontend-branch code.
def map_treatment_services(current_treatment: str) -> dict:
    return map_treatment_requirements(current_treatment)
