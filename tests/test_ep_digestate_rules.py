"""
CH4 and N2O of the digestate storage: the rules of NEO-DEM-100 and NEO-DEM-102.

The reference figures come from the 2026 Biogazmer audit, computed with the
« Biomethane CFP Calculator - NEOMETH 1.8 » workbook.
"""

import dataclasses

import pytest

from app.engine.ghg_calculator import _EnrichedCalculationInput
from app.engine.phases.ep import EpCalculator
from app.schemas.calculation_input import CalculationInputSchema, DigestateStorageData
from app.utils.calculation_constants import DEFAULT_CONSTANTS

#: kgCO2eq per Nm3 of CH4: volumic mass times the AR6 GWP.
KGCO2EQ_PER_NM3 = 0.7173 * 27.0

#: Biogazmer 2026: 20 452.7 t of raw digestate, separated, liquid above 20 °C.
BIOGAZMER = {
    "ch4_emission_method": "measured",
    "digestate_quantity_method": "provided",
    "raw_digestate_production_tons": 20452.7,
    "digestate_separated": True,
    "liquid_storage_type_code": "open_without_crust",
    "liquid_storage_below_20c": False,
    "liquid_remaining_methane_potential_nm3_per_ton": 1.0,
    "solid_storage_type_code": "solid_open_standard",
    "solid_remaining_methane_potential_nm3_per_ton": 14.1,
}
LIQUID_NM3 = 20452.7 * 0.85 * 1.0 * 0.75
SOLID_NM3 = 20452.7 * 0.15 * 14.1 * 0.04


@pytest.fixture
def run(default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
    """Run the digestate storage alone: its CH4 and N2O, both in kgCO2eq."""

    def _run(constants=DEFAULT_CONSTANTS, **storage):
        site_data = minimal_site_data.model_copy(
            update={"digestate_storage": DigestateStorageData(**storage)}
        )
        schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock],
        )
        enriched = _EnrichedCalculationInput(schema, empty_emission_factors)
        calculator = EpCalculator()
        return {
            "ch4": calculator._calculate_digestate_storage_methane(enriched, constants),
            "n2o": calculator._calculate_digestate_storage_n2o(enriched, constants),
        }

    return _run


def _nm3(emissions) -> float:
    """CH4 of the digestate storage, back in Nm3."""
    return emissions["ch4"] / KGCO2EQ_PER_NM3


class TestTheSolidPhase:
    """NEO-DEM-100: the solid emits 4 % of its RMP, whatever its temperature."""

    def test_the_biogazmer_audit_case(self, run):
        both = _nm3(run(**BIOGAZMER))
        liquid = _nm3(run(**{**BIOGAZMER, "solid_storage_type_code": "closed_gas_tight"}))

        assert both - liquid == pytest.approx(1730.30, abs=0.01)
        assert liquid == pytest.approx(13038.6, abs=0.1)
        # The audit reads 0.402 and 3.03 gCO2eq/MJ: same injected energy, so the
        # ratio of the two volumes is the ratio of the two figures.
        energy_mj = liquid * KGCO2EQ_PER_NM3 * 1000 / 3.03
        assert both * KGCO2EQ_PER_NM3 * 1000 / energy_mj == pytest.approx(3.43, abs=0.005)
        assert (both - liquid) * KGCO2EQ_PER_NM3 * 1000 / energy_mj == pytest.approx(
            0.402, abs=0.001
        )

    @pytest.mark.parametrize("below_20c", [True, False, None])
    def test_its_temperature_has_no_effect(self, run, below_20c):
        emissions = run(**BIOGAZMER, solid_storage_below_20c=below_20c)
        assert _nm3(emissions) == pytest.approx(LIQUID_NM3 + SOLID_NM3)

    def test_a_gas_tight_storage_emits_nothing(self, run):
        emissions = run(**{**BIOGAZMER, "solid_storage_type_code": "closed_gas_tight"})
        assert _nm3(emissions) == pytest.approx(LIQUID_NM3)

    def test_the_coefficient_is_read_from_the_constants(self, run):
        constants = dataclasses.replace(
            DEFAULT_CONSTANTS,
            calculation_coefficients=dataclasses.replace(
                DEFAULT_CONSTANTS.calculation_coefficients,
                digestate_solid_rmp_emission_fraction=0.08,
            ),
        )
        assert _nm3(run(constants, **BIOGAZMER)) == pytest.approx(LIQUID_NM3 + 2 * SOLID_NM3)


class TestTheLiquidRmpMethod:
    """NEO-DEM-102: mesophilic RMP and temperature, or RMP at 20 °C over 60 days."""

    UNSEPARATED = {**BIOGAZMER, "digestate_separated": False}

    @pytest.mark.parametrize("below_20c, factor", [(True, 0.25), (False, 0.75), (None, 0.75)])
    def test_the_mesophilic_method_is_the_default(self, run, below_20c, factor):
        storage = {**self.UNSEPARATED, "liquid_storage_below_20c": below_20c}
        assert _nm3(run(**storage)) == pytest.approx(20452.7 * factor)
        assert _nm3(run(**storage, liquid_rmp_method="mesophilic")) == pytest.approx(
            20452.7 * factor
        )

    @pytest.mark.parametrize("below_20c", [True, False, None])
    def test_the_20c_method_emits_it_all_at_any_temperature(self, run, below_20c):
        storage = {
            "liquid_storage_below_20c": below_20c,
            "liquid_rmp_method": "20c_60d",
        }
        assert _nm3(run(**{**self.UNSEPARATED, **storage})) == pytest.approx(20452.7)
        assert _nm3(run(**{**BIOGAZMER, **storage})) == pytest.approx(
            20452.7 * 0.85 + SOLID_NM3
        )

    def test_its_coefficient_is_read_from_the_constants(self, run):
        constants = dataclasses.replace(
            DEFAULT_CONSTANTS,
            calculation_coefficients=dataclasses.replace(
                DEFAULT_CONSTANTS.calculation_coefficients,
                digestate_liquid_rmp_20c_60d_emission_fraction=0.9,
            ),
        )
        emissions = run(constants, **self.UNSEPARATED, liquid_rmp_method="20c_60d")
        assert _nm3(emissions) == pytest.approx(20452.7 * 0.9)


class TestTheDefaultMethod:
    """NEO-DEM-102: no figure for a solid phase, so a separation is ignored."""

    def test_a_recorded_separation_changes_nothing(self, run):
        storage = {
            "hydraulic_retention_time_days": 30.0,
            "post_digester_present": False,
            "ch4_emission_method": "default",
            "digestate_quantity_method": "estimated",
            "liquid_storage_type_code": "open_with_crust",
            "solid_storage_type_code": "solid_open_standard",
        }
        separated = run(**storage, digestate_separated=True)
        whole = run(**storage, digestate_separated=False)

        assert whole["n2o"] > 0
        assert separated == whole

    def test_the_measured_method_still_separates_the_n2o(self, run):
        separated = run(**BIOGAZMER)
        whole = run(**{**BIOGAZMER, "digestate_separated": False})
        assert separated["n2o"] != whole["n2o"]
