"""Independent domains, deliverable types and languages, including legacy records."""

DOMAINS = ("software", "hardware")
TYPE_DOMAINS = {
    "desktop": "software",
    "web": "software",
    "mobile": "software",
    "firmware": "software",
    "service": "software",
    "library": "software",
    "pcb": "hardware",
    "electronics": "hardware",
    "mechanical": "hardware",
}


def unique(values):
    result, seen = [], set()
    for value in values:
        if isinstance(value, str) and value.strip() and value.strip().casefold() not in seen:
            result.append(value.strip())
            seen.add(value.strip().casefold())
    return result


def normalize(value):
    deliverables = unique(value.get("deliverables", []))
    domains = set(value.get("domains", []))
    domains.update(TYPE_DOMAINS[item] for item in deliverables if item in TYPE_DOMAINS)
    return {
        "domains": [item for item in DOMAINS if item in domains],
        "deliverables": deliverables,
        "languages": unique(value.get("languages", [])),
    }


def record_classification(record):
    metadata = record.get("metadata", {})
    value = metadata.get("classification")
    if "root_path" not in record:
        value = value if isinstance(value, dict) else {}
        kind = record.get("kind", "software")
        domain = TYPE_DOMAINS.get(kind, kind)
        return normalize(
            {
                "domains": [domain] if domain in DOMAINS else value.get("domains", []),
                "deliverables": [] if kind in DOMAINS else [kind],
                "languages": value.get("languages", []),
            }
        )
    if isinstance(value, dict):
        return normalize(value)
    # A legacy 'software' record says nothing about whether it is a PC app or a web app.
    kinds = metadata.get("content_types", []) if "root_path" in record else []
    if not isinstance(kinds, list) or not kinds:
        kinds = [record.get("kind", "software")]
    return normalize(
        {
            "domains": [item for item in kinds if item in DOMAINS],
            "deliverables": [item for item in kinds if item not in (*DOMAINS, "mixed")],
            "languages": [],
        }
    )


def project_classification(project, parts=()):
    values = [record_classification(project), *(record_classification(part) for part in parts)]
    return normalize({key: [item for value in values for item in value[key]] for key in values[0]})
