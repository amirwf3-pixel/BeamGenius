"""Thin adapter from API schemas to the frozen BeamGenius engine.

No engineering calculation, rounding, or report reinterpretation happens here.
The adapter only constructs the existing domain objects, calls
``run_design_orchestration``, and delegates output generation to the existing
canonical report functions.
"""

from __future__ import annotations

from typing import Any

from beamgenius.domain.enums import (
    ConcreteWeightClass,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import run_design_orchestration
from beamgenius.report import build_design_report, design_report_text

from .schemas import DesignRequest, DesignResponse


def _optional_float(value: Any) -> float | None:
    return None if value is None else float(value)


def run_design_request(request: DesignRequest) -> DesignResponse:
    """Execute one validated web design request through the frozen engine."""

    geometry = BeamGeometry(
        bw_mm=float(request.bw_mm),
        h_mm=float(request.h_mm),
        d_effective_mm=_optional_float(request.d_effective_mm),
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=float(request.clear_cover_mm),
        stirrup_diameter_mm=_optional_float(request.stirrup_diameter_mm),
        is_bundled=bool(request.is_bundled),
    )
    concrete = ConcreteMaterial(
        fc_prime_mpa=float(request.fc_prime_mpa),
        concrete_weight_class=ConcreteWeightClass(
            request.concrete_weight_class
        ),
    )
    rebar = RebarMaterial(
        fy_mpa=float(request.fy_mpa),
        fyt_mpa=_optional_float(request.fyt_mpa),
        steel_grade=request.steel_grade,
        coating_class=request.coating_class,
    )

    stirrups: StirrupLayout | None = None
    if (
        request.stirrup_legs is not None
        and request.stirrup_spacing_mm is not None
    ):
        # The request schema guarantees stirrup_diameter_mm is present here.
        if request.stirrup_diameter_mm is None:
            raise ValueError(
                "stirrup_diameter_mm is required for a manual stirrup layout"
            )
        stirrups = StirrupLayout(
            bar_diameter_mm=float(request.stirrup_diameter_mm),
            num_legs=int(request.stirrup_legs),
            longitudinal_spacing_s_mm=float(request.stirrup_spacing_mm),
        )

    kwargs: dict[str, Any] = {
        "mu_nmm": float(request.mu_nmm),
        "vu_n": float(request.vu_n),
        "nu_n": float(request.nu_n),
        "aggregate_size_mm": float(request.aggregate_size_mm),
        "coverage_exposure": request.exposure,
        "cover_member_class": request.member_class,
        "cover_reinforcement_type": request.reinforcement_type,
        "jurisdiction_mode": JurisdictionMode.MABHAS_9_COMPLIANCE,
        "stirrups": stirrups,
        "support_type": request.support_type,
        "top_bar_placement": bool(request.top_bar_placement),
    }

    if request.tie_diameter_mm is not None:
        kwargs["provided_tie_diameter_mm"] = float(request.tie_diameter_mm)
    if request.tie_clear_spacing_mm is not None:
        kwargs["provided_clear_spacing_mm"] = float(
            request.tie_clear_spacing_mm
        )
    if request.tie_spacing_mm is not None:
        kwargs["provided_spacing_s_mm"] = float(request.tie_spacing_mm)
    if request.longitudinal_yield_strength_mpa is not None:
        kwargs["longitudinal_yield_strength_mpa"] = float(
            request.longitudinal_yield_strength_mpa
        )
    if request.anchorage_length_mm is not None:
        kwargs["support_anchorage_placement_length_mm"] = float(
            request.anchorage_length_mm
        )
        kwargs["support_anchorage_bar_ends_confined"] = bool(
            request.anchorage_confined
        )

    result = run_design_orchestration(
        geometry=geometry,
        concrete=concrete,
        rebar=rebar,
        **kwargs,
    )
    return DesignResponse(
        report=build_design_report(result),
        text_report=design_report_text(result),
    )
