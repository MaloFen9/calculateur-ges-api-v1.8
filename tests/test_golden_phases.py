"""
Value goldens for the four phases scheduled for modification: Etd, El, Esca, Eec.

WHY THIS FILE EXISTS
--------------------
`test_etd.py`, `test_el.py`, `test_esca.py` and `test_eec.py` are property
tests: they assert proportionality ratios with a 10 % tolerance, signs, and
"greater than zero". None of them pins a value. A change to a coefficient, to a
weighting rule, or to a sign convention can therefore pass the whole suite.

The upcoming work adds direct-value inputs to these four phases (a supplied
Etd, a supplied El intensity, an Esca on non-crop feedstocks, ITK intensities
expressed per tonne of dry matter). The stated contract is that those additions
are *additive and opt-in*: an input that does not use them must produce exactly
the same numbers. This file is what makes that contract checkable — it pins the
numbers the four phases produce today, per feedstock and in total, at a
relative tolerance of 1e-9.

Values were produced by the engine at the commit that introduced this file and
are deliberately unrounded. Nothing here is a hand-computed expectation: these
are characterisation goldens, so a failure means "the engine moved", not "the
engine is wrong".

THE ONE GOLDEN THAT MOVED
-------------------------
`test_golden_esca_positive_soil_carbon_delta_is_a_net_emission` (formerly
`..._is_flipped_to_a_credit`) was re-baselined when the Esca sign flip was
removed under client decision D-2: -150000.0 became +150000.0 on its own
isolated scenario. It was written to be the only assertion that would move,
and it was: the 95 other engine tests passed unmodified across that change.
See its docstring for the measured before/after.
"""

import pytest

from app.engine.ghg_calculator import _EnrichedCalculationInput
from app.engine.phases.eec import EecCalculator
from app.engine.phases.el import ElCalculator
from app.engine.phases.esca import EscaCalculator
from app.engine.phases.etd import EtdCalculator
from app.schemas.calculation_input import (
    BiogasProcessingData,
    BiogasUpgradingData,
    CalculationInputSchema,
    CalculationMethodologyReference,
    CropAttributes,
    DigestateStorageData,
    EmissionFactorsInput,
    EnergyConsumptionInput,
    FeedstockData,
    FertilizerInput,
    PhytosanitaryProductInput,
    SeedsInput,
    SiteData,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS

# Relative tolerance of every golden assertion in this module.
REL_TOL = 1e-9


# =============================================================================
# SCENARIO
# =============================================================================


def _methodology() -> CalculationMethodologyReference:
    """
    Build the methodology reference of the phase golden scenario.

    Returns:
        CalculationMethodologyReference on AR6_100 / RED_III
    """
    return CalculationMethodologyReference(
        gwp_method="AR6_100",
        emission_factors_version="neometh_1.8",
        regulatory_framework="RED_III",
        country_code="FR",
    )


def _site_data() -> SiteData:
    """
    Build the site data of the phase golden scenario.

    The injected volume is deliberately lower than the theoretical potential of
    the mix, so the realised-versus-theoretical energy split that all four
    phases apply is actually exercised (a scenario where they coincide would
    hide a change in that weighting).

    Returns:
        SiteData for the phase golden scenario
    """
    return SiteData(
        production_period_hours=8760.0,
        biomethane_injected_volume_m3=1_450_000.0,
        electricity_consumption_kwh=180_000.0,
        natural_gas_consumption_mj=0.0,
        wood_chips_consumption_mj=0.0,
        biogas_self_consumption_boiler_m3=60_000.0,
        biogas_self_consumption_chp_m3=0.0,
        biogas_flared_volume_m3=0.0,
        biogas_processing=BiogasProcessingData(
            biogas_leaks_method="default",
            biogas_leaks_scenario_code="best_practice_ademe_fr",
        ),
        digestate_storage=DigestateStorageData(
            hydraulic_retention_time_days=45.0,
            post_digester_present=True,
            ch4_emission_method="default",
            digestate_quantity_method="estimated",
            digestate_separated=False,
            liquid_storage_type_code="open_with_crust",
            liquid_storage_below_20c=False,
        ),
        biogas_upgrading=BiogasUpgradingData(
            upgrading_technology_code="membrane",
            off_gas_abatement=False,
            ch4_slip_method="default",
        ),
        co2_capture_enabled=False,
        co2_capture_data=None,
    )


def _maize_with_full_itk() -> FeedstockData:
    """
    Dedicated maize crop carrying a complete ITK.

    Covers every Eec contributor at once: seeds, chemical N, organic N, other
    fertilizer, plant protection and two energy carriers.

    Returns:
        FeedstockData for the maize crop
    """
    return FeedstockData(
        feedstock_name="Maïs ensilage",
        category_code="GOLDEN_CROP_MAIZE",
        is_crop=True,
        is_manure=False,
        quantity_tons=5_000.0,
        transport_distance_km=15.0,
        dry_matter_fraction=0.35,
        organic_matter_fraction=0.95,
        methane_potential_m3_per_tom=350.0,
        biogas_methane_content_percent=55.0,
        nitrogen_content_kgN_per_tfm=4.5,
        crop_attributes=CropAttributes(
            crop_type="maize",
            crop_yield_tdm_per_ha=13.7,
            seeds=SeedsInput(quantity=36.0, unit="kg_per_ha"),
            chemical_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="ammonium_nitrate", amount_kgN_per_ha=142.0
                )
            ],
            organic_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="digestate_or_composting", amount_kgN_per_ha=63.5
                )
            ],
            other_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="triple_superphosphate", amount_kgN_per_ha=45.0
                )
            ],
            plant_protection_products=[
                PhytosanitaryProductInput(
                    amount_kg_per_ha=1.8,
                    emission_factor_value=10.7,
                    emission_factor_unit="kgCO2eq/kg",
                )
            ],
            energy_consumptions=[
                EnergyConsumptionInput(
                    energy_type_code="diesel",
                    amount_per_ha=118.0,
                    emission_factor_value=3.24,
                    emission_factor_unit="kgCO2eq/L",
                ),
                EnergyConsumptionInput(
                    energy_type_code="electricity",
                    amount_per_ha=52.0,
                    emission_factor_value=0.0571,
                    emission_factor_unit="kgCO2eq/kWh",
                ),
            ],
            soil_carbon_delta_kgco2eq_per_tfm=-4.25,
            converted_grassland_area_ha=None,
        ),
    )


def _rye_cive_with_land_use_change() -> FeedstockData:
    """
    Catch crop carrying a permanent-grassland conversion.

    This is the only feedstock of the scenario that produces a non-zero El.

    Returns:
        FeedstockData for the rye catch crop
    """
    return FeedstockData(
        feedstock_name="CIVE seigle",
        category_code="GOLDEN_CROP_RYE",
        is_crop=True,
        is_manure=False,
        quantity_tons=1_250.0,
        transport_distance_km=42.0,
        dry_matter_fraction=0.28,
        organic_matter_fraction=0.93,
        methane_potential_m3_per_tom=320.0,
        biogas_methane_content_percent=53.5,
        nitrogen_content_kgN_per_tfm=3.1,
        crop_attributes=CropAttributes(
            crop_type="rye",
            crop_yield_tdm_per_ha=5.4,
            seeds=SeedsInput(quantity=120.0, unit="kg_per_ha"),
            chemical_n_fertilizers=[
                FertilizerInput(fertilizer_type_code="urea", amount_kgN_per_ha=60.0)
            ],
            energy_consumptions=[
                EnergyConsumptionInput(
                    energy_type_code="diesel",
                    amount_per_ha=74.0,
                    emission_factor_value=3.24,
                    emission_factor_unit="kgCO2eq/L",
                )
            ],
            soil_carbon_delta_kgco2eq_per_tfm=None,
            converted_grassland_area_ha=2.5,
        ),
    )


def _cattle_manure() -> FeedstockData:
    """
    Livestock effluent, the only feedstock earning the effluent Esca credit.

    Returns:
        FeedstockData for the cattle manure
    """
    return FeedstockData(
        feedstock_name="Fumier bovin",
        category_code="GOLDEN_MANURE",
        is_crop=False,
        is_manure=True,
        quantity_tons=3_500.0,
        transport_distance_km=8.0,
        dry_matter_fraction=0.22,
        organic_matter_fraction=0.80,
        methane_potential_m3_per_tom=210.0,
        biogas_methane_content_percent=60.0,
        nitrogen_content_kgN_per_tfm=5.2,
        upstream_emission_intensity_kgco2eq_per_tfm=0.0,
    )


def _biowaste_with_upstream_emissions() -> FeedstockData:
    """
    Biowaste carrying a direct upstream emission intensity.

    This is the non-crop branch of Eec: emissions come straight from
    `upstream_emission_intensity_kgco2eq_per_tfm`, with no ITK involved.

    Returns:
        FeedstockData for the biowaste
    """
    return FeedstockData(
        feedstock_name="Biodéchets IAA",
        category_code="GOLDEN_BIOWASTE",
        is_crop=False,
        is_manure=False,
        quantity_tons=2_750.0,
        transport_distance_km=63.0,
        dry_matter_fraction=0.30,
        organic_matter_fraction=0.85,
        methane_potential_m3_per_tom=400.0,
        biogas_methane_content_percent=58.0,
        nitrogen_content_kgN_per_tfm=3.5,
        upstream_emission_intensity_kgco2eq_per_tfm=18.75,
    )


def create_phase_golden_input() -> CalculationInputSchema:
    """
    Build the four-feedstock scenario shared by every golden in this module.

    Returns:
        CalculationInputSchema for the phase golden scenario
    """
    return CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[
            _maize_with_full_itk(),
            _rye_cive_with_land_use_change(),
            _cattle_manure(),
            _biowaste_with_upstream_emissions(),
        ],
    )


def _enrich(input_schema: CalculationInputSchema) -> _EnrichedCalculationInput:
    """
    Wrap an input schema with empty emission factors, as a DB-less run does.

    Args:
        input_schema: Calculation input

    Returns:
        Enriched input accepted by the phase calculators
    """
    return _EnrichedCalculationInput(
        input_schema,
        EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[]),
    )


@pytest.fixture(scope="module")
def golden_input() -> _EnrichedCalculationInput:
    """
    Build the enriched golden scenario once for the whole module.

    Returns:
        Enriched input for the phase golden scenario
    """
    return _enrich(create_phase_golden_input())


def _assert_close(actual: float, expected: float, label: str) -> None:
    """
    Assert two floats match within REL_TOL, with a readable failure message.

    Args:
        actual: Value produced by the engine
        expected: Golden reference value
        label: Field name used in the failure message
    """
    __tracebackhide__ = True
    assert actual == pytest.approx(expected, rel=REL_TOL, abs=1e-12), (
        f"{label}: expected {expected!r}, got {actual!r}"
    )


def _assert_by_feedstock(result: dict, expected_rows: list, phase: str) -> None:
    """
    Assert every numeric field of every per-feedstock row of a phase result.

    Args:
        result: Phase calculator result
        expected_rows: Golden rows, in feedstock order
        phase: Phase name used in failure messages
    """
    __tracebackhide__ = True
    rows = result["by_feedstock"]
    assert len(rows) == len(expected_rows), f"{phase}: feedstock count changed"
    for row, expected in zip(rows, expected_rows):
        assert row["category_code"] == expected["category_code"]
        for name, value in expected.items():
            if name == "category_code":
                continue
            label = f"{phase}[{expected['category_code']}].{name}"
            if isinstance(value, (bool, str)):
                assert row[name] == value, f"{label}: expected {value!r}, got {row[name]!r}"
            else:
                _assert_close(row[name], value, label)


# =============================================================================
# GOLDEN VALUES
# =============================================================================

GOLDEN_ETD_TOTAL_KGCO2EQ = 28291.981481481485
GOLDEN_ETD_BY_FEEDSTOCK = [
    {
        "category_code": "GOLDEN_CROP_MAIZE",
        "etd_kgco2eq": 6454.444444444445,
        "etd_coefficient_gco2eq_per_mj": 0.23417853529255722,
        "energy_produced_mj": 20831124.999999993,
    },
    {
        "category_code": "GOLDEN_CROP_RYE",
        "etd_kgco2eq": 4518.111111111111,
        "etd_coefficient_gco2eq_per_mj": 0.9157435162859989,
        "energy_produced_mj": 3728928.0,
    },
    {
        "category_code": "GOLDEN_MANURE",
        "etd_kgco2eq": 2409.659259259259,
        "etd_coefficient_gco2eq_per_mj": 0.39325435850896584,
        "energy_produced_mj": 4631088.0,
    },
    {
        "category_code": "GOLDEN_BIOWASTE",
        "etd_kgco2eq": 14909.76666666667,
        "etd_coefficient_gco2eq_per_mj": 1.1221628783099964,
        "energy_produced_mj": 10041900.0,
    },
]

GOLDEN_EL_TOTAL_KGCO2EQ = 10375.0
GOLDEN_EL_BY_FEEDSTOCK = [
    {
        "category_code": "GOLDEN_CROP_MAIZE",
        "el_kgco2eq": 0.0,
        "el_coefficient_gco2eq_per_mj": 0.0,
        "energy_produced_mj": 0.0,
    },
    {
        "category_code": "GOLDEN_CROP_RYE",
        "el_kgco2eq": 10375.0,
        "el_coefficient_gco2eq_per_mj": 2.102834292433051,
        "energy_produced_mj": 3728928.0,
        "grassland_area_ha": 2.5,
    },
    {
        "category_code": "GOLDEN_MANURE",
        "el_kgco2eq": 0.0,
        "el_coefficient_gco2eq_per_mj": 0.0,
        "energy_produced_mj": 0.0,
    },
    {
        "category_code": "GOLDEN_BIOWASTE",
        "el_kgco2eq": 0.0,
        "el_coefficient_gco2eq_per_mj": 0.0,
        "energy_produced_mj": 0.0,
    },
]

GOLDEN_ESCA_TOTAL_KGCO2EQ = -496449.99999999994
GOLDEN_ESCA_BY_FEEDSTOCK = [
    {
        "category_code": "GOLDEN_CROP_MAIZE",
        "esca_kgco2eq": -21250.0,
        "esca_coefficient_gco2eq_per_mj": -0.7709871729161915,
        "energy_produced_mj": 20831124.999999993,
        "crop_carbon_credit_kgco2eq": -21250.0,
        "effluent_carbon_credit_kgco2eq": 0.0,
    },
    {
        "category_code": "GOLDEN_CROP_RYE",
        "esca_kgco2eq": 0.0,
        "esca_coefficient_gco2eq_per_mj": 0.0,
        "energy_produced_mj": 3728928.0,
        "crop_carbon_credit_kgco2eq": 0.0,
        "effluent_carbon_credit_kgco2eq": 0.0,
    },
    {
        "category_code": "GOLDEN_MANURE",
        "esca_kgco2eq": -475199.99999999994,
        "esca_coefficient_gco2eq_per_mj": -77.5522391580404,
        "energy_produced_mj": 4631088.0,
        "crop_carbon_credit_kgco2eq": 0.0,
        "effluent_carbon_credit_kgco2eq": -475199.99999999994,
    },
    {
        "category_code": "GOLDEN_BIOWASTE",
        "esca_kgco2eq": 0.0,
        "esca_coefficient_gco2eq_per_mj": 0.0,
        "energy_produced_mj": 10041900.0,
        "crop_carbon_credit_kgco2eq": 0.0,
        "effluent_carbon_credit_kgco2eq": 0.0,
    },
]

GOLDEN_EEC_TOTAL_KGCO2EQ = 362784.7994120033
GOLDEN_EEC_BY_FEEDSTOCK = [
    {
        "category_code": "GOLDEN_CROP_MAIZE",
        "eec_kgco2eq": 262732.6771897811,
        "eec_coefficient_gco2eq_per_mj": 9.532401130317727,
        "energy_produced_mj": 20831124.999999993,
        "is_crop": True,
        "calculation_method": "calculated_from_activity",
    },
    {
        "category_code": "GOLDEN_CROP_RYE",
        "eec_kgco2eq": 48489.62222222221,
        "eec_coefficient_gco2eq_per_mj": 9.828013536001215,
        "energy_produced_mj": 3728928.0,
        "is_crop": True,
        "calculation_method": "calculated_from_activity",
    },
    {
        "category_code": "GOLDEN_MANURE",
        "eec_kgco2eq": 0.0,
        "eec_coefficient_gco2eq_per_mj": 0.0,
        "energy_produced_mj": 4631088.0,
        "is_crop": False,
        "calculation_method": "direct_value",
    },
    {
        "category_code": "GOLDEN_BIOWASTE",
        "eec_kgco2eq": 51562.5,
        "eec_coefficient_gco2eq_per_mj": 3.8807799415277575,
        "energy_produced_mj": 10041900.0,
        "is_crop": False,
        "calculation_method": "direct_value",
    },
]


# =============================================================================
# GOLDEN TESTS
# =============================================================================


def test_golden_etd_is_unchanged(golden_input):
    """Every Etd figure of the phase golden scenario is unchanged."""
    result = EtdCalculator().calculate(golden_input, constants=DEFAULT_CONSTANTS)
    _assert_close(result["total_kgco2eq"], GOLDEN_ETD_TOTAL_KGCO2EQ, "etd.total_kgco2eq")
    _assert_by_feedstock(result, GOLDEN_ETD_BY_FEEDSTOCK, "etd")


def test_golden_el_is_unchanged(golden_input):
    """Every El figure of the phase golden scenario is unchanged."""
    result = ElCalculator().calculate(golden_input, constants=DEFAULT_CONSTANTS)
    _assert_close(result["total_kgco2eq"], GOLDEN_EL_TOTAL_KGCO2EQ, "el.total_kgco2eq")
    _assert_by_feedstock(result, GOLDEN_EL_BY_FEEDSTOCK, "el")


def test_golden_esca_is_unchanged(golden_input):
    """Every Esca figure of the phase golden scenario is unchanged."""
    result = EscaCalculator().calculate(golden_input, constants=DEFAULT_CONSTANTS)
    _assert_close(result["total_kgco2eq"], GOLDEN_ESCA_TOTAL_KGCO2EQ, "esca.total_kgco2eq")
    _assert_by_feedstock(result, GOLDEN_ESCA_BY_FEEDSTOCK, "esca")


def test_golden_eec_is_unchanged(golden_input):
    """Every Eec figure of the phase golden scenario is unchanged."""
    result = EecCalculator().calculate(golden_input, constants=DEFAULT_CONSTANTS)
    _assert_close(result["total_kgco2eq"], GOLDEN_EEC_TOTAL_KGCO2EQ, "eec.total_kgco2eq")
    _assert_by_feedstock(result, GOLDEN_EEC_BY_FEEDSTOCK, "eec")


@pytest.mark.parametrize(
    "calculator_class, golden_rows, total_key",
    [
        (EtdCalculator, GOLDEN_ETD_BY_FEEDSTOCK, "etd_kgco2eq"),
        (ElCalculator, GOLDEN_EL_BY_FEEDSTOCK, "el_kgco2eq"),
        (EscaCalculator, GOLDEN_ESCA_BY_FEEDSTOCK, "esca_kgco2eq"),
        (EecCalculator, GOLDEN_EEC_BY_FEEDSTOCK, "eec_kgco2eq"),
    ],
)
def test_goldens_are_self_consistent(golden_input, calculator_class, golden_rows, total_key):
    """Each phase total is the sum of its own per-feedstock rows."""
    result = calculator_class().calculate(golden_input, constants=DEFAULT_CONSTANTS)
    _assert_close(
        result["total_kgco2eq"],
        sum(row[total_key] for row in golden_rows),
        f"{calculator_class.__name__}: total vs sum of rows",
    )


@pytest.mark.parametrize(
    "calculator_class",
    [EtdCalculator, ElCalculator, EscaCalculator, EecCalculator],
)
def test_omitting_constants_is_equivalent_to_passing_the_defaults(
    golden_input, calculator_class
):
    """`constants=None` resolves to DEFAULT_CONSTANTS in every phase."""
    explicit = calculator_class().calculate(golden_input, constants=DEFAULT_CONSTANTS)
    implicit = calculator_class().calculate(golden_input)
    assert explicit == implicit


# =============================================================================
# BEHAVIOURS THAT ARE ABOUT TO BE EXTENDED — PINNED AS THEY STAND TODAY
# =============================================================================


def test_golden_etd_is_derived_only_from_distance_and_tonnage():
    """
    Etd has no direct-value input today.

    The whole of Etd comes from `transport_distance_km` times a truck model.
    Two feedstocks with the same tonnage and the same distance therefore
    produce the same Etd whatever else differs between them. Pinned so that
    adding a supplied-Etd slot cannot silently alter the derived branch.
    """
    base = _cattle_manure()
    twin = base.model_copy(
        update={
            "category_code": "TWIN",
            "is_manure": False,
            "dry_matter_fraction": 0.31,
            "organic_matter_fraction": 0.9,
            "methane_potential_m3_per_tom": 512.0,
            "nitrogen_content_kgN_per_tfm": 1.0,
        }
    )
    schema = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[base, twin],
    )
    result = EtdCalculator().calculate(_enrich(schema), constants=DEFAULT_CONSTANTS)
    rows = result["by_feedstock"]
    _assert_close(rows[0]["etd_kgco2eq"], rows[1]["etd_kgco2eq"], "twin Etd")
    # Etd is also independent of the rest of the mix, so it matches the value
    # this same feedstock scores in the four-feedstock golden scenario.
    _assert_close(
        rows[0]["etd_kgco2eq"],
        GOLDEN_ETD_BY_FEEDSTOCK[2]["etd_kgco2eq"],
        "manure Etd vs the golden scenario",
    )


def test_golden_el_is_zero_for_a_non_crop_whatever_its_size():
    """
    El has no per-tonne intensity input today.

    El reads `crop_attributes.converted_grassland_area_ha` and nothing else, so
    a non-crop feedstock is structurally incapable of carrying an El. Pinned so
    that adding a supplied El intensity is visibly a new branch, not a change
    to this one.
    """
    schema = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[_cattle_manure(), _biowaste_with_upstream_emissions()],
    )
    result = ElCalculator().calculate(_enrich(schema), constants=DEFAULT_CONSTANTS)
    assert result["total_kgco2eq"] == 0.0
    assert all(row["el_kgco2eq"] == 0.0 for row in result["by_feedstock"])


def test_golden_esca_is_blind_to_a_non_crop_that_is_not_manure():
    """
    Esca has no direct-value input for non-crop feedstocks today.

    The crop branch reads `crop_attributes.soil_carbon_delta_kgco2eq_per_tfm`,
    which a non-crop cannot carry, and the effluent branch fires only on
    `is_manure`. A biowaste therefore always scores exactly zero.
    """
    schema = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[_biowaste_with_upstream_emissions()],
    )
    result = EscaCalculator().calculate(_enrich(schema), constants=DEFAULT_CONSTANTS)
    assert result["total_kgco2eq"] == 0.0
    assert result["by_feedstock"][0]["crop_carbon_credit_kgco2eq"] == 0.0
    assert result["by_feedstock"][0]["effluent_carbon_credit_kgco2eq"] == 0.0


def test_golden_esca_positive_soil_carbon_delta_is_a_net_emission():
    """
    RE-BASELINED under client decision D-2. The single golden that moved.

    Before -- the defect this test used to characterise: `esca.py` coerced any
    positive `soil_carbon_delta_kgco2eq_per_tfm` to its opposite before
    multiplying by the tonnage, in two places (the accumulation loop and the
    per-source detail block). A user declaring a soil carbon LOSS of
    +30 kgCO2eq/tFM on 5 000 t received a CREDIT.

    After -- decision D-2, RED III Annex V part C: negative means carbon
    credit, positive means net emission, and the supplied sign is transmitted
    untouched.

    Measured delta, on this scenario and this scenario only:

        crop_carbon_credit_kgco2eq   -150000.0  ->  +150000.0
        total_kgco2eq                -150000.0  ->  +150000.0

    Cause: removal of the two `if delta_value > 0: delta_value = -delta_value`
    coercions in `esca.py`. Nothing else changed; the other 95 engine tests,
    including every other golden in this file, passed unmodified before and
    after. A declared LOSS now increases the score, which is the point.
    """
    crop = _maize_with_full_itk()
    losing_crop = crop.model_copy(
        update={
            "crop_attributes": crop.crop_attributes.model_copy(
                update={"soil_carbon_delta_kgco2eq_per_tfm": 30.0}
            )
        }
    )
    schema = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[losing_crop],
    )
    result = EscaCalculator().calculate(_enrich(schema), constants=DEFAULT_CONSTANTS)

    declared_loss_kgco2eq = 30.0 * losing_crop.quantity_tons
    _assert_close(
        result["by_feedstock"][0]["crop_carbon_credit_kgco2eq"],
        declared_loss_kgco2eq,
        "esca.crop_carbon_credit_kgco2eq for a declared soil carbon LOSS",
    )
    _assert_close(result["total_kgco2eq"], 150_000.0, "esca.total_kgco2eq")

    # A declared sequestration is still a credit: the sign passthrough works
    # both ways, it is not a blanket sign inversion.
    storing_crop = crop.model_copy(
        update={
            "crop_attributes": crop.crop_attributes.model_copy(
                update={"soil_carbon_delta_kgco2eq_per_tfm": -30.0}
            )
        }
    )
    stored = EscaCalculator().calculate(
        _enrich(
            CalculationInputSchema(
                methodology=_methodology(),
                site_data=_site_data(),
                feedstock_data=[storing_crop],
            )
        ),
        constants=DEFAULT_CONSTANTS,
    )
    _assert_close(stored["total_kgco2eq"], -150_000.0, "esca.total_kgco2eq (storage)")


def test_golden_eec_crop_with_a_null_yield_scores_zero():
    """
    Characterisation of the ITK yield guard.

    `calculate_crop_emission_from_activity_data` returns 0.0 as soon as the
    yield is not strictly positive, discarding the whole ITK silently. The
    schema forbids a yield of 0, so this is only reachable through a dry matter
    fraction that drives `yield_tfm_per_ha` to zero — pinned because the
    per-tonne-of-dry-matter ITK work has to decide what happens here.
    """
    crop = _maize_with_full_itk()
    no_yield = crop.model_copy(
        update={
            "dry_matter_fraction": 0.0,
            "crop_attributes": crop.crop_attributes.model_copy(
                update={"soil_carbon_delta_kgco2eq_per_tfm": None}
            ),
        }
    )
    schema = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[no_yield],
    )
    result = EecCalculator().calculate(_enrich(schema), constants=DEFAULT_CONSTANTS)
    assert result["total_kgco2eq"] == 0.0


def test_golden_eec_per_hectare_itk_equals_the_algebraic_per_tonne_form():
    """
    The identity the per-tonne-of-dry-matter ITK rewrite relies on.

    `eec.py` divides every per-hectare intensity by
    `yield_tfm_per_ha = crop_yield_tdm_per_ha / dry_matter_fraction`. Hence
    `intensity/ha / yield_tfm_per_ha == intensity/tDM * dry_matter_fraction`,
    and feeding intensities already expressed per tonne of dry matter with a
    declared yield of 1.0 tDM/ha reproduces the per-hectare result exactly.

    Pinned as an executable proof of the algebra, so the rewrite can be argued
    from a green test rather than from a comment.
    """
    crop = _maize_with_full_itk()
    dry_matter = crop.dry_matter_fraction
    yield_tdm_per_ha = crop.crop_attributes.crop_yield_tdm_per_ha

    def _per_tonne_dm(value_per_ha: float) -> float:
        """Convert a per-hectare intensity to a per-tonne-of-dry-matter one."""
        return value_per_ha / yield_tdm_per_ha

    attrs = crop.crop_attributes
    rescaled = attrs.model_copy(
        update={
            "crop_yield_tdm_per_ha": 1.0,
            "seeds": attrs.seeds.model_copy(
                update={"quantity": _per_tonne_dm(attrs.seeds.quantity)}
            ),
            "chemical_n_fertilizers": [
                f.model_copy(update={"amount_kgN_per_ha": _per_tonne_dm(f.amount_kgN_per_ha)})
                for f in attrs.chemical_n_fertilizers
            ],
            "organic_n_fertilizers": [
                f.model_copy(update={"amount_kgN_per_ha": _per_tonne_dm(f.amount_kgN_per_ha)})
                for f in attrs.organic_n_fertilizers
            ],
            "other_fertilizers": [
                f.model_copy(update={"amount_kgN_per_ha": _per_tonne_dm(f.amount_kgN_per_ha)})
                for f in attrs.other_fertilizers
            ],
            "plant_protection_products": [
                p.model_copy(update={"amount_kg_per_ha": _per_tonne_dm(p.amount_kg_per_ha)})
                for p in attrs.plant_protection_products
            ],
            "energy_consumptions": [
                e.model_copy(update={"amount_per_ha": _per_tonne_dm(e.amount_per_ha)})
                for e in attrs.energy_consumptions
            ],
        }
    )

    per_hectare = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[crop],
    )
    per_tonne_dm = CalculationInputSchema(
        methodology=_methodology(),
        site_data=_site_data(),
        feedstock_data=[crop.model_copy(update={"crop_attributes": rescaled})],
    )

    calculator = EecCalculator()
    reference = calculator.calculate(_enrich(per_hectare), constants=DEFAULT_CONSTANTS)
    rewritten = calculator.calculate(_enrich(per_tonne_dm), constants=DEFAULT_CONSTANTS)

    # The N2O field-emission term is a linear function of the nitrogen amount,
    # so the whole Eec is homogeneous of degree one in the ITK intensities and
    # the identity holds on the total, not just on a single contributor.
    _assert_close(
        rewritten["total_kgco2eq"],
        reference["total_kgco2eq"],
        "per-tonne-DM ITK vs per-hectare ITK",
    )
    assert dry_matter > 0  # guards the identity's precondition


def _dump_goldens() -> None:
    """Print the golden tables, for use when a re-baseline is justified."""
    enriched = _enrich(create_phase_golden_input())
    for name, calculator in (
        ("ETD", EtdCalculator()),
        ("EL", ElCalculator()),
        ("ESCA", EscaCalculator()),
        ("EEC", EecCalculator()),
    ):
        result = calculator.calculate(enriched, constants=DEFAULT_CONSTANTS)
        print(f"GOLDEN_{name}_TOTAL_KGCO2EQ = {result['total_kgco2eq']!r}")
        print(f"GOLDEN_{name}_BY_FEEDSTOCK = [")
        for row in result["by_feedstock"]:
            printable = {k: v for k, v in row.items() if k != "feedstock_index"}
            print(f"    {printable!r},")
        print("]")


if __name__ == "__main__":
    _dump_goldens()
