"""
Test calculatoire (Golden Test) - Schéma de référence
Test avec 3 intrants : 1 culture, 1 manure, 1 déchet
Production standard et caractéristiques de site classiques
"""
import json

import pytest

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
)
from app.engine.ghg_calculator import GHGECalculator


def create_golden_test_input() -> CalculationInputSchema:
    """
    Crée un schéma d'entrée de référence pour le golden test
    
    Caractéristiques :
    - 3 intrants : Maïs ensilage (culture), Fumier bovin (manure), Bio-déchets (déchet)
    - Production : 542 900 m³ CH₄/an
    - Site standard : épuration membrane, stockage digestat classique
    """
    
    # ===== MÉTHODOLOGIE =====
    methodology = CalculationMethodologyReference(
        gwp_method="AR6_100",  # AR6 par défaut
        emission_factors_version="neometh_1.8",
        regulatory_framework="RED_III",
        country_code="FR"
    )
    
    # ===== DONNÉES DU SITE =====
    site_data = SiteData(
        # Période de référence : 1 an
        production_period_hours=8760.0,
        
        # Production biométhane injecté : 542 900 m³ CH₄/an
        biomethane_injected_volume_m3=542900.0,
        
        # Consommations d'énergie du site
        electricity_consumption_kwh=50000.0,  # 50 MWh/an (consommation modérée)
        natural_gas_consumption_mj=0.0,  # Pas de gaz naturel
        wood_chips_consumption_mj=0.0,  # Pas de bois
        
        # Autoconsommation biogaz
        biogas_self_consumption_boiler_m3=50000.0,  # 50 000 m³ pour chaudière
        biogas_self_consumption_chp_m3=30000.0,  # 30 000 m³ pour cogénération
        biogas_flared_volume_m3=10000.0,  # 10 000 m³ brûlés (torchère)
        
        # Traitement biogaz (fuites)
        biogas_processing=BiogasProcessingData(
            biogas_leaks_method="default",
            biogas_leaks_scenario_code="best_practice_ademe_fr"  # Bonnes pratiques ADEME
        ),
        
        # Stockage digestat
        digestate_storage=DigestateStorageData(
            hydraulic_retention_time_days=30.0,  # 30 jours de rétention
            post_digester_present=False,  # Pas de post-digesteur
            ch4_emission_method="default",  # Méthode par défaut
            digestate_quantity_method="estimated",  # Quantité estimée
            digestate_separated=True,  # Avec séparation de phase
            raw_digestate_production_tons=8000.0,  # ~80% de la masse des intrants
            liquid_storage_type_code="open_with_crust",  # Stockage liquide avec croûte
            liquid_storage_below_20c=False,  # Température > 20°C
            solid_storage_type_code="solid_open_standard",  # Stockage solide ouvert standard
            solid_storage_below_20c=False
        ),
        
        # Épuration biogaz
        biogas_upgrading=BiogasUpgradingData(
            upgrading_technology_code="membrane_separation",  # Séparation membranaire
            off_gas_abatement=False,  # Pas d'abattement des offgas
            co2_capture=False,  # Pas de capture CO2
            ch4_slip_method="default"  # CH4 slip par défaut selon technologie
        ),
        
        # Pas de capture CO2
        co2_capture_enabled=False,
        co2_capture_data=None
    )
    
    # ===== INTRANT 1 : CULTURE (MAÏS ENSILAGE) =====
    maize_crop = FeedstockData(
        feedstock_name="Maïs ensilage",
        category_code="CROP_MAIZE",
        is_crop=True,
        is_manure=False,
        quantity_tons=5000.0,  # 5000 tFM/an
        transport_distance_km=15.0,  # 15 km (transport local)
        
        # Propriétés physico-chimiques
        dry_matter_fraction=0.35,  # 35% MS
        organic_matter_fraction=0.95,  # 95% MO
        methane_potential_m3_per_tom=350.0,  # 350 m³ CH₄/tOM
        biogas_methane_content_percent=55.0,  # 55% CH₄ dans le biogaz
        nitrogen_content_kgN_per_tfm=4.5,  # 4.5 kg N/tFM
        
        # Attributs de culture
        crop_attributes=CropAttributes(
            crop_type="maize",
            crop_yield_tdm_per_ha=12.0,  # 12 tMS/ha (rendement standard)
            
            # Semences (utilise valeurs par défaut si None)
            seeds=SeedsInput(
                quantity=36.0,
                unit="kg_per_ha"  # 36 kg/ha de semences
            ),
            
            # Fertilisants azotés chimiques
            chemical_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="ammonium_nitrate",
                    amount_kgN_per_ha=150.0  # 150 kg N/ha
                ),
                FertilizerInput(
                    fertilizer_type_code="urea",
                    amount_kgN_per_ha=50.0  # 50 kg N/ha
                )
            ],
            
            # Fertilisants azotés organiques
            organic_n_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="digestate_or_composting",
                    amount_kgN_per_ha=30.0  # 30 kg N/ha (digestat)
                )
            ],
            
            # Autres fertilisants
            other_fertilizers=[
                FertilizerInput(
                    fertilizer_type_code="triple_superphosphate",
                    amount_kgN_per_ha=80.0  # 80 kg P₂O₅/ha
                ),
                FertilizerInput(
                    fertilizer_type_code="muriate_of_potash",
                    amount_kgN_per_ha=100.0  # 100 kg K₂O/ha
                )
            ],
            
            # Produits phytosanitaires
            plant_protection_products=[
                PhytosanitaryProductInput(
                    amount_kg_per_ha=2.5,  # 2.5 kg/ha
                    emission_factor_value=11.691,  # Glyphosate (kgCO2eq/kg)
                    emission_factor_unit="kgCO2eq/kg"
                )
            ],
            
            # Energy consumptions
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
            ],

            # No carbon storage and no grassland conversion
            soil_carbon_delta_kgco2eq_per_tfm=None,
            converted_grassland_area_ha=None
        )
    )
    
    # ===== INTRANT 2 : MANURE (FUMIER DE BOVIN) =====
    cattle_manure = FeedstockData(
        feedstock_name="Fumier de bovin",
        category_code="MANURE_CATTLE",
        is_crop=False,
        is_manure=True,
        quantity_tons=3000.0,  # 3000 tFM/an
        transport_distance_km=5.0,  # 5 km (transport très court, proche exploitation)
        
        # Propriétés physico-chimiques
        dry_matter_fraction=0.25,  # 25% MS
        organic_matter_fraction=0.80,  # 80% MO
        methane_potential_m3_per_tom=280.0,  # 280 m³ CH₄/tOM
        biogas_methane_content_percent=60.0,  # 60% CH₄ dans le biogaz
        nitrogen_content_kgN_per_tfm=6.0,  # 6 kg N/tFM
        
        # Pas de crop_attributes pour un manure
        crop_attributes=None,
        upstream_emission_intensity_kgco2eq_per_tfm=0.0  # Déchet, émissions amont = 0
    )
    
    # ===== INTRANT 3 : DÉCHET (BIO-DÉCHETS MUNICIPAUX) =====
    organic_waste = FeedstockData(
        feedstock_name="Bio-déchets municipaux",
        category_code="WASTE_ORGANIC",
        is_crop=False,
        is_manure=False,
        quantity_tons=2000.0,  # 2000 tFM/an
        transport_distance_km=25.0,  # 25 km (transport depuis collecte)
        
        # Propriétés physico-chimiques
        dry_matter_fraction=0.30,  # 30% MS
        organic_matter_fraction=0.85,  # 85% MO
        methane_potential_m3_per_tom=400.0,  # 400 m³ CH₄/tOM (bon potentiel)
        biogas_methane_content_percent=58.0,  # 58% CH₄ dans le biogaz
        nitrogen_content_kgN_per_tfm=3.5,  # 3.5 kg N/tFM
        
        # Pas de crop_attributes pour un déchet
        crop_attributes=None,
        upstream_emission_intensity_kgco2eq_per_tfm=0.0  # Déchet, émissions amont = 0
    )
    
    # ===== CRÉATION DU SCHÉMA COMPLET =====
    input_schema = CalculationInputSchema(
        methodology=methodology,
        site_data=site_data,
        feedstock_data=[maize_crop, cattle_manure, organic_waste]
    )
    
    return input_schema


# ===========================================================================
# GOLDEN REFERENCE VALUES
#
# Recorded from the engine itself when this module was turned into a real test
# suite. Until then the module carried a SyntaxError (a comma was missing after
# the `energy_consumptions=[...]` argument), so it had never executed and no
# expected value had ever been committed - which also silently disabled
# test_golden_with_schema_constants.py and test_sensitivity_analysis.py, both of
# which import create_golden_test_input() from here.
#
# These numbers are therefore a snapshot of current engine behaviour, not a
# hand-computed reference. Any change to them is a change of the GES result for
# an unchanged input: it must be intentional, justified and reviewed. Never
# "repair" a failing assertion by editing the expected value.
#
# NEO-DEM-102: the scenario records a separation beside the default CH4 method,
# which the engine now ignores. Only the N2O of the digestate storage moved
# (8.528 -> 6.726 gCO2eq/MJ), to the very figures the previous engine gave for
# the same input with `digestate_separated=False`.
# ===========================================================================

# Relative tolerance: the engine is pure float arithmetic with no I/O, so the
# result is bit-stable on a given platform; 1e-9 only absorbs libm differences.
REL_TOL = 1e-9

GOLDEN_RED_COEFFICIENTS = {
    "eec_gco2eq_per_mj": 18.270475488899706,
    "etd_gco2eq_per_mj": 0.6199016196021726,
    "ep_gco2eq_per_mj": 32.59459308694701,
    "el_gco2eq_per_mj": 0.0,
    "esca_gco2eq_per_mj": -23.814644448093407,
    "etd_downstream_gco2eq_per_mj": 0.0,
    "eu_gco2eq_per_mj": 0.0,
    "eccr_gco2eq_per_mj": 0.0,
    "eccs_gco2eq_per_mj": 0.0,
    "total_gco2eq_per_mj": 27.670325747355477,
}

GOLDEN_PROCESS_DETAIL = {
    "electricity_consumption_from_grid": 0.19037015160667262,
    "heat_consumption_from_external_sources": 0.0,
    "biogas_processing": 1.6229413407821234,
    "biogas_selfconsumption": 0.3171335736832398,
    "digestate_storage_methane": 19.680458900734944,
    "digestate_storage_n2o": 6.726335768184722,
    "biogas_upgrading": 4.0573533519553076,
    "total": 32.59459308694701,
}

# One entry per feedstock, in input order: maize (crop), cattle manure, waste.
GOLDEN_FEEDSTOCK_COEFFICIENTS = [
    {
        "sn": 0.6100117939981653,
        "e_ec_n": 29.951020076432584,
        "e_td_feedstock_n": 0.5443995618211039,
        "e_l_n": 0.0,
        "e_sca_n": 0.0,
    },
    {
        "sn": 0.1761237059363124,
        "e_ec_n": 0.0,
        "e_td_feedstock_n": 0.3771101131364939,
        "e_l_n": 0.0,
        "e_sca_n": -135.21544031503035,
    },
    {
        "sn": 0.21386450006552224,
        "e_ec_n": 0.0,
        "e_td_feedstock_n": 1.0352042321393948,
        "e_l_n": 0.0,
        "e_sca_n": 0.0,
    },
]

GOLDEN_RESULT_GCO2EQ_PER_MJ = 27.670325747355474
GOLDEN_TOTAL_EMISSIONS_KGCO2EQ = 537795.4705669665
GOLDEN_GHG_REDUCTION_HEATING_PERCENT = 65.41209281580565
GOLDEN_TOTAL_BIOMETHANE_CAPACITY_M3 = 542900.0
GOLDEN_TOTAL_ENERGY_CAPACITY_MJ = 19435820.0


@pytest.fixture(scope="module")
def golden_result():
    """
    Run the golden scenario once for the whole module.

    Returns:
        CalculationOutputSchema produced by the engine without a DB session
    """
    calculator = GHGECalculator(db_session=None)
    return calculator.calculate(create_golden_test_input())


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


def test_golden_red_coefficients(golden_result):
    """Every RED III coefficient of the golden scenario is unchanged."""
    for name, expected in GOLDEN_RED_COEFFICIENTS.items():
        _assert_close(getattr(golden_result.red_coefficients, name), expected, name)


def test_golden_result_and_totals(golden_result):
    """Final score, absolute emissions and heat GHG saving are unchanged."""
    _assert_close(
        golden_result.result_gco2eq_per_mj,
        GOLDEN_RESULT_GCO2EQ_PER_MJ,
        "result_gco2eq_per_mj",
    )
    _assert_close(
        golden_result.total_emissions_kgco2eq,
        GOLDEN_TOTAL_EMISSIONS_KGCO2EQ,
        "total_emissions_kgco2eq",
    )
    _assert_close(
        golden_result.ghg_reduction_heating_percent,
        GOLDEN_GHG_REDUCTION_HEATING_PERCENT,
        "ghg_reduction_heating_percent",
    )


def test_golden_total_equals_sum_of_postes(golden_result):
    """The RED total is the algebraic sum of the nine coefficients."""
    coefficients = golden_result.red_coefficients
    expected_total = sum(
        getattr(coefficients, name)
        for name in GOLDEN_RED_COEFFICIENTS
        if name != "total_gco2eq_per_mj"
    )
    _assert_close(
        coefficients.total_gco2eq_per_mj, expected_total, "total_gco2eq_per_mj"
    )


def test_golden_process_detail(golden_result):
    """Each Ep sub-poste of the golden scenario is unchanged."""
    process_detail = golden_result.postes.process_detail
    for name, expected in GOLDEN_PROCESS_DETAIL.items():
        _assert_close(getattr(process_detail, name), expected, f"process_detail.{name}")


def test_golden_process_detail_sums_to_ep(golden_result):
    """The Ep total equals the sum of its sub-postes and the global Ep."""
    process_detail = golden_result.postes.process_detail
    expected_total = sum(
        value for name, value in GOLDEN_PROCESS_DETAIL.items() if name != "total"
    )
    _assert_close(process_detail.total, expected_total, "process_detail.total")
    _assert_close(
        golden_result.red_coefficients.ep_gco2eq_per_mj,
        process_detail.total,
        "ep_gco2eq_per_mj vs process_detail.total",
    )


def test_golden_feedstock_coefficients(golden_result):
    """Per-feedstock energy share and coefficients are unchanged."""
    actual = golden_result.red_coefficients.feedstock_coefficients
    assert len(actual) == len(GOLDEN_FEEDSTOCK_COEFFICIENTS)
    for index, (coefficients, expected) in enumerate(
        zip(actual, GOLDEN_FEEDSTOCK_COEFFICIENTS)
    ):
        for name, expected_value in expected.items():
            _assert_close(
                getattr(coefficients, name), expected_value, f"feedstock[{index}].{name}"
            )


def test_golden_feedstock_energy_shares_sum_to_one(golden_result):
    """The Sn energy shares of the three feedstocks add up to 1."""
    shares = [
        coefficients.sn
        for coefficients in golden_result.red_coefficients.feedstock_coefficients
    ]
    _assert_close(sum(shares), 1.0, "sum(sn)")


def test_golden_capacity_indicators(golden_result):
    """Biomethane and energy capacities of the golden scenario are unchanged."""
    indicators = golden_result.capacity_indicators
    _assert_close(
        indicators.total_biomethane_capacity_m3,
        GOLDEN_TOTAL_BIOMETHANE_CAPACITY_M3,
        "total_biomethane_capacity_m3",
    )
    _assert_close(
        indicators.total_energy_capacity_mj,
        GOLDEN_TOTAL_ENERGY_CAPACITY_MJ,
        "total_energy_capacity_mj",
    )


def test_golden_input_is_serializable():
    """The golden input round-trips through JSON, as the API contract requires."""
    input_data = create_golden_test_input()
    payload = json.dumps(input_data.model_dump(mode="json", exclude_none=True))
    reloaded = CalculationInputSchema.model_validate(json.loads(payload))
    assert len(reloaded.feedstock_data) == 3
    assert reloaded.site_data.biomethane_injected_volume_m3 == 542900.0


def run_golden_test():
    """
    Exécute le golden test et affiche les résultats détaillés
    """
    print("=" * 80)
    print("GOLDEN TEST - CALCULATEUR GES")
    print("=" * 80)
    
    # Créer l'entrée de test
    print("\n1. Création du schéma d'entrée...")
    input_data = create_golden_test_input()
    
    # Afficher le JSON d'entrée
    print("\n" + "=" * 80)
    print("SCHÉMA D'ENTRÉE (JSON)")
    print("=" * 80)
    input_dict = input_data.model_dump(mode='json', exclude_none=True)
    print(json.dumps(input_dict, indent=2, ensure_ascii=False))
    
    # Résumé de l'entrée
    print("\n" + "=" * 80)
    print("RÉSUMÉ DE L'ENTRÉE")
    print("=" * 80)
    print(f"\nMéthodologie:")
    print(f"  - GWP: {input_data.methodology.gwp_method}")
    print(f"  - Version facteurs: {input_data.methodology.emission_factors_version}")
    print(f"  - Cadre réglementaire: {input_data.methodology.regulatory_framework}")
    print(f"  - Pays: {input_data.methodology.country_code}")
    
    print(f"\nSite:")
    print(f"  - Période: {input_data.site_data.production_period_hours} heures ({input_data.site_data.production_period_hours/8760:.1f} an)")
    print(f"  - Biométhane injecté: {input_data.site_data.biomethane_injected_volume_m3:,.0f} m³")
    print(f"  - Électricité consommée: {input_data.site_data.electricity_consumption_kwh:,.0f} kWh")
    print(f"  - Autoconsommation biogaz: {input_data.site_data.biogas_self_consumption_boiler_m3 + input_data.site_data.biogas_self_consumption_chp_m3:,.0f} m³")
    print(f"  - Technologie épuration: {input_data.site_data.biogas_upgrading.upgrading_technology_code}")
    
    print(f"\nIntrants ({len(input_data.feedstock_data)}):")
    total_quantity = 0.0
    for idx, feedstock in enumerate(input_data.feedstock_data, 1):
        print(f"  {idx}. {feedstock.feedstock_name}")
        print(f"     - Type: {'Culture' if feedstock.is_crop else 'Manure' if feedstock.is_manure else 'Déchet'}")
        print(f"     - Quantité: {feedstock.quantity_tons:,.0f} tFM/an")
        print(f"     - Distance transport: {feedstock.transport_distance_km} km")
        total_quantity += feedstock.quantity_tons
        if feedstock.is_crop and feedstock.crop_attributes:
            print(f"     - Culture: {feedstock.crop_attributes.crop_type}")
            print(f"     - Rendement: {feedstock.crop_attributes.crop_yield_tdm_per_ha} tMS/ha")
    print(f"\n  Total intrants: {total_quantity:,.0f} tFM/an")
    
    # Exécuter le calcul
    print("\n" + "=" * 80)
    print("2. Exécution du calcul GES...")
    print("=" * 80)
    
    calculator = GHGECalculator(db_session=None)  # Pas de DB pour ce test
    
    try:
        result = calculator.calculate(input_data)
        
        # Afficher les résultats
        print("\n" + "=" * 80)
        print("RÉSULTATS DU CALCUL")
        print("=" * 80)
        
        print(f"\nCoefficients RED (gCO₂eq/MJ):")
        print(f"  Eec (cultivation):     {result.red_coefficients.eec_gco2eq_per_mj:8.4f}")
        print(f"  Etd (transport):       {result.red_coefficients.etd_gco2eq_per_mj:8.4f}")
        print(f"  Ep (process):          {result.red_coefficients.ep_gco2eq_per_mj:8.4f}")
        print(f"  El (land use):         {result.red_coefficients.el_gco2eq_per_mj:8.4f}")
        print(f"  Esca (soil carbon):    {result.red_coefficients.esca_gco2eq_per_mj:8.4f}")
        print(f"  Etd downstream:        {result.red_coefficients.etd_downstream_gco2eq_per_mj:8.4f}")
        print(f"  Eu (fuel in use):      {result.red_coefficients.eu_gco2eq_per_mj:8.4f}")
        print(f"  ECCR (CO2 replacement): {result.red_coefficients.eccr_gco2eq_per_mj:8.4f}")
        print(f"  ECCS (CO2 storage):    {result.red_coefficients.eccs_gco2eq_per_mj:8.4f}")
        print(f"  {'─' * 50}")
        print(f"  TOTAL:                 {result.red_coefficients.total_gco2eq_per_mj:8.4f} gCO₂eq/MJ")
        
        print(f"\nÉmissions totales: {result.total_emissions_kgco2eq:,.2f} kgCO₂eq")
        
        print(f"\n" + "=" * 80)
        print("DÉTAILS PAR INTRANT")
        print("=" * 80)
        if result.red_coefficients.feedstock_coefficients:
            for idx, feedstock_coef in enumerate(result.red_coefficients.feedstock_coefficients, 1):
                if idx <= len(input_data.feedstock_data):
                    feedstock = input_data.feedstock_data[idx - 1]
                    print(f"\n{idx}. {feedstock.feedstock_name}:")
                    print(f"   Sn (fraction énergétique): {feedstock_coef.sn:8.4f}")
                    print(f"   Eec: {feedstock_coef.e_ec_n:8.4f} gCO₂eq/MJ")
                    print(f"   Etd: {feedstock_coef.e_td_feedstock_n:8.4f} gCO₂eq/MJ")
                    print(f"   El:  {feedstock_coef.e_l_n:8.4f} gCO₂eq/MJ")
                    print(f"   Esca: {feedstock_coef.e_sca_n:8.4f} gCO₂eq/MJ")
        
        print(f"\n" + "=" * 80)
        print("DÉTAILS DU PROCESSUS (Ep)")
        print("=" * 80)
        if result.postes and result.postes.process_detail:
            pd = result.postes.process_detail
            total_energy_mj = result.capacity_indicators.total_energy_capacity_mj
            
            # Calculer les émissions en kg CO₂eq pour chaque poste
            electricity_kgco2eq = (pd.electricity_consumption_from_grid / 1000.0) * total_energy_mj
            heat_kgco2eq = (pd.heat_consumption_from_external_sources / 1000.0) * total_energy_mj
            biogas_processing_kgco2eq = (pd.biogas_processing / 1000.0) * total_energy_mj
            biogas_selfconsumption_kgco2eq = (pd.biogas_selfconsumption / 1000.0) * total_energy_mj
            digestate_ch4_kgco2eq = (pd.digestate_storage_methane / 1000.0) * total_energy_mj
            digestate_n2o_kgco2eq = (pd.digestate_storage_n2o / 1000.0) * total_energy_mj
            biogas_upgrading_kgco2eq = (pd.biogas_upgrading / 1000.0) * total_energy_mj
            total_ep_kgco2eq = (pd.total / 1000.0) * total_energy_mj
            
            print(f"\nTableau de synthèse des émissions Ep (4 décimales):")
            print("=" * 100)
            print(f"{'Poste':<35} {'gCO₂eq/MJ':>15} {'kg CO₂eq':>20} {'% du total':>15}")
            print("-" * 100)
            print(f"{'Électricité':<35} {pd.electricity_consumption_from_grid:>15.4f} {electricity_kgco2eq:>20.4f} {(electricity_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print(f"{'Chaleur':<35} {pd.heat_consumption_from_external_sources:>15.4f} {heat_kgco2eq:>20.4f} {(heat_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print(f"{'Traitement biogaz (fuites)':<35} {pd.biogas_processing:>15.4f} {biogas_processing_kgco2eq:>20.4f} {(biogas_processing_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print(f"{'Autoconsommation biogaz':<35} {pd.biogas_selfconsumption:>15.4f} {biogas_selfconsumption_kgco2eq:>20.4f} {(biogas_selfconsumption_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print(f"{'Stockage digestat CH4':<35} {pd.digestate_storage_methane:>15.4f} {digestate_ch4_kgco2eq:>20.4f} {(digestate_ch4_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print(f"{'Stockage digestat N2O':<35} {pd.digestate_storage_n2o:>15.4f} {digestate_n2o_kgco2eq:>20.4f} {(digestate_n2o_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print(f"{'Épuration biogaz':<35} {pd.biogas_upgrading:>15.4f} {biogas_upgrading_kgco2eq:>20.4f} {(biogas_upgrading_kgco2eq/total_ep_kgco2eq*100):>15.4f}")
            print("-" * 100)
            print(f"{'TOTAL Ep':<35} {pd.total:>15.4f} {total_ep_kgco2eq:>20.4f} {100.0000:>15.4f}")
            print("=" * 100)
        
        print(f"\n" + "=" * 80)
        print("INDICATEURS DE CAPACITÉ")
        print("=" * 80)
        if result.capacity_indicators:
            print(f"  Capacité biométhane: {result.capacity_indicators.total_biomethane_capacity_m3:,.0f} m³")
            print(f"  Capacité énergétique: {result.capacity_indicators.total_energy_capacity_mj:,.0f} MJ")
        
        # Afficher le JSON de sortie complet
        print("\n" + "=" * 80)
        print("RÉSULTATS COMPLETS (JSON)")
        print("=" * 80)
        output_dict = result.model_dump(mode='json', exclude_none=True)
        print(json.dumps(output_dict, indent=2, ensure_ascii=False))
        
        print("\n" + "=" * 80)
        print("TEST RÉUSSI ✓")
        print("=" * 80)
        
        return result
        
    except Exception as e:
        print(f"\n❌ ERREUR lors du calcul:")
        print(f"   {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    result = run_golden_test()

