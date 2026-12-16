"""
Tests du bloc CO2 : crédits ECCR / ECCS et slip CH4 (NEO-DEM-107)

Règle : aucun crédit sur une valeur estimée. Seul le CO2 exporté saisi donne un
crédit, et seul le CH4 des offgas récupéré est déduit du slip.
"""
import pytest
from pydantic import ValidationError

from app.engine.ghg_calculator import GHGECalculator, _EnrichedCalculationInput
from app.engine.phases.eccr_eccs import EccrEccsCalculator
from app.engine.phases.ep import EpCalculator
from app.schemas.calculation_input import (
    BiogasUpgradingData,
    CalculationInputSchema,
    CO2CaptureData,
    EmissionFactorsInput,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS

MEASURED_SLIP_PERCENT = 0.5


@pytest.fixture
def build_input(default_methodology, minimal_site_data, manure_feedstock):
    """Build an enriched input around a CO2 unit; None means no unit."""

    def _build(co2_data=None, *, off_gas_abatement=False, slip_method="measured"):
        site = minimal_site_data.model_dump()
        site["biogas_upgrading"] = BiogasUpgradingData(
            upgrading_technology_code="membrane_separation",
            off_gas_abatement=off_gas_abatement,
            ch4_slip_method=slip_method,
            ch4_slip_measured_percent=MEASURED_SLIP_PERCENT,
        ).model_dump()
        site["co2_capture_enabled"] = co2_data is not None
        site["co2_capture_data"] = co2_data
        schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site,
            feedstock_data=[manure_feedstock],
        )
        factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        return schema, _EnrichedCalculationInput(schema, factors)

    return _build


def _credits(enriched):
    """Return the two credits in gCO2eq/MJ."""
    calculator = EccrEccsCalculator()
    return (
        calculator.calculate_eccr(enriched)["coefficient_gco2eq_per_mj"],
        calculator.calculate_eccs(enriched)["coefficient_gco2eq_per_mj"],
    )


def _expected_credit(enriched, tonnes):
    """Credit of a tonnage over the injected energy, in gCO2eq/MJ."""
    energy_mj = (
        enriched.site_data.biomethane_injected_volume_m3
        * DEFAULT_CONSTANTS.physical.biomethane_lower_heating_value_mj_per_m3
    )
    return -tonnes * 1e6 / energy_mj


def _slip(enriched):
    """Slip emission in kgCO2eq."""
    return EpCalculator()._calculate_biogas_upgrading(enriched, DEFAULT_CONSTANTS)


def test_no_co2_unit_gives_no_credit_and_the_whole_slip(build_input):
    _, enriched = build_input()
    injected_m3 = enriched.site_data.biomethane_injected_volume_m3
    ch4_kg = DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(injected_m3 * 0.005)
    assert _credits(enriched) == (0.0, 0.0)
    assert _slip(enriched) == pytest.approx(DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_kg))


def test_a_unit_with_nothing_entered_counts_the_whole_slip_and_no_credit(build_input):
    """The unit alone proves nothing: defaults are 0 % recovered, no tonnage."""
    _, without = build_input()
    _, enriched = build_input({})
    assert _credits(enriched) == (0.0, 0.0)
    assert _slip(enriched) == _slip(without)


@pytest.mark.parametrize("recovered, emitted_share", [(80.0, 0.2), (50.0, 0.5), (100.0, 0.0)])
def test_only_the_unrecovered_offgas_ch4_is_emitted(build_input, recovered, emitted_share):
    _, without = build_input()
    _, enriched = build_input({"offgas_ch4_recovery_percent": recovered})
    assert _slip(enriched) == pytest.approx(_slip(without) * emitted_share)


def test_the_recovery_applies_to_the_default_slip_too(build_input):
    _, without = build_input(slip_method="default")
    _, enriched = build_input({"offgas_ch4_recovery_percent": 80.0}, slip_method="default")
    assert _slip(without) > 0
    assert _slip(enriched) == pytest.approx(_slip(without) * 0.2)


def test_offgas_oxidation_always_cancels_the_slip(build_input):
    _, enriched = build_input({"offgas_ch4_recovery_percent": 0.0}, off_gas_abatement=True)
    assert _slip(enriched) == 0.0


@pytest.mark.parametrize(
    "replacement, storage, eccr_tonnes, eccs_tonnes",
    [(80.0, 20.0, 120.0, 30.0), (60.0, 0.0, 90.0, 0.0), (0.0, 0.0, 0.0, 0.0)],
)
def test_the_exported_tonnage_is_credited_by_destination(
    build_input, replacement, storage, eccr_tonnes, eccs_tonnes
):
    """150 t exported; what goes to another use earns nothing."""
    _, enriched = build_input({
        "exported_tonnes": 150.0,
        "replacement_rate_percent": replacement,
        "storage_rate_percent": storage,
    })
    eccr, eccs = _credits(enriched)
    assert eccr == pytest.approx(_expected_credit(enriched, eccr_tonnes))
    assert eccs == pytest.approx(_expected_credit(enriched, eccs_tonnes))


def test_the_default_destination_is_fossil_co2_replacement(build_input):
    _, enriched = build_input({"exported_tonnes": 150.0})
    eccr, eccs = _credits(enriched)
    assert eccr == pytest.approx(_expected_credit(enriched, 150.0))
    assert eccs == 0.0


def test_shares_above_one_hundred_percent_are_refused():
    with pytest.raises(ValidationError):
        CO2CaptureData(replacement_rate_percent=80.0, storage_rate_percent=20.1)
    CO2CaptureData(replacement_rate_percent=33.3, storage_rate_percent=66.7)


def test_a_co2_unit_no_longer_excuses_a_missing_slip_method(build_input):
    with pytest.raises(ValidationError, match="ch4_slip_method"):
        build_input({}, slip_method=None)


def test_the_credits_lower_the_total(build_input):
    without, _ = build_input({"offgas_ch4_recovery_percent": 80.0})
    with_export, enriched = build_input(
        {"offgas_ch4_recovery_percent": 80.0, "exported_tonnes": 150.0}
    )
    calculator = GHGECalculator(db_session=None)
    gain = (
        calculator.calculate(with_export).red_coefficients.total_gco2eq_per_mj
        - calculator.calculate(without).red_coefficients.total_gco2eq_per_mj
    )
    assert gain == pytest.approx(_expected_credit(enriched, 150.0))
