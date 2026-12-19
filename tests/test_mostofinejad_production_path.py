"""End-to-end production-path validation of Mostofinejad Vol. 1 Chapter 5.

Scope
-----
These tests drive the **production** path
(``beamgenius.engine.design_orchestration.run_design_orchestration``) for the
Mostofinejad worked examples, i.e. the full chain

    Mu -> As,design (BG-FLEX-RECT-REQ-AS-001)
        -> candidate enumeration (rebar catalog)
        -> spacing / cover / capacity / rectangular-tie checks
        -> recommendation

and compare it against values computed **independently in this file** from the
Mabhas 9 closed-form equations. The reference equations of the book
(``beamgenius.reference``) are *not* used to produce the expected numbers
here: they are the object under test, not the oracle. The only thing taken
from the book is the printed input data and the printed results, which are
asserted separately and explicitly.

Source-fidelity caveat
----------------------
The Mostofinejad Vol. 1 worked-example pages exist locally
(``references/mostofinejad/.../فصل 5/5-5*.png``, ``5-6*.png`` and their
transcriptions) and were inspected for the printed values used below. This
file asserts the **engineering arithmetic** of the production path against
independently recomputed Mabhas 9 values and against the printed book
results; it does not claim an independent re-verification of the printed
pages beyond what the repository's existing source-verification documents
already record (``docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md``,
``docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md``,
``docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md``). Where the book
rounds an intermediate value, the book-rounded and the full-precision
results are kept apart and both are asserted; they are never forced equal.
"""

from __future__ import annotations

import math
from typing import Tuple

import pytest

from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
    EvaluationOutcome,
    FlangeCondition,
    SectionType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine.design_orchestration import run_design_orchestration


# ---------------------------------------------------------------------------
# Independent Mabhas 9 arithmetic (not taken from the implementation)
# ---------------------------------------------------------------------------


def _alpha0(fc_prime_mpa: float) -> float:
    """Eq. (9-8-2): alpha_0 = 0.85 for f'c <= 55 MPa."""
    return 0.85


def _beta1(fc_prime_mpa: float) -> float:
    """Eq. (9-8-3-ب): beta_1 = 0.85 - 0.05*(f'c - 28)/7, floored at 0.65."""
    return max(0.85 - 0.05 * (fc_prime_mpa - 28.0) / 7.0, 0.65)


def _independent_as_req(
    b_mm: float,
    d_mm: float,
    mu_nmm: float,
    fc_prime_mpa: float,
    fy_mpa: float,
    phi: float = 0.90,
) -> float:
    """Independent inverse design: Mu = phi * As * fy * (d - a/2).

    with ``a = As * fy / (alpha_0 * f'c * b)``. This is the quadratic solved by
    BG-FLEX-RECT-REQ-AS-001, re-derived here from the equilibrium equations
    so that the test does not re-use the implementation's own formula.
    """
    alpha_0 = _alpha0(fc_prime_mpa)
    m = fy_mpa / (alpha_0 * fc_prime_mpa)
    rn = mu_nmm / (phi * b_mm * d_mm * d_mm)
    discriminant = 1.0 - 2.0 * m * rn / fy_mpa
    assert discriminant >= 0.0, f"negative discriminant: {discriminant}"
    return (b_mm * d_mm / m) * (1.0 - math.sqrt(discriminant))


def _independent_phi(
    epsilon_t: float, fy_mpa: float, es_mpa: float
) -> float:
    """Independent strength reduction factor.

    Mabhas 9 Table 9-7-2 with the Clause 9-7-4-4 interpolation:
        eps_ty = fy / Es
        compression-controlled : eps_t <= eps_ty          -> phi = 0.65
        tension-controlled     : eps_t >= eps_ty + 0.003  -> phi = 0.90
        transition zone         : phi = 0.65 + 0.25*(eps_t - eps_ty)/0.003
    """
    eps_ty = fy_mpa / es_mpa
    if epsilon_t <= eps_ty:
        return 0.65
    if epsilon_t >= eps_ty + 0.003:
        return 0.90
    return 0.65 + 0.25 * (epsilon_t - eps_ty) / 0.003


def _independent_section(
    *,
    as_provided_mm2: float,
    fy_mpa: float,
    es_mpa: float,
    fc_prime_mpa: float,
    b_mm: float,
    d_mm: float,
) -> Tuple[float, float, float, float, float]:
    """Independent rectangular singly-reinforced section solution.

    Solves the equilibrium with all tension steel yielding:

        a     = As * fy / (alpha_0 * f'c * b)
        c     = a / beta_1
        eps_t = eps_cu * (d - c) / c          (eps_cu = 0.003)
        Mn    = As * fy * (d - a/2)
        phiMn = phi * Mn

    The all-steel-yielding solution is exact only while the resulting
    ``eps_t`` is at least ``eps_ty = fy/Es``; the caller asserts that
    condition rather than silently modelling the compression-controlled
    branch (which needs the strain-compatibility quadratic and is not
    exercised by the examples covered here).

    Returns ``(a_mm, c_mm, epsilon_t, phi, phi_mn_nmm)``.
    """
    alpha_0 = _alpha0(fc_prime_mpa)
    beta_1 = _beta1(fc_prime_mpa)
    a_mm = as_provided_mm2 * fy_mpa / (alpha_0 * fc_prime_mpa * b_mm)
    c_mm = a_mm / beta_1
    epsilon_t = 0.003 * (d_mm - c_mm) / c_mm
    eps_ty = fy_mpa / es_mpa
    assert epsilon_t >= eps_ty, (
        "this helper models the all-steel-yielding solution only; the "
        f"compression-controlled branch (eps_t={epsilon_t} < eps_ty={eps_ty}) "
        "is not exercised by these examples"
    )
    phi = _independent_phi(epsilon_t, fy_mpa, es_mpa)
    mn_nmm = as_provided_mm2 * fy_mpa * (d_mm - a_mm / 2.0)
    return a_mm, c_mm, epsilon_t, phi, phi * mn_nmm


def _bar_area(diameter_mm: float, count: int) -> float:
    """Pure bar geometry: n * pi * db^2 / 4."""
    return count * math.pi * (diameter_mm ** 2) / 4.0


# ---------------------------------------------------------------------------
# Example 5-6 — main case
# ---------------------------------------------------------------------------


class TestExample5_6MainEndToEndProductionPath:
    """Mostofinejad Vol. 1 Example 5-6, main case (printed pp. 202-205).

    Book inputs (printed p. 202):
        b = 350 mm, h = 600 mm, d = 535 mm (Eq. 5-48a: h - 65),
        Mu = 401.6 kN*m, f'c = 28 MPa, fy = 350 MPa.

    Book results: As = 2659 mm^2 (from its displayed rho = 0.0142) and the
    selected arrangement 4Φ30 = 2827 mm^2.

    This test drives the production path end to end and checks that it
    reproduces the book's own selection, that the forward capacity is
    evaluated at the **candidate's own** effective depth (not at the design
    depth 535 mm), and that the recommended candidate's resistance is
    independently recomputable.
    """

    B_MM = 350.0
    H_MM = 600.0
    D_DESIGN_MM = 535.0
    MU_NMM = 401.6e6
    FC_MPA = 28.0
    FY_MPA = 350.0

    @pytest.fixture
    def geometry(self) -> BeamGeometry:
        return BeamGeometry(
            bw_mm=self.B_MM,
            h_mm=self.H_MM,
            d_effective_mm=self.D_DESIGN_MM,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )

    @pytest.fixture
    def materials(self) -> Tuple[ConcreteMaterial, RebarMaterial]:
        return (
            ConcreteMaterial(fc_prime_mpa=self.FC_MPA, lambda_factor=1.0),
            RebarMaterial(fy_mpa=self.FY_MPA, es_mpa=200_000.0),
        )

    def _run(self, geometry: BeamGeometry, materials) -> object:
        concrete, rebar = materials
        return run_design_orchestration(
            geometry,
            concrete,
            rebar,
            mu_nmm=self.MU_NMM,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )

    def test_as_design_matches_independent_inverse_design(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """Production As,design equals the independently solved inverse design."""
        result = self._run(geometry, materials)

        expected = _independent_as_req(
            self.B_MM, self.D_DESIGN_MM, self.MU_NMM, self.FC_MPA, self.FY_MPA
        )
        assert result.as_design_mm2 is not None
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)

        # The book's own printed rho = 0.0142 gives As = 2659 mm^2; the
        # full-precision production value is slightly larger. The two are
        # asserted separately and are NOT forced to be equal.
        as_from_book_rho = 0.0142 * self.B_MM * self.D_DESIGN_MM
        assert round(as_from_book_rho) == 2659
        assert result.as_design_mm2 == pytest.approx(as_from_book_rho, rel=5e-3)
        assert result.as_design_mm2 != pytest.approx(as_from_book_rho, abs=0.5)

    def test_production_path_reproduces_the_book_selection(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """The production recommendation equals the book's selected 4Φ30.

        The book's selection rule is uniform-diameter and minimum excess among
        the arrangements it lists; the production policy is the same
        (single-diameter, minimum excess) and is explicitly a provisional
        tie-breaker, not a Mabhas 9 clause. What this test establishes is that
        the two agree on this example.
        """
        result = self._run(geometry, materials)

        recommended = result.recommended_candidate
        assert recommended is not None
        assert len(recommended.groups) == 1
        assert recommended.groups[0].bar_diameter_mm == 30.0
        assert recommended.groups[0].bar_count == 4
        # 4Φ30 = 2827 mm^2 (the book's printed area for this selection).
        assert recommended.total_area_mm2 == pytest.approx(2827.0, abs=1.0)
        assert _bar_area(30.0, 4) == pytest.approx(2827.4, abs=1.0)

    def test_forward_capacity_uses_candidate_specific_depth(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """Capacity is evaluated at the recommended candidate's own depth.

        4Φ30 in a 600 mm beam with 40 mm cover and a 10 mm stirrup gives
        d = 600 - 40 - 10 - 15 = 535 mm, which coincides with the book's
        design depth for this arrangement. The capacity trace must therefore
        carry d = 535 mm, the candidate's own As = 2827.4 mm^2 (not the
        required As,design), and a resistance that satisfies phi*Mn >= Mu.
        """
        result = self._run(geometry, materials)
        recommended = result.recommended_candidate
        assert recommended is not None

        step = next(
            r for r in result.results if r.candidate is recommended
        ).capacity_check
        assert step.outcome == EvaluationOutcome.PASS
        iv = step.intermediate_values

        d_candidate = (
            geometry.h_mm
            - geometry.clear_cover_mm
            - geometry.stirrup_diameter_mm
            - recommended.groups[0].bar_diameter_mm / 2.0
        )
        assert d_candidate == pytest.approx(535.0)
        assert iv["d_effective_mm"] == pytest.approx(d_candidate, rel=1e-9)
        assert iv["as_provided_mm2"] == pytest.approx(
            recommended.total_area_mm2, rel=1e-12
        )
        assert iv["as_provided_mm2"] != pytest.approx(result.as_design_mm2, abs=1.0)

        a_mm, c_mm, epsilon_t, phi, phi_mn = _independent_section(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=self.FY_MPA,
            es_mpa=200_000.0,
            fc_prime_mpa=self.FC_MPA,
            b_mm=self.B_MM,
            d_mm=d_candidate,
        )
        assert iv["a_mm"] == pytest.approx(a_mm, rel=1e-9)
        assert iv["c_mm"] == pytest.approx(c_mm, rel=1e-9)
        assert iv["epsilon_t"] == pytest.approx(epsilon_t, rel=1e-9)
        assert iv["phi"] == pytest.approx(phi, rel=1e-9)
        assert iv["phi_mn_nmm"] == pytest.approx(phi_mn, rel=1e-9)
        # Tension-controlled (Clause 9-11-2-3) and adequate (Clause 9-8-1-4).
        assert epsilon_t >= 0.005
        assert phi == pytest.approx(0.90)
        assert phi_mn >= self.MU_NMM

    def test_all_compliant_candidates_satisfy_the_demand(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """Every candidate the production path calls compliant really does
        satisfy Mu at its own effective depth (Clause 9-8-1-4)."""
        result = self._run(geometry, materials)
        assert result.compliant_candidates
        for candidate in result.compliant_candidates:
            step = next(
                r for r in result.results if r.candidate is candidate
            ).capacity_check
            assert step.outcome == EvaluationOutcome.PASS
            iv = step.intermediate_values
            assert iv["phi_mn_nmm"] >= self.MU_NMM
            assert iv["epsilon_t"] >= 0.005


# ---------------------------------------------------------------------------
# Example 5-6 — alternative case
# ---------------------------------------------------------------------------


class TestExample5_6AlternativeEndToEndProductionPath:
    """Mostofinejad Vol. 1 Example 5-6, alternative case (printed pp. 202-205).

    Book inputs: b = 300 mm, h = 550 mm, d = 485 mm (Eq. 5-48a: h - 65),
    Mu = 395.8 kN*m, f'c = 28 MPa, fy = 350 MPa.

    Book results: As = 3056 mm^2 (from its displayed rho = 0.0210) with the
    options 4Φ32 = 3217 mm^2 and 3Φ36 = 3054 mm^2.

    The production path produces **no** compliant candidate for this section.
    That is an engineering result, not a plumbing failure, and this test
    pins down *why* each of the book's own options is rejected, so that a
    future change cannot silently turn an unsatisfiable section into a
    "recommended" design.
    """

    B_MM = 300.0
    H_MM = 550.0
    D_DESIGN_MM = 485.0
    MU_NMM = 395.8e6
    FC_MPA = 28.0
    FY_MPA = 350.0

    @pytest.fixture
    def geometry(self) -> BeamGeometry:
        return BeamGeometry(
            bw_mm=self.B_MM,
            h_mm=self.H_MM,
            d_effective_mm=self.D_DESIGN_MM,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )

    @pytest.fixture
    def materials(self) -> Tuple[ConcreteMaterial, RebarMaterial]:
        return (
            ConcreteMaterial(fc_prime_mpa=self.FC_MPA, lambda_factor=1.0),
            RebarMaterial(fy_mpa=self.FY_MPA, es_mpa=200_000.0),
        )

    def _run(self, geometry: BeamGeometry, materials):
        concrete, rebar = materials
        return run_design_orchestration(
            geometry,
            concrete,
            rebar,
            mu_nmm=self.MU_NMM,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )

    def test_as_design_matches_independent_inverse_design(
        self, geometry: BeamGeometry, materials
    ) -> None:
        result = self._run(geometry, materials)
        expected = _independent_as_req(
            self.B_MM, self.D_DESIGN_MM, self.MU_NMM, self.FC_MPA, self.FY_MPA
        )
        assert result.as_design_mm2 is not None
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        # The book's printed rho = 0.0210 gives As = 3056 mm^2 (rounded).
        as_from_book_rho = 0.0210 * self.B_MM * self.D_DESIGN_MM
        assert round(as_from_book_rho) == 3056
        assert result.as_design_mm2 == pytest.approx(as_from_book_rho, rel=5e-3)

    def test_no_compliant_candidate_and_no_recommendation(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """No arrangement satisfies both the detailing and the ductility rules.

        The section cannot be made to work by picking a different bar layout:
        every enumerated candidate either violates the longitudinal clear
        spacing rule (Clause 9-21-2-1-1) or the tension-controlled ductility
        limit (Clause 9-11-2-3).
        """
        result = self._run(geometry, materials)
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None
        assert result.is_finalizable is False
        assert result.anchorage_verified is None

    def test_book_option_4phi32_is_rejected_on_clear_spacing(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """4Φ32 (the book's first option) fails the clear-spacing rule.

        Provided clear spacing = (300 - 2*40 - 2*10 - 4*32)/3 = 24 mm, which
        is below the governing limit max(25 mm, (4/3)*d_agg, db = 32 mm)
        = 32 mm (Clause 9-21-2-1-1, the longitudinal clear spacing rule).
        """
        result = self._run(geometry, materials)
        candidate = next(
            c for c in result.candidates if c.label == "4Φ32"
        )
        step = next(r for r in result.results if r.candidate is candidate)
        assert step.spacing_check.outcome == EvaluationOutcome.FAIL
        assert step.is_compliant is False

        provided_clear = (300.0 - 80.0 - 20.0 - 4 * 32.0) / 3.0
        assert provided_clear == pytest.approx(24.0)
        assert provided_clear < 32.0

    def test_book_option_3phi36_is_below_the_production_required_area(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """3Φ36 (the book's second option) is *not even enumerated*.

        3Φ36 = 3053.63 mm^2 (the book prints 3054), while the production
        required area is As,design = 3065.70 mm^2 (full precision). The
        catalog only enumerates arrangements whose area is at least the
        target, so the book's option is 12.07 mm^2 (0.39 %) short and never
        reaches the checks.

        The difference stems from the book's use of a rounded reinforcement 
        ratio (ρ ≈ 0.0210) to determine the design area, whereas the production 
        engine uses the full-precision inverse solution derived from the factored 
        moment. Both values are historically recorded here for reference.
        """
        result = self._run(geometry, materials)
        assert result.as_design_mm2 is not None

        book_option_area = _bar_area(36.0, 3)
        assert book_option_area == pytest.approx(3054.0, abs=1.0)
        assert book_option_area < result.as_design_mm2
        assert all(
            c.label != "3Φ36" for c in result.candidates
        ), "3Φ36 provides less than the required area and must not be enumerated"

        # The book's own arithmetic, for the record.
        as_from_book_rho = 0.0210 * self.B_MM * self.D_DESIGN_MM
        assert round(as_from_book_rho) == 3056
        assert result.as_design_mm2 > as_from_book_rho

    def test_candidate_passing_spacing_is_rejected_on_the_ductility_limit(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """3Φ40 satisfies the detailing rules but violates Clause 9-11-2-3.

        At its own effective depth d = 550 - 40 - 10 - 20 = 480 mm the
        section is not tension-controlled: epsilon_t = 0.00362 < 0.005. The
        resistance is sufficient, so the rejection is a ductility rejection,
        not a strength rejection.
        """
        result = self._run(geometry, materials)
        candidate = next(
            c for c in result.candidates if c.label == "3Φ40"
        )
        step = next(r for r in result.results if r.candidate is candidate)

        # Detailing is satisfied: this candidate is rejected on the capacity
        # check alone, which is what makes it a ductility rejection.
        assert step.spacing_check.outcome == EvaluationOutcome.PASS
        assert step.cover_check.outcome == EvaluationOutcome.PASS
        assert step.capacity_check.outcome == EvaluationOutcome.FAIL
        assert step.is_compliant is False

        d_candidate = 550.0 - 40.0 - 10.0 - 40.0 / 2.0
        assert d_candidate == pytest.approx(480.0)
        _, _, epsilon_t, phi, phi_mn = _independent_section(
            as_provided_mm2=candidate.total_area_mm2,
            fy_mpa=self.FY_MPA,
            es_mpa=200_000.0,
            fc_prime_mpa=self.FC_MPA,
            b_mm=self.B_MM,
            d_mm=d_candidate,
        )
        assert epsilon_t < 0.005
        assert step.capacity_check.intermediate_values["epsilon_t"] == pytest.approx(
            epsilon_t, rel=1e-9
        )
        assert step.capacity_check.intermediate_values["phi"] == pytest.approx(
            phi, rel=1e-9
        )
        assert step.capacity_check.intermediate_values["phi_mn_nmm"] == pytest.approx(
            phi_mn, rel=1e-9
        )
        # The resistance is sufficient, but the ductility limit is not met.
        assert phi_mn >= self.MU_NMM
        assert any(
            d.code == "MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED"
            for d in step.capacity_check.diagnostics
        )

    def test_every_rejected_candidate_names_a_governing_reason(
        self, geometry: BeamGeometry, materials
    ) -> None:
        """No candidate may be rejected silently: each carries a blocking
        spacing, cover, capacity or rectangular-tie outcome."""
        result = self._run(geometry, materials)
        assert result.results
        for step in result.results:
            assert step.is_compliant is False
            outcomes = (
                step.spacing_check.outcome,
                step.cover_check.outcome,
                step.capacity_check.outcome,
                step.rect_tie_unrestrained_check.outcome
                if step.rect_tie_unrestrained_check is not None
                else None,
            )
            assert any(
                o in (
                    EvaluationOutcome.FAIL,
                    EvaluationOutcome.INVALID_INPUT,
                    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                    EvaluationOutcome.JURISDICTION_BLOCKED,
                )
                for o in outcomes
            ), step.candidate.label
