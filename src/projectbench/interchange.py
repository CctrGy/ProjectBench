import csv
import io
import json

from pydantic import ValidationError

from .errors import DomainError, require
from .models import CatalogImport, VariantCreate


def catalog_from_csv(content: str):
    reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")))
    require(
        reader.fieldnames and "name" in reader.fieldnames,
        "invalid_csv",
        "El CSV requiere cabecera y una columna name.",
    )
    require(len(reader.fieldnames) == len(set(reader.fieldnames)), "invalid_csv", "Hay columnas repetidas.")
    require(
        set(reader.fieldnames) <= set(VariantCreate.model_fields) | {"id"},
        "invalid_csv",
        "El CSV contiene columnas desconocidas.",
    )
    variants = []
    try:
        for row in reader:
            require(
                len(variants) < 10000 and None not in row and None not in row.values(),
                "invalid_csv",
                "CSV demasiado grande o filas incompletas.",
            )
            row.pop("id", None)  # Identidad anterior informativa; alta crea un nuevo ID.
            for key in ["tags", "references", "specs", "metadata"]:
                if key in row:
                    row[key] = (
                        json.loads(row[key]) if row[key] else ([] if key in {"tags", "references"} else {})
                    )
            if "minimum_stock" in row:
                value = row["minimum_stock"]
                require(value.isdecimal(), "invalid_csv", "minimum_stock debe ser un entero no negativo.")
                row["minimum_stock"] = int(value)
            if not row.get("purchase_date"):
                row.pop("purchase_date", None)
            variants.append(VariantCreate.model_validate(row))
    except (ValueError, ValidationError, csv.Error) as exc:
        raise DomainError(
            "invalid_csv", "El CSV contiene tipos, números o JSON de especificaciones no válidos.", 422
        ) from exc
    return CatalogImport(variants=variants)
