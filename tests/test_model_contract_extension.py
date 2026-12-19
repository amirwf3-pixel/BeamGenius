"""Regression tests for V1 model-contract extension.

These tests verify that the optional fields added to RebarMaterial and
ConcreteMaterial are backward-compatible and that explicit enum values
are retained correctly. They do NOT exercise development-length logic;
that is tested in test_mabhas9_development_length.py.
"""

from __future__ import annotations

import pytest

from beamgenius.domain import (
    BarCoatingClass,
    BeamGeometry,
    ConcreteMaterial,
    ConcreteWeightClass,
    RebarMaterial,
    SteelGradeClass,
)
from beamgenius.domain.validation import (
    validate_concrete_material,
    validate_rebar_material,
)


class TestRebarMaterialBackwardCompatibility:
    """Existing RebarMaterial construction must continue to work."""

    def test_default_construction_without_new_fields(self) -> None:
        rebar = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0)
        assert rebar.fy_mpa == 400.0
        assert rebar.fyt_mpa == 400.0
        assert rebar.es_mpa == 200_000.0
        assert rebar.steel_grade is None
        assert rebar.coating_class is None

    def test_minimal_construction_without_new_fields(self) -> None:
        rebar = RebarMaterial(fy_mpa=420.0)
        assert rebar.steel_grade is None
        assert rebar.coating_class is None

    def test_explicit_none_is_retained(self) -> None:
        rebar = RebarMaterial(
            fy_mpa=400.0,
            steel_grade=None,
            coating_class=None,
        )
        assert rebar.steel_grade is None
        assert rebar.coating_class is None


class TestRebarMaterialExplicitValues:
    """Explicit enum values must be retained on the model."""

    def test_steel_grade_s400(self) -> None:
        rebar = RebarMaterial(fy_mpa=400.0, steel_grade=SteelGradeClass.S400)
        assert rebar.steel_grade is SteelGradeClass.S400

    def test_steel_grade_s500(self) -> None:
        rebar = RebarMaterial(fy_mpa=500.0, steel_grade=SteelGradeClass.S500)
        assert rebar.steel_grade is SteelGradeClass.S500

    def test_coating_class_uncoated(self) -> None:
        rebar = RebarMaterial(
            fy_mpa=400.0, coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED
        )
        assert rebar.coating_class is BarCoatingClass.UNCOATED_OR_GALVANIZED

    def test_coating_class_epoxy(self) -> None:
        rebar = RebarMaterial(
            fy_mpa=400.0, coating_class=BarCoatingClass.EPOXY_OR_DUAL_COATED
        )
        assert rebar.coating_class is BarCoatingClass.EPOXY_OR_DUAL_COATED

    def test_both_new_fields_set(self) -> None:
        rebar = RebarMaterial(
            fy_mpa=500.0,
            steel_grade=SteelGradeClass.S500,
            coating_class=BarCoatingClass.EPOXY_OR_DUAL_COATED,
        )
        assert rebar.steel_grade is SteelGradeClass.S500
        assert rebar.coating_class is BarCoatingClass.EPOXY_OR_DUAL_COATED
        assert rebar.fy_mpa == 500.0


class TestConcreteMaterialBackwardCompatibility:
    """Existing ConcreteMaterial construction must continue to work."""

    def test_default_construction_without_new_field(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=25.0)
        assert concrete.fc_prime_mpa == 25.0
        assert concrete.lambda_factor == 1.0
        assert concrete.concrete_weight_class is None

    def test_explicit_lambda_factor_unchanged(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=0.75)
        assert concrete.lambda_factor == 0.75
        assert concrete.concrete_weight_class is None

    def test_lambda_factor_1_point_0_unchanged(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=30.0, lambda_factor=1.0)
        assert concrete.lambda_factor == 1.0

    def test_explicit_none_is_retained(self) -> None:
        concrete = ConcreteMaterial(
            fc_prime_mpa=25.0, concrete_weight_class=None
        )
        assert concrete.concrete_weight_class is None


class TestConcreteMaterialExplicitValues:
    """Explicit ConcreteWeightClass values must be retained."""

    def test_normal_weight_class(self) -> None:
        concrete = ConcreteMaterial(
            fc_prime_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        )
        assert concrete.concrete_weight_class is ConcreteWeightClass.NORMAL_WEIGHT
        assert concrete.lambda_factor == 1.0

    def test_lightweight_class(self) -> None:
        concrete = ConcreteMaterial(
            fc_prime_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.LIGHTWEIGHT,
            lambda_factor=0.75,
        )
        assert concrete.concrete_weight_class is ConcreteWeightClass.LIGHTWEIGHT
        assert concrete.lambda_factor == 0.75

    def test_lambda_factor_independent_of_weight_class(self) -> None:
        concrete = ConcreteMaterial(
            fc_prime_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            lambda_factor=1.0,
        )
        assert concrete.concrete_weight_class is ConcreteWeightClass.NORMAL_WEIGHT
        assert concrete.lambda_factor == 1.0
        # Verify the two fields are independent — changing lambda_factor
        # does not alter the weight class.
        concrete2 = ConcreteMaterial(
            fc_prime_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            lambda_factor=0.90,
        )
        assert concrete2.concrete_weight_class is ConcreteWeightClass.NORMAL_WEIGHT
        assert concrete2.lambda_factor == 0.90


class TestValidationNoRegression:
    """Validation of existing fields must remain unchanged."""

    def test_validate_rebar_material_none_fields_ok(self) -> None:
        rebar = RebarMaterial(fy_mpa=400.0)
        diags = validate_rebar_material(rebar)
        assert diags == ()

    def test_validate_rebar_material_with_new_fields_ok(self) -> None:
        rebar = RebarMaterial(
            fy_mpa=400.0,
            steel_grade=SteelGradeClass.S400,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        )
        diags = validate_rebar_material(rebar)
        assert diags == ()

    def test_validate_concrete_material_none_field_ok(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=25.0)
        diags = validate_concrete_material(concrete)
        assert diags == ()

    def test_validate_concrete_material_with_weight_class_ok(self) -> None:
        concrete = ConcreteMaterial(
            fc_prime_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        )
        diags = validate_concrete_material(concrete)
        assert diags == ()

    def test_validate_invalid_lambda_still_rejected(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=0.5)
        diags = validate_concrete_material(concrete)
        assert any(d.code == "INVALID_CONCRETE_LAMBDA_FACTOR" for d in diags)

    def test_validate_invalid_fy_still_rejected(self) -> None:
        rebar = RebarMaterial(fy_mpa=-1.0)
        diags = validate_rebar_material(rebar)
        assert any(d.code == "INVALID_REBAR_FY" for d in diags)


class TestDataclassImmutable:
    """Frozen dataclass semantics must be preserved."""

    def test_rebar_material_immutable(self) -> None:
        rebar = RebarMaterial(fy_mpa=400.0, steel_grade=SteelGradeClass.S400)
        with pytest.raises(AttributeError):
            rebar.steel_grade = SteelGradeClass.S500  # type: ignore[misc]

    def test_concrete_material_immutable(self) -> None:
        concrete = ConcreteMaterial(
            fc_prime_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.LIGHTWEIGHT,
        )
        with pytest.raises(AttributeError):
            concrete.concrete_weight_class = ConcreteWeightClass.NORMAL_WEIGHT  # type: ignore[misc]


class TestNoInventedDefaults:
    """No engineering defaults may be silently assigned."""

    def test_no_default_steel_grade(self) -> None:
        rebar = RebarMaterial(fy_mpa=400.0)
        assert rebar.steel_grade is None

    def test_no_default_coating_class(self) -> None:
        rebar = RebarMaterial(fy_mpa=400.0)
        assert rebar.coating_class is None

    def test_no_default_concrete_weight_class(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=25.0)
        assert concrete.concrete_weight_class is None

    def test_no_derived_weight_class_from_lambda(self) -> None:
        concrete = ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=0.75)
        assert concrete.concrete_weight_class is None


class TestSeismicFrameTypeBackwardCompatibility:
    """The seismic_frame_type field must default to None and be immutable."""

    def test_default_construction_without_seismic_frame_type(self) -> None:
        geom = BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0)
        assert geom.seismic_frame_type is None

    def test_explicit_none_is_retained(self) -> None:
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, top_bar_placement=None,
            seismic_frame_type=None,
        )
        assert geom.seismic_frame_type is None

    def test_explicit_enum_is_retained(self) -> None:
        from beamgenius.domain import SeismicFrameType
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0,
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
        )
        assert geom.seismic_frame_type is SeismicFrameType.HIGH_DUCTILITY

    def test_immutability(self) -> None:
        from beamgenius.domain import SeismicFrameType
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, seismic_frame_type=SeismicFrameType.ORDINARY
        )
        with pytest.raises(AttributeError):
            geom.seismic_frame_type = SeismicFrameType.HIGH_DUCTILITY  # type: ignore[misc]


class TestBeamGeometryTopBarPlacement:
    """Regression tests for the top_bar_placement field on BeamGeometry."""

    def test_default_construction_without_top_bar_placement(self) -> None:
        """BeamGeometry without the new field must default to None."""
        geom = BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0)
        assert geom.top_bar_placement is None

    def test_explicit_top_bar_placement_true(self) -> None:
        """Explicit True must be retained."""
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0, top_bar_placement=True
        )
        assert geom.top_bar_placement is True

    def test_explicit_top_bar_placement_false(self) -> None:
        """Explicit False must be retained — not silently converted to None."""
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0, top_bar_placement=False
        )
        assert geom.top_bar_placement is False

    def test_explicit_none_is_retained(self) -> None:
        """Explicit None must be retained, not converted."""
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0, top_bar_placement=None
        )
        assert geom.top_bar_placement is None

    def test_existing_field_semantics_unchanged(self) -> None:
        """Existing fields must continue to work as before."""
        geom = BeamGeometry(
            bw_mm=300.0,
            h_mm=500.0,
            d_effective_mm=440.0,
            section_type="RECTANGULAR",
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )
        assert geom.bw_mm == 300.0
        assert geom.h_mm == 500.0
        assert geom.d_effective_mm == 440.0
        assert geom.clear_cover_mm == 40.0
        assert geom.stirrup_diameter_mm == 10.0

    def test_immutability(self) -> None:
        """Frozen dataclass semantics must be preserved."""
        import pytest

        geom = BeamGeometry(bw_mm=300.0, h_mm=500.0, top_bar_placement=False)
        with pytest.raises(AttributeError):
            geom.top_bar_placement = True  # type: ignore[misc]
