
"""
Treatment-based healthcare service mapping.

Maps the exact treatment categories accepted
by schemas.py to facility service names.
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


def map_treatment_services(current_treatment: str) -> dict:
    """
    Map the selected treatment to required facility services.
    """

    if not isinstance(current_treatment, str):
        raise ValueError("A valid treatment must be provided.")

    required_services = TREATMENT_SERVICE_MAP.get(
        current_treatment
    )

    if required_services is None:
        return {
            "status": "UNMAPPED_TREATMENT",
            "required_services": [],
            "message": (
                "No treatment-service mapping is configured "
                "for the selected treatment."
            )
        }

    if not required_services:
        return {
            "status": "NO_REQUIRED_SERVICES",
            "required_services": [],
            "message": (
                "No treatment facility services are required "
                "from the configured mapping for this selection."
            )
        }

    return {
        "status": "MAPPED",
        "required_services": required_services,
        "message": (
            "Treatment-service mapping generated successfully."
        )
    }
