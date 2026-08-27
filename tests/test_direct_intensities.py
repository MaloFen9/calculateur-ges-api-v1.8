"""
Tests of the directly supplied Etd, El and Esca, and of the per-tonne ITK.

Everything here exercises inputs the developer path never produces. The
contract of the extension is that it is ADDITIVE: `test_golden_phases.py` pins
what the four phases compute when none of these fields is set, and this file
pins what they compute when they are.

The most important test of the file is
`test_per_tonne_dm_itk_equals_the_per_hectare_form`: it is the executable proof
that expressing an itinerary per tonne of dry matter is a change of unit, not a
change of method.
"""

import pytest
from pydantic import ValidationError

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

REL_TOL = 1e-9


def _methodology() -> CalculationMethodologyReference:
    """
    Build the methodology reference used by every scenario here.

    Returns:
        CalculationMethodologyReference on AR6_100 / RED_III
    """
    return CalculationMethodologyReference(
        gwp_method="AR6_100", regulatory_framework="RED_III"
    )


def _site_data() -> SiteData:
    """
    Build a minimal, valid site.

    Returns:
        SiteData injecting less than the theoretical potential of the mixes
        below, so the realised-versus-theoretical weighting is exercised
    """
    return SiteData(
        production_period_hours=744.0,
        biomethane_injected_volume_m3=120_000.0,
        electricity_consumption_kwh=18_000.0,
        biogas_self_consumption_boiler_m3=0.0,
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


def _biowaste(**overrides) -> FeedstockData:
    """
    Build a non-crop feedstock.

    Args:
        **overrides: Field values to replace

    Returns:
        FeedstockData for a biowaste
    """
    base = dict(
        feedstock_name="Biodéchets",
        category_code="URWO009",
        is_crop=False,
        is_manure=False,
        quantity_tons=100.0,
        transport_distance_km=0.0,
        dry_matter_fraction=0.28,
        organic_matter_fraction=0.90,
        methane_potential_m3_per_tom=420.0,
        biogas_methane_content_percent=55.0,
        nitrogen_content_kgN_per_tfm=3.0,
    )
    base.update(overrides)
    return FeedstockData(**base)


def _enrich(schema: CalculationInputSchema):
    """
    Wrap a schema so a phase can be called in isolation.

    Args:
        schema: Calculator input

    Returns:
        The enriched input the phases expect
    """
    return _EnrichedCalculationInput(
        schema,
        EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[]),
    )


def _run(calculator, feedstocks):
    """
    Run one phase over a list of feedstocks.

    Args:
        calculator: Phase calculator instance
        feedstocks: Feedstock list of the scenario

    Returns:
        The phase result dict
    """
    schema = CalculationInputSchema(
        methodology=_methodology(), site_data=_site_data(), feedstock_data=feedstocks
    )
    return calculator.calculate(_enrich(schema), constants=DEFAULT_CONSTANTS)


# =============================================================================
# (b) DIRECTLY SUPPLIED Etd
# =============================================================================


def test_direct_etd_is_intensity_times_tonnage():
    """5 kgCO2eq/tFM on 100 t is exactly 500 kgCO2eq, with no truck model."""
    result = _run(
        EtdCalculator(),
        [_biowaste(transport_intensity_kgco2eq_per_tfm=5.0)],
    )
    assert result["total_kgco2eq"] == pytest.approx(500.0, rel=REL_TOL)
    assert result["by_feedstock"][0]["etd_source"] == "direct_intensity"


def test_absent_direct_etd_still_uses_the_distance_model():
    """The default path is untouched and says which model it used."""
    result = _run(EtdCalculator(), [_biowaste(transport_distance_km=42.0)])
    assert result["total_kgco2eq"] > 0
    assert result["by_feedstock"][0]["etd_source"] == "distance_model"


def test_a_direct_etd_of_zero_is_a_declared_zero_not_an_absence():
    """
    Zero is a value: a trader declaring no transport emission gets zero.

    Written because ``if intensity:`` instead of ``if intensity is not None:``
    would silently fall back on the truck model here.
    """
    result = _run(
        EtdCalculator(),
        [_biowaste(transport_distance_km=0.0, transport_intensity_kgco2eq_per_tfm=0.0)],
    )
    assert result["total_kgco2eq"] == 0.0
    assert result["by_feedstock"][0]["etd_source"] == "direct_intensity"


def test_direct_etd_and_a_distance_are_mutually_exclusive():
    """
    The rolling-window rule becomes a structural invariant.

    The mass balance decides once, per feedstock, whether the Etd comes from a
    trader or from a distance. Supplying both would leave the engine to pick.
    """
    with pytest.raises(ValidationError, match="mutuellement exclusifs"):
        _biowaste(transport_distance_km=42.0, transport_intensity_kgco2eq_per_tfm=5.0)


def test_a_negative_direct_etd_is_refused():
    """Transport cannot be a credit."""
    with pytest.raises(ValidationError):
        _biowaste(transport_intensity_kgco2eq_per_tfm=-1.0)


# =============================================================================
# (c) DIRECTLY SUPPLIED El
# =============================================================================


def test_direct_el_is_intensity_times_tonnage():
    """1.25 kgCO2eq/tFM on 100 t is 125 kgCO2eq."""
    result = _run(
        ElCalculator(),
        [_biowaste(land_use_change_intensity_kgco2eq_per_tfm=1.25)],
    )
    assert result["total_kgco2eq"] == pytest.approx(125.0, rel=REL_TOL)
    assert result["by_feedstock"][0]["el_source"] == "direct_intensity"


def test_a_non_crop_can_now_carry_an_el():
    """
    Impossible before: El read a crop attribute and nothing else.

    A biowaste sourced from a converted grassland could not carry any land use
    change at all.
    """
    without = _run(ElCalculator(), [_biowaste()])
    with_intensity = _run(
        ElCalculator(), [_biowaste(land_use_change_intensity_kgco2eq_per_tfm=2.0)]
    )
    assert without["total_kgco2eq"] == 0.0
    assert with_intensity["total_kgco2eq"] == pytest.approx(200.0, rel=REL_TOL)


def test_direct_el_and_a_converted_area_are_mutually_exclusive():
    """
    An amortised intensity and an absolute area are two answers to one question.

    The area is a STOCK: charging it to every month multiplies it over the year.
    """
    with pytest.raises(ValidationError, match="mutuellement exclusifs"):
        FeedstockData(
            feedstock_name="CIVE",
            category_code="CROP",
            is_crop=True,
            is_manure=False,
            quantity_tons=100.0,
            transport_distance_km=0.0,
            dry_matter_fraction=0.28,
            organic_matter_fraction=0.93,
            methane_potential_m3_per_tom=320.0,
            biogas_methane_content_percent=53.5,
            nitrogen_content_kgN_per_tfm=3.1,
            land_use_change_intensity_kgco2eq_per_tfm=2.0,
            crop_attributes=CropAttributes(
                crop_type="rye",
                crop_yield_tdm_per_ha=5.4,
                converted_grassland_area_ha=2.5,
            ),
        )


# =============================================================================
# (d) DIRECTLY SUPPLIED Esca, AND THE SIGN CONVENTION
# =============================================================================


def test_a_non_crop_can_now_carry_an_esca_credit():
    """
    Impossible before: Esca read a crop attribute or the manure flag.

    A biowaste with a contractual soil carbon credit scored exactly zero.
    """
    result = _run(
        EscaCalculator(), [_biowaste(soil_carbon_intensity_kgco2eq_per_tfm=-2.3)]
    )
    assert result["total_kgco2eq"] == pytest.approx(-230.0, rel=REL_TOL)
    assert result["by_feedstock"][0]["crop_carbon_credit_kgco2eq"] == pytest.approx(
        -230.0, rel=REL_TOL
    )


def test_the_sign_of_a_direct_esca_is_never_coerced():
    """
    Decision D-2, on the new branch.

    A declared soil carbon LOSS is an emission and must raise the score; the
    removed flip used to turn it into a credit of the same magnitude.
    """
    loss = _run(
        EscaCalculator(), [_biowaste(soil_carbon_intensity_kgco2eq_per_tfm=+2.3)]
    )
    storage = _run(
        EscaCalculator(), [_biowaste(soil_carbon_intensity_kgco2eq_per_tfm=-2.3)]
    )
    assert loss["total_kgco2eq"] == pytest.approx(+230.0, rel=REL_TOL)
    assert storage["total_kgco2eq"] == pytest.approx(-230.0, rel=REL_TOL)
    assert loss["by_feedstock"][0]["esca_coefficient_gco2eq_per_mj"] > 0
    assert storage["by_feedstock"][0]["esca_coefficient_gco2eq_per_mj"] < 0


def test_the_effluent_credit_is_still_added_on_top():
    """
    A manure carrying a supplied Esca gets both terms.

    The effluent credit is a computed quantity, not a user input, and is not
    affected by the sign passthrough.
    """
    manure = _biowaste(
        is_manure=True,
        soil_carbon_intensity_kgco2eq_per_tfm=-1.0,
    )
    result = _run(EscaCalculator(), [manure])
    detail = result["by_feedstock"][0]
    assert detail["crop_carbon_credit_kgco2eq"] == pytest.approx(-100.0, rel=REL_TOL)
    assert detail["effluent_carbon_credit_kgco2eq"] < 0
    assert result["total_kgco2eq"] == pytest.approx(
        detail["crop_carbon_credit_kgco2eq"] + detail["effluent_carbon_credit_kgco2eq"],
        rel=REL_TOL,
    )


def test_direct_esca_and_the_crop_field_are_mutually_exclusive():
    """One source of soil carbon per feedstock, decided upstream."""
    with pytest.raises(ValidationError, match="mutuellement exclusifs"):
        FeedstockData(
            feedstock_name="Maïs",
            category_code="CROP",
            is_crop=True,
            is_manure=False,
            quantity_tons=100.0,
            transport_distance_km=0.0,
            dry_matter_fraction=0.35,
            organic_matter_fraction=0.95,
            methane_potential_m3_per_tom=350.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=4.5,
            soil_carbon_intensity_kgco2eq_per_tfm=-2.0,
            crop_attributes=CropAttributes(
                crop_type="maize",
                crop_yield_tdm_per_ha=13.7,
                soil_carbon_delta_kgco2eq_per_tfm=-4.25,
            ),
        )


# =============================================================================
# (e) ITK PER TONNE OF DRY MATTER
# =============================================================================


def _maize_per_hectare() -> FeedstockData:
    """
    Build a maize carrying a complete per-hectare itinerary.

    Returns:
        FeedstockData with every Eec contributor populated
    """
    return FeedstockData(
        feedstock_name="Maïs ensilage",
        category_code="CROP_MAIZE",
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
            itk_basis="per_hectare",
            crop_yield_tdm_per_ha=7.2,
            seeds=SeedsInput(quantity=36.0, unit="kg_per_ha"),
            chemical_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="ammonium_nitrate", amount_kgN_per_ha=142.0
                )
            ],
            organic_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="digestate_or_composting",
                    amount_kgN_per_ha=63.5,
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
                )
            ],
        ),
    )


def test_per_tonne_dm_itk_equals_the_per_hectare_form():
    """
    THE test of this file: a change of unit, not a change of method.

    Same itinerary, expressed twice. Per hectare with a 7.2 tDM/ha yield, and
    per tonne of dry matter with every amount divided by 7.2 and no yield at
    all. The Eec must be the same to 1e-9 relative, contributor by contributor
    and in total, including the field N2O term.
    """
    reference = _maize_per_hectare()
    observed_yield = reference.crop_attributes.crop_yield_tdm_per_ha

    def per_tdm(value_per_ha: float) -> float:
        """Restate a per-hectare amount per tonne of dry matter."""
        return value_per_ha / observed_yield

    attributes = reference.crop_attributes
    rescaled = attributes.model_copy(
        update={
            "itk_basis": "per_tonne_dm",
            "crop_yield_tdm_per_ha": None,
            "seeds": attributes.seeds.model_copy(
                update={"quantity": per_tdm(attributes.seeds.quantity)}
            ),
            "chemical_n_fertilizers": [
                f.model_copy(update={"amount_kgN_per_ha": per_tdm(f.amount_kgN_per_ha)})
                for f in attributes.chemical_n_fertilizers
            ],
            "organic_n_fertilizers": [
                f.model_copy(update={"amount_kgN_per_ha": per_tdm(f.amount_kgN_per_ha)})
                for f in attributes.organic_n_fertilizers
            ],
            "other_fertilizers": [
                f.model_copy(update={"amount_kgN_per_ha": per_tdm(f.amount_kgN_per_ha)})
                for f in attributes.other_fertilizers
            ],
            "plant_protection_products": [
                p.model_copy(update={"amount_kg_per_ha": per_tdm(p.amount_kg_per_ha)})
                for p in attributes.plant_protection_products
            ],
            "energy_consumptions": [
                e.model_copy(update={"amount_per_ha": per_tdm(e.amount_per_ha)})
                for e in attributes.energy_consumptions
            ],
        }
    )
    rewritten = reference.model_copy(update={"crop_attributes": rescaled})

    calculator = EecCalculator()
    expected = _run(calculator, [reference])
    actual = _run(calculator, [rewritten])

    assert actual["total_kgco2eq"] == pytest.approx(
        expected["total_kgco2eq"], rel=REL_TOL
    )
    assert actual["by_feedstock"][0]["eec_coefficient_gco2eq_per_mj"] == pytest.approx(
        expected["by_feedstock"][0]["eec_coefficient_gco2eq_per_mj"], rel=REL_TOL
    )
    assert expected["total_kgco2eq"] > 0  # guards against comparing two zeros


def test_the_yield_of_one_trick_gives_the_same_number_as_the_explicit_basis():
    """
    The rejected alternative produces the identical float. It is rejected on
    auditability, not on arithmetic.

    Declaring ``crop_yield_tdm_per_ha = 1.0`` with per-tonne amounts divides by
    ``1.0 / dm``, which is exactly what ``itk_basis="per_tonne_dm"`` does. The
    explicit basis is chosen because a snapshot showing a maize silage yielding
    1.0 tDM/ha reads, to a certifier, as a data entry error.
    """
    reference = _maize_per_hectare()
    observed_yield = reference.crop_attributes.crop_yield_tdm_per_ha
    attributes = reference.crop_attributes

    def rescale(update_extra):
        """Rescale every ITK amount per tonne of dry matter."""
        updates = {
            "seeds": attributes.seeds.model_copy(
                update={"quantity": attributes.seeds.quantity / observed_yield}
            ),
            "chemical_n_fertilizers": [
                f.model_copy(
                    update={"amount_kgN_per_ha": f.amount_kgN_per_ha / observed_yield}
                )
                for f in attributes.chemical_n_fertilizers
            ],
            "organic_n_fertilizers": [
                f.model_copy(
                    update={"amount_kgN_per_ha": f.amount_kgN_per_ha / observed_yield}
                )
                for f in attributes.organic_n_fertilizers
            ],
            "other_fertilizers": [
                f.model_copy(
                    update={"amount_kgN_per_ha": f.amount_kgN_per_ha / observed_yield}
                )
                for f in attributes.other_fertilizers
            ],
            "plant_protection_products": [
                p.model_copy(
                    update={"amount_kg_per_ha": p.amount_kg_per_ha / observed_yield}
                )
                for p in attributes.plant_protection_products
            ],
            "energy_consumptions": [
                e.model_copy(update={"amount_per_ha": e.amount_per_ha / observed_yield})
                for e in attributes.energy_consumptions
            ],
        }
        updates.update(update_extra)
        return reference.model_copy(
            update={"crop_attributes": attributes.model_copy(update=updates)}
        )

    yield_of_one = rescale({"itk_basis": "per_hectare", "crop_yield_tdm_per_ha": 1.0})
    explicit = rescale({"itk_basis": "per_tonne_dm", "crop_yield_tdm_per_ha": None})

    calculator = EecCalculator()
    assert _run(calculator, [yield_of_one])["total_kgco2eq"] == pytest.approx(
        _run(calculator, [explicit])["total_kgco2eq"], rel=1e-12
    )


def test_per_tonne_dm_refuses_a_yield():
    """Supplying a yield under this basis would apply it twice."""
    with pytest.raises(ValidationError, match="crop_yield_tdm_per_ha"):
        CropAttributes(
            crop_type="maize", itk_basis="per_tonne_dm", crop_yield_tdm_per_ha=7.2
        )


def test_per_hectare_still_requires_a_yield():
    """
    Making the yield optional must not relax the default basis.

    The developer path relies on the schema refusing a crop whose ITK has no
    yield; the error message keeps naming the field.
    """
    with pytest.raises(ValidationError, match="crop_yield_tdm_per_ha"):
        CropAttributes(crop_type="maize")


def test_the_default_basis_is_per_hectare():
    """An ITK that says nothing is a per-hectare ITK, as before."""
    attributes = CropAttributes(crop_type="maize", crop_yield_tdm_per_ha=7.2)
    assert attributes.itk_basis == "per_hectare"


# =============================================================================
# (f) AGRICULTURAL FEEDSTOCK WITH NO VALIDATED CULTIVATION COUPLE
# =============================================================================


def test_a_crop_without_itk_is_accepted_when_a_default_eec_is_supplied():
    """
    The RED III fallback path, which the schema used to make unreachable.

    ``is_crop`` stays True -- it drives the PoS labels and the low ILUC risk
    flag -- and the tabulated default Eec, restated per tonne, travels in
    ``upstream_emission_intensity_kgco2eq_per_tfm``.
    """
    crop = FeedstockData(
        feedstock_name="Maïs sans couple",
        category_code="CROP_MAIZE",
        is_crop=True,
        is_manure=False,
        quantity_tons=40.0,
        transport_distance_km=12.0,
        dry_matter_fraction=0.301,
        organic_matter_fraction=0.948,
        methane_potential_m3_per_tom=320.0,
        biogas_methane_content_percent=53.0,
        nitrogen_content_kgN_per_tfm=4.0,
        upstream_emission_intensity_kgco2eq_per_tfm=54.918,
        crop_attributes=None,
    )
    assert crop.is_crop
    assert crop.crop_attributes is None

    result = _run(EecCalculator(), [crop])
    assert result["total_kgco2eq"] == pytest.approx(54.918 * 40.0, rel=REL_TOL)
    assert result["by_feedstock"][0]["calculation_method"] == "direct_value"


def test_a_crop_without_itk_and_without_a_default_is_still_refused():
    """
    The relaxation is conditional, not a hole.

    A crop with neither an itinerary nor a tabulated default has no Eec at all,
    and would silently score zero.
    """
    with pytest.raises(ValidationError, match="crop_attributes"):
        FeedstockData(
            feedstock_name="Maïs sans rien",
            category_code="CROP_MAIZE",
            is_crop=True,
            is_manure=False,
            quantity_tons=40.0,
            transport_distance_km=12.0,
            dry_matter_fraction=0.301,
            organic_matter_fraction=0.948,
            methane_potential_m3_per_tom=320.0,
            biogas_methane_content_percent=53.0,
            nitrogen_content_kgN_per_tfm=4.0,
        )


def test_a_non_crop_with_crop_attributes_is_still_refused():
    """The other half of the invariant is unchanged."""
    with pytest.raises(ValidationError, match="crop_attributes"):
        _biowaste(
            crop_attributes=CropAttributes(
                crop_type="maize", crop_yield_tdm_per_ha=7.2
            )
        )


# =============================================================================
# (g) STRICT BOUNDS
# =============================================================================


def test_a_zero_tonnage_line_is_refused_by_the_schema():
    """
    A month with nothing received is not a zero line, it is no line.

    Pinned so the operator bridge keeps filtering upstream instead of relying
    on the engine to tolerate it.
    """
    with pytest.raises(ValidationError, match="quantity_tons"):
        _biowaste(quantity_tons=0.0)


def test_a_month_without_injection_is_refused_by_the_schema():
    """The gCO2eq/MJ denominator cannot be zero."""
    with pytest.raises(ValidationError, match="biomethane_injected_volume_m3"):
        _site_data().model_copy(
            update={"biomethane_injected_volume_m3": 0.0}
        ).model_validate(
            {
                **_site_data().model_dump(),
                "biomethane_injected_volume_m3": 0.0,
            }
        )
