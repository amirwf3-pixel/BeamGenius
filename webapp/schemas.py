"""Typed request/response schemas for the BeamGenius V1 web API."""

from __future__ import annotations

from typing import Annotated, Any, Literal, Optional, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    model_validator,
)

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    ConcreteWeightClass,
    CoverReinforcementType,
    SteelGradeClass,
)
from beamgenius.engine.support_reinforcement_mabhas9 import SupportContinuationType

# Strict numeric types: JSON numbers only (no numeric strings, no booleans).
StrictNumber = Union[StrictInt, StrictFloat]
FinitePositiveNumber = Annotated[
    StrictNumber, Field(gt=0, allow_inf_nan=False)
]
FiniteNonNegativeNumber = Annotated[
    StrictNumber, Field(ge=0, allow_inf_nan=False)
]
PositiveInteger = Annotated[StrictInt, Field(ge=1)]


class DesignRequest(BaseModel):
    """Primary beam-design inputs mapped to the frozen engineering engine.

    Units follow the engine's domain models exactly: millimetres, MPa, N, and
    N·mm. Missing optional inputs are passed through as ``None`` (or the
    engine/CLI's documented defaults); invalid values are rejected with 422.
    """

    model_config = ConfigDict(extra="forbid")

    # Geometry (mm)
    bw_mm: FinitePositiveNumber = Field(description="Beam web width bw (mm)")
    h_mm: FinitePositiveNumber = Field(description="Beam total height h (mm)")
    d_effective_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description="Effective depth d (mm); optional",
    )
    clear_cover_mm: FinitePositiveNumber = Field(
        description="Clear concrete cover (mm)"
    )
    stirrup_diameter_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description=(
            "Manual stirrup bar diameter (mm); required with stirrup_legs "
            "and stirrup_spacing_mm; optional otherwise"
        ),
    )
    is_bundled: StrictBool = Field(
        default=False,
        description="Whether the longitudinal bars are bundled",
    )

    # Concrete material
    fc_prime_mpa: FinitePositiveNumber = Field(
        description="Concrete compressive strength fc' (MPa)"
    )
    concrete_weight_class: ConcreteWeightClass = Field(
        default=ConcreteWeightClass.NORMAL_WEIGHT,
        description="Concrete weight class",
    )

    # Steel material
    fy_mpa: FinitePositiveNumber = Field(
        description="Longitudinal steel yield strength fy (MPa)"
    )
    fyt_mpa: Optional[FinitePositiveNumber] = Field(
        default=None,
        description="Transverse steel yield strength fyt (MPa); optional",
    )
    steel_grade: SteelGradeClass = Field(
        default=SteelGradeClass.S400,
        description="Steel grade class",
    )
    coating_class: BarCoatingClass = Field(
        default=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        description="Bar coating class",
    )

    # Factored loads (N·mm / N)
    mu_nmm: FiniteNonNegativeNumber = Field(
        description="Factored bending moment Mu (N·mm)"
    )
    vu_n: FiniteNonNegativeNumber = Field(
        description="Factored shear force Vu (N)"
    )
    nu_n: FiniteNonNegativeNumber = Field(
        default=0.0,
        description="Factored axial force Nu (N)",
    )

    # Detailing and cover inputs
    aggregate_size_mm: FinitePositiveNumber = Field(
        description="Maximum aggregate size (mm)"
    )
    exposure: ConcreteCoverExposureClass = Field(
        default=ConcreteCoverExposureClass.WEATHER_OR_EARTH_CONTACT,
        description="Concrete cover exposure class",
    )
    member_class: ConcreteCoverMemberClass = Field(
        default=ConcreteCoverMemberClass.BEAM,
        description="Concrete cover member class",
    )
    reinforcement_type: CoverReinforcementType = Field(
        default=CoverReinforcementType.LONGITUDINAL,
        description="Cover reinforcement type",
    )
    support_type: SupportContinuationType = Field(
        default=SupportContinuationType.SIMPLE,
        description="Support continuation type for Clause 9-11-6-3-3",
    )
    anchorage_length_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description="Available support anchorage embedment length (mm); optional",
    )
    anchorage_confined: StrictBool = Field(
        default=False,
        description="Whether bar ends are confined for support anchorage",
    )
    top_bar_placement: StrictBool = Field(
        default=False,
        description="Whether the tension bars are placed in the top layer",
    )

    # Optional transverse / tie arrangement inputs
    stirrup_legs: Optional[PositiveInteger] = Field(
        default=None,
        description=(
            "Number of vertical stirrup legs for a manual layout; requires "
            "stirrup_diameter_mm and stirrup_spacing_mm; optional"
        ),
    )
    stirrup_spacing_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description=(
            "Manual longitudinal stirrup spacing s (mm); requires "
            "stirrup_legs and stirrup_diameter_mm; leave unset for "
            "automatic stirrup design"
        ),
    )
    tie_diameter_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description=(
            "Provided tie diameter (mm) used for tie verification or "
            "automatic candidate filtering; must equal stirrup_diameter_mm "
            "when a manual stirrup layout is supplied; optional"
        ),
    )
    tie_clear_spacing_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description=(
            "Provided tie clear spacing (mm) for BG-TRANS-TIE-SPACING-001; "
            "required for automatic stirrup proposal; optional"
        ),
    )
    tie_spacing_mm: Optional[FinitePositiveNumber] = Field(
        default=None,
        description=(
            "Provided center-to-center tie spacing (mm) for verification of "
            "a manual stirrup layout; requires a manual layout and must "
            "equal stirrup_spacing_mm; omit for automatic stirrup design"
        ),
    )
    longitudinal_yield_strength_mpa: Optional[FinitePositiveNumber] = Field(
        default=None,
        description="Explicit longitudinal yield strength for seismic tie rules (MPa); optional",
    )

    @model_validator(mode="after")
    def _validate_cross_field_inputs(self) -> "DesignRequest":
        if self.d_effective_mm is not None and self.d_effective_mm >= self.h_mm:
            raise ValueError("d_effective_mm must be strictly less than h_mm")
        if (self.stirrup_legs is None) != (self.stirrup_spacing_mm is None):
            raise ValueError(
                "stirrup_legs and stirrup_spacing_mm must be provided together"
            )
        if (
            self.stirrup_legs is not None
            and self.stirrup_spacing_mm is not None
            and self.stirrup_diameter_mm is None
        ):
            raise ValueError(
                "stirrup_diameter_mm is required when stirrup_legs and "
                "stirrup_spacing_mm are provided"
            )
        manual_layout_present = (
            self.stirrup_legs is not None
            and self.stirrup_spacing_mm is not None
            and self.stirrup_diameter_mm is not None
        )
        if self.tie_spacing_mm is not None:
            if not manual_layout_present:
                raise ValueError(
                    "tie_spacing_mm requires a manual stirrup layout "
                    "(stirrup_diameter_mm, stirrup_legs, stirrup_spacing_mm); "
                    "leave tie_spacing_mm empty for automatic stirrup design"
                )
            if self.tie_spacing_mm != self.stirrup_spacing_mm:
                raise ValueError(
                    "tie_spacing_mm must equal stirrup_spacing_mm when a "
                    "manual stirrup layout is provided"
                )
        if (
            manual_layout_present
            and self.tie_diameter_mm is not None
            and self.tie_diameter_mm != self.stirrup_diameter_mm
        ):
            raise ValueError(
                "tie_diameter_mm must equal stirrup_diameter_mm when a "
                "manual stirrup layout is provided"
            )
        if self.anchorage_confined and self.anchorage_length_mm is None:
            raise ValueError(
                "anchorage_confined requires anchorage_length_mm"
            )
        return self


class DesignResponse(BaseModel):
    """Canonical engineering report plus the existing plain-text report."""

    report: dict[str, Any]
    text_report: str


class HealthResponse(BaseModel):
    """Simple service-health payload."""

    status: Literal["ok"] = "ok"
    service: Literal["beamgenius-web"] = "beamgenius-web"
    report_schema_version: str
