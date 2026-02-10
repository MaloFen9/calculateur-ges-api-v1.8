"""Simulation d'un calcul EEC pour une culture avec décomposition poste par poste"""

from app.schemas.calculation_input import (
    CalculationInputSchema,
    SiteData,
    FeedstockData,
    CropAttributes,
    FertilizerInput,
    PhytosanitaryProductInput,
    BiogasProcessingData,
    DigestateStorageData,
    BiogasUpgradingData,
    EmissionFactorsInput,
)
from app.engine.phases.eec import (
    EecCalculator,
    _calculate_seeds_emission_kgco2eq,
    _calculate_n2o_fertilizer_emission_kgco2eq,
    _normalize_emission_factor
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS
from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm

# Wrapper pour ajouter emission_factors (comme dans ghg_calculator.py)
class _EnrichedCalculationInput:
    """Wrapper pour CalculationInputSchema avec emission_factors ajouté"""
    def __init__(self, input_data: CalculationInputSchema, emission_factors):
        self._input_data = input_data
        self.emission_factors = emission_factors
    
    def __getattr__(self, name):
        return getattr(self._input_data, name)
    
    def __setattr__(self, name, value):
        if name in ('_input_data', 'emission_factors'):
            super().__setattr__(name, value)
        else:
            setattr(self._input_data, name, value)

# ===== DONNÉES D'ENTRÉE =====
print("=" * 80)
print("SIMULATION CALCUL EEC - CULTURE DE MAÏS")
print("=" * 80)

# Données du site
site_data = SiteData(
    production_period_hours=8760.0,
    biomethane_injected_volume_m3=100000.0,
    biomethane_lower_heating_value_mj_per_m3=35.8,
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
        digestate_separated=True,
        liquid_storage_type_code="covered_tent_no_crust",
        solid_storage_type_code="solid_open_standard"
    ),
    biogas_upgrading=BiogasUpgradingData(
        upgrading_technology_code="membrane_separation",
        off_gas_abatement=True
    ),
    co2_capture_enabled=False
)

# Données de la culture (maïs)
feedstock = FeedstockData(
    feedstock_name="Maïs ensilage",
    category_code="MAIS_001",
    is_crop=True,
    is_manure=False,
    annual_input_mass_tonnes=500.0,  # 500 tonnes/an
    average_transport_distance_km=15.0,
    dry_matter_fraction=0.35,  # 35% MS
    organic_matter_fraction=0.95,  # 95% MO
    methane_potential_m3_per_tom=220.0,  # 220 m³ CH₄/tOM
    biogas_methane_content_percent=60.0,
    nitrogen_content_kg_per_tfm=4.5,
    crop_attributes=CropAttributes(
        crop_type="maize",
        crop_yield_tdm_per_ha=12.0,  # 12 tMS/ha
        
        # Semences (utilise valeurs par défaut)
        seeds=None,
        
        # Fertilisants azotés chimiques
        # IMPORTANT: amount_kg_per_ha est directement en kg N/ha
        # Émissions brutes selon Annex IX (EU) 2022/996-1005
        chemical_n_fertilizers=[
            FertilizerInput(
                amount_kg_per_ha=50.25,  # 50.25 kg N/ha (équivalent à 150 kg/ha d'ammonium nitrate à 33.5% N)
                co2_emission_factor_g_per_kg=2671.0,  # gCO2/kg N (ammonium nitrate)
                ch4_emission_factor_g_per_kg=6.9,     # gCH4/kg N
                n2o_emission_factor_g_per_kg=2.1      # gN2O/kg N
            )
        ],
        
        # Fertilisants azotés organiques
        organic_n_fertilizers=[
            FertilizerInput(
                amount_kg_per_ha=50.0,  # 50 kg N/ha (équivalent à 2000 kg/ha de digestat à 2.5% N)
                co2_emission_factor_g_per_kg=0.0,  # Pas d'émissions de production
                ch4_emission_factor_g_per_kg=0.0,
                n2o_emission_factor_g_per_kg=0.0
            )
        ],
        
        # Autres fertilisants (P, K)
        # IMPORTANT: amount_kg_per_ha est directement dans l'unité du facteur
        # Émissions brutes selon Annex IX (EU) 2022/996-1005
        other_fertilizers=[
            FertilizerInput(
                amount_kg_per_ha=46.0,  # 46 kg P₂O₅/ha (équivalent à 100 kg/ha de TSP à 46% P₂O₅)
                co2_emission_factor_g_per_kg=517.0,   # gCO2/kg P₂O₅ (triple superphosphate)
                ch4_emission_factor_g_per_kg=0.9,     # gCH4/kg P₂O₅
                n2o_emission_factor_g_per_kg=0.0       # gN2O/kg P₂O₅
            ),
            FertilizerInput(
                amount_kg_per_ha=48.0,  # 48 kg K₂O/ha (équivalent à 80 kg/ha de MOP à 60% K₂O)
                co2_emission_factor_g_per_kg=409.0,   # gCO2/kg K₂O (muriate of potash)
                ch4_emission_factor_g_per_kg=0.17,    # gCH4/kg K₂O (corrigé selon Annex IX)
                n2o_emission_factor_g_per_kg=0.0       # gN2O/kg K₂O
            )
        ],
        
        # Produits phytosanitaires
        plant_protection_products=[
            PhytosanitaryProductInput(
                amount_kg_per_ha=2.5,  # Glyphosate
                emission_factor_value=11.691,  # kgCO2eq/kg (corrigé selon ISCC 205)
                emission_factor_unit="kgCO2eq/kg"
            )
        ],
        
        # Consommation énergétique
        diesel_use_l_per_ha=45.0,  # 45 l/ha
        electricity_use_kwh_per_ha=25.0,  # 25 kWh/ha
    )
)

# Facteurs d'émission (vides, on utilise les constantes par défaut)
emission_factors = EmissionFactorsInput(
    cultivation=[],
    energy=[],
    transport=[],
    site=[]
)

# Schéma d'entrée complet
input_data = CalculationInputSchema(
    site_data=site_data,
    feedstock_data=[feedstock]
)

# ===== CALCUL DÉTAILLÉ POSTE PAR POSTE =====
print("\n" + "=" * 80)
print("DÉCOMPOSITION POSTE PAR POSTE")
print("=" * 80)

# Calculer le rendement en tFM/ha
yield_tfm_per_ha = feedstock.crop_attributes.crop_yield_tdm_per_ha / feedstock.dry_matter_fraction
print(f"\nRendement: {feedstock.crop_attributes.crop_yield_tdm_per_ha} tMS/ha = {yield_tfm_per_ha:.2f} tFM/ha")
print(f"Masse annuelle: {feedstock.annual_input_mass_tonnes} tonnes/an")

total_emission_kgco2eq = 0.0
details = {}

# 0. Semences
seeds_emission = _calculate_seeds_emission_kgco2eq(
    crop_type="maize",
    seeds_input=None,
    seeds_factors_from_db=[],
    yield_tfm_per_ha=yield_tfm_per_ha,
    annual_input_mass_tonnes=feedstock.annual_input_mass_tonnes
)
details["semences"] = seeds_emission
total_emission_kgco2eq += seeds_emission
print(f"\n0. SEMENCES")
print(f"   Quantité par défaut: {DEFAULT_CONSTANTS.seeds_emission_factors.get_seeds_consumption_kg_per_ha('maize')} kg/ha")
print(f"   Facteur d'émission: {DEFAULT_CONSTANTS.seeds_emission_factors.get_seeds_ef_gco2eq_per_kg('maize')} gCO2eq/kg")
print(f"   Émissions: {seeds_emission:.2f} kgCO2eq")

# 1. Fertilisants azotés chimiques
print(f"\n1. FERTILISANTS AZOTÉS CHIMIQUES")
fert_chemical_total = 0.0
for i, fert in enumerate(feedstock.crop_attributes.chemical_n_fertilizers):
    # IMPORTANT: amount_kg_per_ha est déjà en kg N/ha
    # Calculer les émissions brutes
    co2_kg_per_ha = fert.amount_kg_per_ha * (fert.co2_emission_factor_g_per_kg / 1000.0)
    ch4_kg_per_ha = fert.amount_kg_per_ha * (fert.ch4_emission_factor_g_per_kg / 1000.0)
    n2o_kg_per_ha = fert.amount_kg_per_ha * (fert.n2o_emission_factor_g_per_kg / 1000.0)
    
    # Appliquer les GWP (AR5_100)
    gwp_values = DEFAULT_CONSTANTS.get_gwp("AR5_100")
    fert_prod_emission_per_ha = (
        co2_kg_per_ha * 1.0 +
        ch4_kg_per_ha * gwp_values["ch4"] +
        n2o_kg_per_ha * gwp_values["n2o"]
    )
    fert_prod_emission = (fert_prod_emission_per_ha / yield_tfm_per_ha) * feedstock.annual_input_mass_tonnes
    fert_chemical_total += fert_prod_emission
    
    # N2O au champ : utiliser directement amount_kg_per_ha (déjà en kg N/ha)
    n2o_emission = _calculate_n2o_fertilizer_emission_kgco2eq(
        nitrogen_amount_kg_per_ha=fert.amount_kg_per_ha,
        fertilizer_type="chemical",
        yield_tfm_per_ha=yield_tfm_per_ha,
        annual_input_mass_tonnes=feedstock.annual_input_mass_tonnes
    )
    fert_chemical_total += n2o_emission
    
    print(f"   Fertilisant {i+1}: {fert.amount_kg_per_ha} kg N/ha")
    print(f"     - Production (CO2: {co2_kg_per_ha:.4f} kg, CH4: {ch4_kg_per_ha:.4f} kg, N2O: {n2o_kg_per_ha:.4f} kg)")
    print(f"     - Production (GWP AR5_100): {fert_prod_emission:.2f} kgCO2eq")
    print(f"     - N2O au champ: {n2o_emission:.2f} kgCO2eq")
    print(f"     - Sous-total: {fert_prod_emission + n2o_emission:.2f} kgCO2eq")

details["fertilisants_azotes_chimiques"] = fert_chemical_total
total_emission_kgco2eq += fert_chemical_total

# 2. Fertilisants azotés organiques
print(f"\n2. FERTILISANTS AZOTÉS ORGANIQUES")
fert_organic_total = 0.0
for i, fert in enumerate(feedstock.crop_attributes.organic_n_fertilizers):
    # IMPORTANT: amount_kg_per_ha est déjà en kg N/ha
    # Calculer les émissions brutes
    co2_kg_per_ha = fert.amount_kg_per_ha * (fert.co2_emission_factor_g_per_kg / 1000.0)
    ch4_kg_per_ha = fert.amount_kg_per_ha * (fert.ch4_emission_factor_g_per_kg / 1000.0)
    n2o_kg_per_ha = fert.amount_kg_per_ha * (fert.n2o_emission_factor_g_per_kg / 1000.0)
    
    # Appliquer les GWP (AR5_100)
    gwp_values = DEFAULT_CONSTANTS.get_gwp("AR5_100")
    fert_prod_emission_per_ha = (
        co2_kg_per_ha * 1.0 +
        ch4_kg_per_ha * gwp_values["ch4"] +
        n2o_kg_per_ha * gwp_values["n2o"]
    )
    fert_prod_emission = (fert_prod_emission_per_ha / yield_tfm_per_ha) * feedstock.annual_input_mass_tonnes
    fert_organic_total += fert_prod_emission
    
    # N2O au champ : utiliser directement amount_kg_per_ha (déjà en kg N/ha)
    n2o_emission = _calculate_n2o_fertilizer_emission_kgco2eq(
        nitrogen_amount_kg_per_ha=fert.amount_kg_per_ha,
        fertilizer_type="organic",
        yield_tfm_per_ha=yield_tfm_per_ha,
        annual_input_mass_tonnes=feedstock.annual_input_mass_tonnes
    )
    fert_organic_total += n2o_emission
    
    print(f"   Fertilisant {i+1}: {fert.amount_kg_per_ha} kg N/ha")
    print(f"     - Production (CO2: {co2_kg_per_ha:.4f} kg, CH4: {ch4_kg_per_ha:.4f} kg, N2O: {n2o_kg_per_ha:.4f} kg)")
    print(f"     - Production (GWP AR5_100): {fert_prod_emission:.2f} kgCO2eq")
    print(f"     - N2O au champ: {n2o_emission:.2f} kgCO2eq")
    print(f"     - Sous-total: {fert_prod_emission + n2o_emission:.2f} kgCO2eq")

details["fertilisants_azotes_organiques"] = fert_organic_total
total_emission_kgco2eq += fert_organic_total

# 3. Autres fertilisants
print(f"\n3. AUTRES FERTILISANTS (P, K)")
other_fert_total = 0.0
for i, fert in enumerate(feedstock.crop_attributes.other_fertilizers):
    # IMPORTANT: amount_kg_per_ha est déjà dans l'unité du facteur d'émission
    # Calculer les émissions brutes
    co2_kg_per_ha = fert.amount_kg_per_ha * (fert.co2_emission_factor_g_per_kg / 1000.0)
    ch4_kg_per_ha = fert.amount_kg_per_ha * (fert.ch4_emission_factor_g_per_kg / 1000.0)
    n2o_kg_per_ha = fert.amount_kg_per_ha * (fert.n2o_emission_factor_g_per_kg / 1000.0)
    
    # Appliquer les GWP (AR5_100)
    gwp_values = DEFAULT_CONSTANTS.get_gwp("AR5_100")
    fert_emission_per_ha = (
        co2_kg_per_ha * 1.0 +
        ch4_kg_per_ha * gwp_values["ch4"] +
        n2o_kg_per_ha * gwp_values["n2o"]
    )
    fert_emission = (fert_emission_per_ha / yield_tfm_per_ha) * feedstock.annual_input_mass_tonnes
    other_fert_total += fert_emission
    
    # Déterminer le nom de l'unité pour l'affichage (basé sur les valeurs typiques)
    if fert.amount_kg_per_ha == 46.0:
        unit_name = "kg P₂O₅/ha"
    elif fert.amount_kg_per_ha == 48.0:
        unit_name = "kg K₂O/ha"
    else:
        unit_name = "kg/ha"
    
    print(f"   Fertilisant {i+1}: {fert.amount_kg_per_ha} {unit_name}")
    print(f"     - Émissions brutes (CO2: {co2_kg_per_ha:.4f} kg, CH4: {ch4_kg_per_ha:.4f} kg, N2O: {n2o_kg_per_ha:.4f} kg)")
    print(f"     - Émissions (GWP AR5_100): {fert_emission:.2f} kgCO2eq")

details["autres_fertilisants"] = other_fert_total
total_emission_kgco2eq += other_fert_total

# 4. Produits phytosanitaires
print(f"\n4. PRODUITS PHYTOSANITAIRES")
ppp_total = 0.0
for i, ppp in enumerate(feedstock.crop_attributes.plant_protection_products):
    ppp_ef = _normalize_emission_factor(ppp.emission_factor_value, ppp.emission_factor_unit)
    ppp_emission = (ppp.amount_kg_per_ha * ppp_ef / yield_tfm_per_ha) * feedstock.annual_input_mass_tonnes
    ppp_total += ppp_emission
    print(f"   Produit {i+1}: {ppp.amount_kg_per_ha} kg/ha")
    print(f"     - Facteur d'émission: {ppp.emission_factor_value} {ppp.emission_factor_unit}")
    print(f"     - Émissions: {ppp_emission:.2f} kgCO2eq")

details["produits_phytosanitaires"] = ppp_total
total_emission_kgco2eq += ppp_total

# 5. Consommation diesel
print(f"\n5. CONSOMMATION DIESEL AGRICOLE")
diesel_ef = DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l
diesel_emission = (feedstock.crop_attributes.diesel_use_l_per_ha * diesel_ef / yield_tfm_per_ha) * feedstock.annual_input_mass_tonnes
details["diesel"] = diesel_emission
total_emission_kgco2eq += diesel_emission
print(f"   Consommation: {feedstock.crop_attributes.diesel_use_l_per_ha} l/ha")
print(f"   Facteur d'émission: {diesel_ef} kgCO2eq/l")
print(f"   Émissions: {diesel_emission:.2f} kgCO2eq")

# 6. Consommation électricité
print(f"\n6. CONSOMMATION ÉLECTRICITÉ AGRICOLE")
elec_ef = DEFAULT_CONSTANTS.calculation_coefficients.agriculture_electricity_emission_factor_default_kgco2eq_per_kwh
elec_emission = (feedstock.crop_attributes.electricity_use_kwh_per_ha * elec_ef / yield_tfm_per_ha) * feedstock.annual_input_mass_tonnes
details["electricite"] = elec_emission
total_emission_kgco2eq += elec_emission
print(f"   Consommation: {feedstock.crop_attributes.electricity_use_kwh_per_ha} kWh/ha")
print(f"   Facteur d'émission: {elec_ef} kgCO2eq/kWh")
print(f"   Émissions: {elec_emission:.2f} kgCO2eq")

# ===== RÉSUMÉ =====
print("\n" + "=" * 80)
print("RÉSUMÉ DES ÉMISSIONS EEC")
print("=" * 80)
print(f"\nPostes d'émissions (kgCO2eq):")
for poste, valeur in details.items():
    print(f"  {poste:35s}: {valeur:10.2f} kgCO2eq ({valeur/total_emission_kgco2eq*100:.1f}%)")

print(f"\n{'TOTAL EEC':35s}: {total_emission_kgco2eq:10.2f} kgCO2eq")

# Calculer l'énergie produite
bmp_aggregated = calculate_aggregated_bmp_nm3ch4_per_tfm(
    bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
    organic_matter_rate=feedstock.organic_matter_fraction,
    dry_matter_rate=feedstock.dry_matter_fraction
)
ch4_production_nm3 = feedstock.annual_input_mass_tonnes * bmp_aggregated
energy_produced_mj = ch4_production_nm3 * site_data.biomethane_lower_heating_value_mj_per_m3
eec_coefficient = (total_emission_kgco2eq * 1000.0) / energy_produced_mj if energy_produced_mj > 0 else 0.0

print(f"\nÉnergie produite: {energy_produced_mj:.0f} MJ")
print(f"Coefficient EEC: {eec_coefficient:.2f} gCO2eq/MJ")

# ===== VÉRIFICATION AVEC LE CALCULATEUR =====
print("\n" + "=" * 80)
print("VÉRIFICATION AVEC LE CALCULATEUR EEC")
print("=" * 80)

# Créer un wrapper avec emission_factors (vide, on utilise les constantes par défaut)
input_data_with_factors = _EnrichedCalculationInput(input_data, emission_factors)

calc = EecCalculator()
result = calc.calculate(input_data_with_factors)
print(f"\nTotal EEC (calculateur): {result['total_kgco2eq']:.2f} kgCO2eq")
print(f"Total EEC (manuel):      {total_emission_kgco2eq:.2f} kgCO2eq")
print(f"Différence:              {abs(result['total_kgco2eq'] - total_emission_kgco2eq):.2f} kgCO2eq")
print(f"✓ Correspondance: {abs(result['total_kgco2eq'] - total_emission_kgco2eq) < 0.01}")

