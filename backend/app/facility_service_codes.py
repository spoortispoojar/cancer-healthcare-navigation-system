
"""
Maps treatment service names to exact facility database service codes.

Only exact catalogue equivalents are included.
This mapping does not imply that a facility offers the service.
Facility verification is checked separately.
"""

SERVICE_NAME_TO_CODE = {
    "Chemotherapy": "CHEMOTHERAPY",
    "Radiation Therapy": "RADIATION",
    "Immunotherapy": "IMMUNOTHERAPY",
}


def map_service_names_to_codes(service_names: list[str]) -> dict:
    mapped_codes = []
    unmapped_services = []

    for service_name in service_names:
        code = SERVICE_NAME_TO_CODE.get(service_name)

        if code:
            mapped_codes.append(code)
        else:
            unmapped_services.append(service_name)

    return {
        "service_codes": list(dict.fromkeys(mapped_codes)),
        "unmapped_services": unmapped_services,
    }
