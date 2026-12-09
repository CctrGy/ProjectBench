from __future__ import annotations

import json
from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    SecretStr,
    StrictBool,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

from .classification import normalize

Text = Annotated[StrictStr, Field(min_length=1, max_length=500)]
Quantity = Annotated[StrictInt, Field(ge=1, le=9_223_372_036_854_775_807)]
Nonnegative = Annotated[StrictInt, Field(ge=0, le=9_223_372_036_854_775_807)]
UInt8 = Annotated[StrictInt, Field(ge=0, le=255)]
Number = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)

    @field_validator("*", mode="after")
    @classmethod
    def reject_empty_required_strings(cls, value, info):
        if (
            isinstance(value, str)
            and not value.strip()
            and info.field_name in {"name", "root_path", "relative_path", "reason", "kind", "label"}
        ):
            raise ValueError("El texto no puede estar vacío.")
        if info.field_name in {"metadata", "extra", "input", "viewport"} and isinstance(value, (dict, list)):
            try:
                json.dumps(value, allow_nan=False)
            except (TypeError, ValueError) as exc:
                raise ValueError("La estructura debe contener valores JSON finitos.") from exc
        if info.field_name == "metadata" and isinstance(value, dict) and "classification" in value:
            value = {
                **value,
                "classification": Classification.model_validate(value["classification"]).model_dump(),
            }
        return value


class Version(Model):
    a: UInt8
    b: UInt8
    c: UInt8


class NetworkChange(Model):
    expected_revision: Nonnegative
    enabled: StrictBool
    username: Annotated[StrictStr, Field(pattern=r"^[A-Za-z0-9._-]{1,60}$")] = "taller"
    password: SecretStr | None = Field(default=None, min_length=12, max_length=256)


class Classification(Model):
    domains: list[Literal["software", "hardware"]] = Field(default_factory=list, max_length=2)
    deliverables: list[Text] = Field(default_factory=list, max_length=30)
    languages: list[Text] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def normalized(self):
        value = normalize(self.model_dump())
        self.domains, self.deliverables, self.languages = (value[key] for key in value)
        return self


class VersionChange(Model):
    expected_revision: Quantity
    version: Version
    reason: Text


class ToolRecipe(Model):
    name: Annotated[StrictStr, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")]
    label: Text
    category: Text = "Personalizadas"
    command: list[StrictStr] = Field(default_factory=list, max_length=128)
    steps: list[StrictStr] = Field(default_factory=list, max_length=32)
    mode: Literal["sequence", "parallel"] = "sequence"
    cwd: StrictStr = "."
    environment: dict[StrictStr, StrictStr] = Field(default_factory=dict, max_length=100)
    timeout: Annotated[StrictInt, Field(ge=1, le=3600)] = 300

    @model_validator(mode="after")
    def command_or_group(self):
        if bool(self.command) == bool(self.steps):
            raise ValueError("Declara command o steps, exclusivamente.")
        return self


class ToolProfile(Model):
    environment: dict[StrictStr, StrictStr] = Field(default_factory=dict, max_length=100)
    args: dict[StrictStr, list[StrictStr]] = Field(default_factory=dict, max_length=100)


class ToolConfiguration(Model):
    expected_revision: Quantity
    recipes: list[ToolRecipe] = Field(default_factory=list, max_length=100)
    profiles: dict[StrictStr, ToolProfile] = Field(default_factory=dict, max_length=30)


class ToolRun(Model):
    action: Text
    profile: Text = "default"
    arguments: list[Annotated[StrictStr, Field(max_length=2000)]] = Field(
        default_factory=list, max_length=100
    )


class VersionSource(Model):
    path: Text
    format: Literal["auto", "text", "json", "toml", "python"] = "auto"
    key: Text = "version"


class ManifestAction(Model):
    expected_revision: Quantity
    version_sources: list[Text | VersionSource] | None = Field(default=None, max_length=40)


class ProjectDiscovery(Model):
    root_path: Text


class ManifestPart(Model):
    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)
    id: Text | None = None
    name: Text
    relative_path: Text
    kind: Text = "software"
    description: StrictStr = ""
    version: Version | None = None
    classification: Classification | None = None


class ProjectManifest(Model):
    format: Literal["projectbench.project"] = "projectbench.project"
    schema_version: Literal[1] = Field(default=1, alias="schema")
    id: Text | None = None
    name: Text
    kind: Text = "software"
    content_types: list[Text] = Field(default_factory=list, max_length=30)
    classification: Classification | None = None
    status: Text = "active"
    description: StrictStr = ""
    version: Version | None = None
    parts: list[ManifestPart] = Field(default_factory=list, max_length=100)
    automation: dict[str, JsonValue] = Field(default_factory=lambda: {"recipes": [], "profiles": {}})
    version_sources: list[Text | VersionSource] = Field(default_factory=list, max_length=40)

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)


class ProjectCreate(Model):
    name: Text
    root_path: Text
    description: StrictStr = ""
    kind: Text = "software"
    status: Text = "active"
    version: Version | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class ProjectUpdate(Model):
    expected_revision: Quantity
    name: Text | None = None
    root_path: Text | None = None
    description: StrictStr | None = None
    kind: Text | None = None
    status: Text | None = None
    version: Version | None = None
    metadata: dict[str, JsonValue] | None = None


class PartCreate(Model):
    name: Text
    relative_path: Text
    kind: Text = "software"
    parent_id: Text | None = None
    description: StrictStr = ""
    version: Version | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class PartUpdate(Model):
    expected_revision: Quantity
    name: Text | None = None
    relative_path: Text | None = None
    kind: Text | None = None
    description: StrictStr | None = None
    version: Version | None = None
    metadata: dict[str, JsonValue] | None = None


class PartRelation(Model):
    source_id: Text
    target_id: Text
    kind: Text


class Specs(Model):
    pin_count: Nonnegative | None = None
    voltage: Number | None = None
    voltage_min: Number | None = None
    voltage_max: Number | None = None
    voltage_power: Number | None = None
    voltage_signal: Number | None = None
    current_max: Number | None = None
    power_max: Number | None = None
    cores: Nonnegative | None = None
    controller: StrictStr | None = None
    flash_mb: Number | None = None
    ram_mb: Number | None = None
    psram_mb: Number | None = None
    wifi: StrictBool | None = None
    bluetooth: StrictBool | None = None
    usb: StrictBool | None = None
    spi: Nonnegative | None = None
    uart: Nonnegative | None = None
    i2c: Nonnegative | None = None
    can: Nonnegative | None = None
    pwm: Nonnegative | None = None
    adc: Nonnegative | None = None
    adc_resolution: Nonnegative | None = None
    resolution: StrictStr | None = None
    interfaces: list[Text] = Field(default_factory=list)
    extra: dict[str, JsonValue] = Field(default_factory=dict)


class VariantCreate(Model):
    name: Text
    family: StrictStr = ""
    part_number: StrictStr = ""
    manufacturer: StrictStr = ""
    supplier: StrictStr = ""
    lcsc_code: StrictStr = ""
    barcode: StrictStr = ""
    category: StrictStr = ""
    subcategory: StrictStr = ""
    package: StrictStr = ""
    description: StrictStr = ""
    url_shop: StrictStr = ""
    url_specs: StrictStr = ""
    tags: list[Text] = Field(default_factory=list)
    references: list[Text] = Field(default_factory=list)
    minimum_stock: Nonnegative = 0
    purchase_date: date | None = None
    specs: Specs = Field(default_factory=Specs)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class VariantUpdate(Model):
    expected_revision: Quantity
    name: Text | None = None
    family: StrictStr | None = None
    part_number: StrictStr | None = None
    manufacturer: StrictStr | None = None
    supplier: StrictStr | None = None
    lcsc_code: StrictStr | None = None
    barcode: StrictStr | None = None
    category: StrictStr | None = None
    subcategory: StrictStr | None = None
    package: StrictStr | None = None
    description: StrictStr | None = None
    url_shop: StrictStr | None = None
    url_specs: StrictStr | None = None
    tags: list[Text] | None = None
    references: list[Text] | None = None
    minimum_stock: Nonnegative | None = None
    purchase_date: date | None = None
    specs: Specs | None = None
    metadata: dict[str, JsonValue] | None = None
    archived: StrictBool | None = None


class ConditionCreate(Model):
    name: Text
    usable: StrictBool = True


class LocationCreate(Model):
    name: Text
    kind: Literal["warehouse", "workbench", "project"] = "warehouse"
    parent_id: Text | None = None
    project_id: Text | None = None
    part_id: Text | None = None


class LocationUpdate(Model):
    name: Text
    parent_id: Text | None = None


class Endpoint(Model):
    location_id: Text
    condition_id: Text = "new"


class MovementCreate(Model):
    variant_id: Text
    quantity: Quantity
    kind: Literal["entry", "transfer", "condition", "consume", "discard", "adjustment"]
    source: Endpoint | None = None
    destination: Endpoint | None = None
    reason: Annotated[StrictStr, Field(min_length=1, max_length=2000)]
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class MovementBatch(Model):
    movements: Annotated[list[MovementCreate], Field(min_length=1, max_length=500)]


class ReverseMovement(Model):
    reason: Annotated[StrictStr, Field(min_length=1, max_length=2000)]


class NeedCreate(Model):
    variant_id: Text
    quantity: Quantity
    part_id: Text | None = None
    notes: StrictStr = ""


class NeedUpdate(Model):
    quantity: Quantity
    notes: StrictStr = ""


class Verification(Model):
    variant_id: Text
    location_id: Text
    condition_id: Text
    verified: StrictBool


class DocumentCreate(Model):
    owner_type: Literal["project", "part", "variant", "movement"]
    owner_id: Text
    label: Text
    mode: Literal["link", "copy"] = "link"
    source: Text


class CatalogImport(Model):
    format: Literal["projectbench.catalog"] = "projectbench.catalog"
    schema_version: Literal[1] = 1
    projects: Annotated[list[ProjectCreate], Field(max_length=1000)] = Field(default_factory=list)
    variants: Annotated[list[VariantCreate], Field(max_length=10000)] = Field(default_factory=list)


class ClientHello(Model):
    protocol: Literal[1] = 1
    client_id: Annotated[StrictStr, Field(min_length=1, max_length=100)]
    tab_id: Annotated[StrictStr, Field(min_length=1, max_length=100)]
    requested_layout: Literal["auto", "compact", "wide"] = "auto"
    viewport: dict[str, JsonValue]
    input: dict[str, JsonValue] = Field(default_factory=dict)
    orientation: StrictStr = ""
    language: StrictStr = "es"
    reduced_motion: StrictBool = False


class DemoVersion(Model):
    protocol: Literal[1] = 1
    version: Version
