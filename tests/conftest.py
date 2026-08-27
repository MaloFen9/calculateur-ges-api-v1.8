"""
Fixtures communes pour tous les tests
"""
import pytest

# MUST come first: backend/app and backend/calculateur/app are two namespace
# package roots sharing the name `app`. When the suite runs from backend/
# (pytest.ini sets pythonpath = .), only backend/app is importable until
# calculator_loader extends app.__path__ with the calculator directories.
# Without this import, `app.engine` and `app.schemas.calculation_input` below
# raise ModuleNotFoundError.
import app.calculator_loader  # noqa: F401

from app.schemas.calculation_input import (
    CalculationInputSchema,
    CalculationMethodologyReference,
    SiteData,
    FeedstockData,
    CropAttributes,
    FertilizerInput,
    SeedsInput,
    PhytosanitaryProductInput,
    EnergyConsumptionInput,
    BiogasProcessingData,
    DigestateStorageData,
    BiogasUpgradingData,
    CO2CaptureData,
    EmissionFactorsInput,
)
from app.engine.ghg_calculator import _EnrichedCalculationInput


@pytest.fixture
def default_methodology():
    """Méthodologie par défaut pour les tests"""
    return CalculationMethodologyReference(
        gwp_method="AR6_100",
        emission_factors_version="neometh_1.8",
        regulatory_framework="RED_III",
        country_code="FR"
    )


@pytest.fixture
def minimal_site_data():
    """Données de site minimales pour les tests"""
    return SiteData(
        production_period_hours=8760.0,  # 1 an
        biomethane_injected_volume_m3=1000000.0,  # 1 million m³/an
        electricity_consumption_kwh=0.0,
        natural_gas_consumption_mj=0.0,
        wood_chips_consumption_mj=0.0,
        biogas_self_consumption_boiler_m3=0.0,
        biogas_self_consumption_chp_m3=0.0,
        biogas_flared_volume_m3=0.0,
        biogas_processing=BiogasProcessingData(
            biogas_leaks_method="default",
            biogas_leaks_scenario_code="best_practice_ademe_fr"
        ),
        digestate_storage=DigestateStorageData(
            hydraulic_retention_time_days=30.0,
            post_digester_present=False,
            ch4_emission_method="default",
            digestate_quantity_method="estimated",
            digestate_separated=False,
            liquid_storage_type_code="open_without_crust",
            liquid_storage_below_20c=False
        ),
        biogas_upgrading=BiogasUpgradingData(
            upgrading_technology_code="membrane_separation",
            off_gas_abatement=False,
            co2_capture=False,
            ch4_slip_method="default"
        ),
        co2_capture_enabled=False,
        co2_capture_data=None
    )


@pytest.fixture
def crop_feedstock():
    """Intrant de type culture (maïs) pour les tests"""
    return FeedstockData(
        feedstock_name="Maïs ensilage",
        category_code="CROP001",
        is_crop=True,
        is_manure=False,
        quantity_tons=5000.0,
        transport_distance_km=15.0,
        dry_matter_fraction=0.35,
        organic_matter_fraction=0.95,
        methane_potential_m3_per_tom=350.0,
        biogas_methane_content_percent=55.0,
        nitrogen_content_kgN_per_tfm=4.5,
        crop_attributes=CropAttributes(
            crop_type="maize",
            crop_yield_tdm_per_ha=12.0,
            seeds=SeedsInput(
                quantity=36.0,
                unit="kg_per_ha"
            ),
            chemical_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="ammonium_nitrate",
                    amount_kgN_per_ha=150.0
                )
            ],
            organic_n_fertilizers=[],
            other_fertilizers=[],
            plant_protection_products=[],
            energy_consumptions=[
                EnergyConsumptionInput(
                    energy_type_code="diesel",
                    amount_per_ha=120.0,
                    emission_factor_value=3.14,
                    emission_factor_unit="kgCO2eq/L",
                ),
                EnergyConsumptionInput(
                    energy_type_code="electricity",
                    amount_per_ha=50.0,
                    emission_factor_value=0.074,
                    emission_factor_unit="kgCO2eq/kWh",
                ),
            ]
        )
    )


@pytest.fixture
def manure_feedstock():
    """Intrant de type manure (fumier bovin) pour les tests"""
    return FeedstockData(
        feedstock_name="Fumier de bovin",
        category_code="MANURE001",
        is_crop=False,
        is_manure=True,
        quantity_tons=3000.0,
        transport_distance_km=5.0,
        dry_matter_fraction=0.25,
        organic_matter_fraction=0.80,
        methane_potential_m3_per_tom=280.0,
        biogas_methane_content_percent=60.0,
        nitrogen_content_kgN_per_tfm=6.0,
        crop_attributes=None,
        upstream_emission_intensity_kgco2eq_per_tfm=0.0
    )


@pytest.fixture
def waste_feedstock():
    """Intrant de type déchet pour les tests"""
    return FeedstockData(
        feedstock_name="Bio-déchets municipaux",
        category_code="WASTE001",
        is_crop=False,
        is_manure=False,
        quantity_tons=2000.0,
        transport_distance_km=25.0,
        dry_matter_fraction=0.30,
        organic_matter_fraction=0.85,
        methane_potential_m3_per_tom=400.0,
        biogas_methane_content_percent=58.0,
        nitrogen_content_kgN_per_tfm=3.5,
        crop_attributes=None,
        upstream_emission_intensity_kgco2eq_per_tfm=0.0
    )


@pytest.fixture
def minimal_input_schema(default_methodology, minimal_site_data, crop_feedstock):
    """Schéma d'entrée minimal pour les tests"""
    return CalculationInputSchema(
        methodology=default_methodology,
        site_data=minimal_site_data,
        feedstock_data=[crop_feedstock]
    )


@pytest.fixture
def empty_emission_factors():
    """Facteurs d'émission vides pour les tests (pas de DB)"""
    return EmissionFactorsInput(
        cultivation=[],
        energy=[],
        transport=[],
        site=[]
    )


@pytest.fixture
def enriched_input_schema(minimal_input_schema, empty_emission_factors):
    """Schéma d'entrée enrichi avec emission_factors (pour les calculateurs de phase)"""
    return _EnrichedCalculationInput(minimal_input_schema, empty_emission_factors)

