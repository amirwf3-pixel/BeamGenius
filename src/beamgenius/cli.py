#!/usr/bin/env python3
"""BeamGenius command-line interface — minimal V1 entry point."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from beamgenius.report import design_report_text, build_design_report
from beamgenius.domain.enums import (
    SectionType,
    FlangeCondition,
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    CoverReinforcementType,
    JurisdictionMode,
    SeismicFrameType,
    SteelGradeClass,
    ConcreteWeightClass,
    BarCoatingClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import run_design_orchestration
from beamgenius.engine.support_reinforcement_mabhas9 import SupportContinuationType


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BeamGenius – RC beam design tool (Mabhas 9 compliant)"
    )

    # Geometry inputs
    parser.add_argument("--bw", type=float, required=True,
                        help="Beam width (mm)")
    parser.add_argument("--h", type=float, required=True,
                        help="Beam height (mm)")
    parser.add_argument("--d", type=float, help="Effective depth (mm; optional)")
    parser.add_argument("--clear-cover", type=float, required=True,
                        help="Clear concrete cover (mm)")
    parser.add_argument("--stirrup-dia", type=float, help="Stirrup bar diameter (mm; optional)")
    parser.add_argument("--is-bundled", action="store_true",
                        help="True if bundled bars")
    
    # Additional shear/tie arrangement inputs (for test fixture tracing)
    parser.add_argument("--stirrup-legs", type=int, help="Number of stirrup legs (vertical legs)")
    parser.add_argument("--stirrup-spacing", type=float, help="Longitudinal spacing of stirrups (s) in mm")
    parser.add_argument("--tie-dia", type=float, help="Provided tie diameter (mm)")
    parser.add_argument("--tie-clear-spacing", type=float, help="Provided clear spacing for ties (mm)")
    parser.add_argument("--tie-spacing", type=float, help="Provided center-to-center tie spacing (mm)")
    parser.add_argument("--longitudinal-fy", type=float, help="Transverse steel yield strength fyt (MPa)")

    # Concrete and steel
    parser.add_argument("--fc", type=float, required=True,
                        help="Concrete strength fc' (MPa)")
    parser.add_argument("--fy", type=float, required=True,
                        help="Steel yield strength fy (MPa)")
    parser.add_argument("--fyt", type=float,
                        help="Transverse steel yield strength fyt (MPa)")

    # Loads
    parser.add_argument("--mu", type=float, required=True,
                        help="Factored moment Mu (N·mm)")
    parser.add_argument("--vu", type=float, required=True,
                        help="Factored shear Vu (N)")
    parser.add_argument("--nu", type=float, default=0.0,
                        help="Axial load Nu (N)")

    # Details
    parser.add_argument("--aggregate", type=float, required=True,
                        help="Aggregates maximum size (mm)")
    parser.add_argument("--exposure", choices=["NOT_EXPOSED", "WEATHER_OR_EARTH_CONTACT",
                       "PERMANENT_EARTH_CONTACT", "CORROSIVE_ENVIRONMENT"],
                       default="WEATHER_OR_EARTH_CONTACT",
                       help="Concrete cover exposure class")
    parser.add_argument("--member-class", choices=["BEAM", "COLUMN", "PEDESTAL",
                       "TENSION_MEMBER", "SLAB", "JOIST", "WALL"],
                       default="BEAM",
                       help="Concrete cover member class")
    parser.add_argument("--reinforcement-type", choices=["LONGITUDINAL", "TRANSVERSE"],
                        default="LONGITUDINAL",
                        help="Cover reinforcement type")
    parser.add_argument("--support", choices=["SIMPLE", "INTERIOR"],
                        default="SIMPLE",
                        help="Support continuation type")
    parser.add_argument("--anchorage-length", type=float,
                        help="Available embedment length (mm)")
    parser.add_argument("--anchorage-confined", action="store_true",
                        help="Bar ends confined for anchorage")

    # Output
    parser.add_argument("--json", action="store_true",
                        help="Output JSON instead of human-readable text")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress warnings")
                        
    parser.add_argument("--top-bar-placement", choices=["true", "false"], 
                        help="Top reinforcement placement condition (true/false)")

    return parser.parse_args()


def _enum(enum_cls: type, name: str) -> Any:
    """Map a string name to an enum member."""
    return getattr(enum_cls, name)


def _configure_output_encoding() -> None:
    """Force UTF-8 on stdout/stderr so non-ASCII output is emitted correctly.

    The human-readable report embeds the Greek letter ``Φ`` in rebar labels
    (for example ``5Φ16``). On Windows the console code page is a legacy page
    (CP437/CP850/CP1252) and the default text-mode encoding is the locale
    encoding, so the bytes that leave the process can be misdecoded later: a
    UTF-8 ``Φ`` (``\\xce\\xa6``) read back as CP437 renders as ``╬ª``.

    Reconfiguring the streams to UTF-8 makes the emitted bytes correct UTF-8
    whether the output is read by the interactive terminal or redirected to a
    file. The companion launcher (``run_beamgenius.bat``) additionally sets
    ``chcp 65001``, ``PYTHONUTF8=1`` and ``PYTHONIOENCODING=utf-8`` so the
    console code page and the interpreter's default encoding agree.

    ``reconfigure`` is only present on ``TextIOWrapper``; a missing or
    failing call is swallowed so this cosmetic fix can never crash the CLI.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                # The stream is not a reconfigurable TextIOWrapper (for example
                # it was replaced by a test harness); the fix is cosmetic, so
                # do not fail the run over it.
                pass


def main() -> None:
    _configure_output_encoding()
    args = parse_args()

    # Resolve effective depth if not provided
    if args.d is None:
        stirrup_comp = args.stirrup_dia / 2 if args.stirrup_dia else 0
        args.d = args.h - args.clear_cover - stirrup_comp

    geom = BeamGeometry(
        bw_mm=args.bw,
        h_mm=args.h,
        d_effective_mm=args.d,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=args.clear_cover,
        stirrup_diameter_mm=args.stirrup_dia,
        is_bundled=args.is_bundled,
    )

    conc_mat = ConcreteMaterial(
        fc_prime_mpa=args.fc,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )
    rebar_mat = RebarMaterial(
        fy_mpa=args.fy,
        fyt_mpa=args.fyt,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )

    kwargs = {
        "mu_nmm": args.mu,
        "vu_n": args.vu,
        "nu_n": args.nu,
        "aggregate_size_mm": args.aggregate,
        "coverage_exposure": _enum(ConcreteCoverExposureClass, args.exposure),
        "cover_member_class": _enum(ConcreteCoverMemberClass, args.member_class),
        "cover_reinforcement_type": _enum(CoverReinforcementType, args.reinforcement_type),
        "jurisdiction_mode": JurisdictionMode.MABHAS_9_COMPLIANCE,
        "stirrups": None,
        "support_type": _enum(SupportContinuationType, args.support),
    }

    # Add top bar placement. argparse supplies the strings "true"/"false" (or
    # None when omitted); compare explicitly so "false" is not truthy.
    kwargs["top_bar_placement"] = args.top_bar_placement == "true"

    # Add shear/tie arrangement inputs if provided
    if args.stirrup_legs is not None and args.stirrup_spacing is not None:
        stirrup_layout = StirrupLayout(
            bar_diameter_mm=args.stirrup_dia or 10.0,  # Use geometry value or default
            num_legs=args.stirrup_legs,
            longitudinal_spacing_s_mm=args.stirrup_spacing,
        )
        kwargs["stirrups"] = stirrup_layout

    if args.tie_dia is not None:
        kwargs["provided_tie_diameter_mm"] = args.tie_dia
        
    if args.tie_clear_spacing is not None:
        kwargs["provided_clear_spacing_mm"] = args.tie_clear_spacing
        
    if args.tie_spacing is not None:
        kwargs["provided_spacing_s_mm"] = args.tie_spacing
        
    if args.longitudinal_fy is not None:
        kwargs["longitudinal_yield_strength_mpa"] = args.longitudinal_fy

    if args.anchorage_length is not None:
        kwargs["support_anchorage_placement_length_mm"] = args.anchorage_length
        # Must be explicit: None blocks the comparison; test fixture passes False.
        kwargs["support_anchorage_bar_ends_confined"] = args.anchorage_confined

    result = run_design_orchestration(
        geometry=geom,
        concrete=conc_mat,
        rebar=rebar_mat,
        **kwargs,
    )

    if args.json:
        report_dict = build_design_report(result)
        print(json.dumps(report_dict, indent=2, default=str))
    else:
        print(design_report_text(result))

    report_dict = build_design_report(result)
    name = report_dict["overall_status"]
    finalizable = bool(report_dict["is_finalizable"])
    sys.exit(0 if name == "PASS" and finalizable else 1)


if __name__ == "__main__":
    main()