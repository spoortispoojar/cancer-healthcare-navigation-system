
"""
Rule-based healthcare support service mapping.

This module is separate from ML prediction.
It maps patient-reported information and the predicted
support requirement level to healthcare catalogue services
and general navigation assistance.
"""

SUPPORT_LEVELS = {"Low", "Moderate", "High"}

SYMPTOM_FEATURES = [
    "Fatigue",
    "Shortness of breath",
    "Nausea",
    "Bone pain",
    "Weight loss",
    "Anxiety or low mood",
    "Loss of appetite",
    "Persistent cough",
    "Sleep difficulty",
    "Breast lump",
    "Breast pain",
    "Chest pain",
    "Tingling or numbness in hands/feet",
    "Shoulder stiffness",
    "Arm swelling (lymphedema)",
    "Skin changes or redness",
    "Hair loss",
    "Coughing up blood",
    "Wheezing",
    "Recurrent chest infections",
    "Hot flashes",
    "Hoarseness",
    "Difficulty swallowing",
    "Skin rash",
    "Nipple discharge",
    "Joint or muscle pain"
]


def map_support_services(
    patient_data: dict,
    support_requirement: str
) -> dict:
    """
    Map patient information to healthcare catalogue services.

    This function is rule-based and does not perform ML prediction.
    """

    if not isinstance(patient_data, dict):
        raise TypeError("Patient data must be a dictionary.")

    if support_requirement not in SUPPORT_LEVELS:
        raise ValueError(
            "Support requirement must be Low, Moderate, or High."
        )

    required_features = [
        "Anxiety or low mood",
        "Loss of appetite",
        "Weight loss",
        "Fatigue",
        "Shoulder stiffness",
        "Arm swelling (lymphedema)",
        "Tingling or numbness in hands/feet",
        "needs_caregiver_support",
        "has_transport_to_hospital"
    ] + SYMPTOM_FEATURES

    missing_features = [
        feature for feature in required_features
        if feature not in patient_data
    ]

    if missing_features:
        raise ValueError(
            f"Missing service mapping features: {missing_features}"
        )

    # Normalize cancer type.
    cancer_type = patient_data.get(
        "Cancer Type",
        patient_data.get("cancer_type", "")
    )

    cancer_type = str(cancer_type).strip().lower()

    if cancer_type.startswith("breast"):
        cancer_type = "Breast"
    elif cancer_type.startswith("lung"):
        cancer_type = "Lung"
    else:
        cancer_type = None

    services = []

    def add_service(
        service_code,
        service_name,
        reason,
        category="Support"
    ):
        services.append({
            "service_code": service_code,
            "service": service_name,
            "service_category": category,
            "reason": reason
        })

    # 1. Psychological counselling
    if patient_data["Anxiety or low mood"] == 1:
        add_service(
            "PSYCHOLOGICAL_COUNSELLING",
            "Psychological Counselling",
            "Anxiety or low mood was reported. "
            "Psychological counselling resources may be relevant."
        )

    # 2. Nutritional counselling
    if (
        patient_data["Loss of appetite"] == 1
        or patient_data["Weight loss"] == 1
    ):
        add_service(
            "NUTRITIONAL_COUNSELLING",
            "Nutritional Counselling",
            "Loss of appetite or weight loss was reported. "
            "Nutritional counselling resources may be relevant."
        )

    # 3. Physiotherapy and rehabilitation
    rehabilitation_symptoms = [
        "Fatigue",
        "Shoulder stiffness",
        "Arm swelling (lymphedema)",
        "Tingling or numbness in hands/feet"
    ]

    if any(
        patient_data[symptom] == 1
        for symptom in rehabilitation_symptoms
    ):
        add_service(
            "PHYSIOTHERAPY_REHABILITATION",
            "Physiotherapy and Rehabilitation",
            "One or more symptoms associated with physical "
            "or functional support were reported."
        )

    # 4. Lymphedema management
    if (
        cancer_type == "Breast"
        and patient_data["Arm swelling (lymphedema)"] == 1
    ):
        add_service(
            "LYMPHEDEMA_MANAGEMENT",
            "Lymphedema Management",
            "Arm swelling (lymphedema) was reported by a "
            "breast cancer patient."
        )

    # 5. Pulmonary rehabilitation
    pulmonary_symptoms = [
        "Shortness of breath",
        "Persistent cough",
        "Wheezing",
        "Recurrent chest infections"
    ]

    if (
        cancer_type == "Lung"
        and any(
            patient_data[symptom] == 1
            for symptom in pulmonary_symptoms
        )
    ):
        add_service(
            "PULMONARY_REHABILITATION",
            "Pulmonary Rehabilitation",
            "Respiratory symptoms were reported. "
            "Pulmonary rehabilitation information may be relevant."
        )

    # 6. Pain management
    pain_symptoms = [
        "Bone pain",
        "Breast pain",
        "Chest pain",
        "Joint or muscle pain"
    ]

    if any(
        patient_data[symptom] == 1
        for symptom in pain_symptoms
    ):
        add_service(
            "PAIN_MANAGEMENT",
            "Pain Management",
            "One or more pain-related symptoms were reported. "
            "Pain management services may be relevant."
        )

    # 7. Social work and patient support
    transport_needed = patient_data[
        "has_transport_to_hospital"
    ] in ["No", "Sometimes"]

    caregiver_needed = patient_data[
        "needs_caregiver_support"
    ] in ["Yes", "Sometimes"]

    if transport_needed or caregiver_needed:
        add_service(
            "SOCIAL_WORK_PATIENT_SUPPORT",
            "Social Work and Patient Support",
            "The patient reported a need for caregiver "
            "or transportation assistance."
        )

    # 8. Transportation assistance
    if transport_needed:
        add_service(
            None,
            "Transportation Assistance",
            "Transport to the hospital is unavailable "
            "or only sometimes available.",
            category="Navigation"
        )

    # 9. Caregiver support
    if caregiver_needed:
        add_service(
            None,
            "Caregiver Support",
            "The patient reported needing caregiver support.",
            category="Navigation"
        )

    # 10. General symptom-support information
    reported_symptoms = [
        symptom for symptom in SYMPTOM_FEATURES
        if patient_data[symptom] == 1
    ]

    if reported_symptoms:
        add_service(
            None,
            "General Symptom-Support Information",
            "The patient reported one or more symptoms. "
            "General information about relevant symptom-support "
            "resources may be useful.",
            category="Navigation"
        )

    coordination_guidance = {
        "Low": (
            "Provide general information about relevant "
            "healthcare support services and facilities."
        ),
        "Moderate": (
            "Provide additional assistance coordinating access "
            "to relevant healthcare support services and facilities."
        ),
        "High": (
            "Provide more comprehensive and coordinated "
            "healthcare navigation across relevant support services "
            "and facilities."
        )
    }

    return {
        "support_requirement": support_requirement,
        "coordination_guidance": coordination_guidance[
            support_requirement
        ],
        "services": services,
        "disclaimer": (
            "These are healthcare navigation suggestions, "
            "not medical diagnoses, treatment recommendations, "
            "or emergency triage decisions."
        )
    }
