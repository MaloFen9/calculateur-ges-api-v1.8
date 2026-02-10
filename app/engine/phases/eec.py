"""
Phase Eec : Émissions de cultivation (culture)
Calcul des émissions des substrats selon 3 cas :
1. Déchet → émissions = 0
2. Culture avec valeur directe → utiliser la valeur renseignée (kgCO2eq/tFM)
3. Culture avec calcul → calculer avec données d'activité * facteurs d'émission
4. Non-culture → utiliser production_emission_value_kgco2eq_per_tfm si fourni

Toutes les émissions sont calculées en brut (kgCO₂eq) et normalisées à la fin par MJ.
"""
from typing import Dict, Optional
from app.schemas.calculation_input import CalculationInputSchema, FeedstockData, CropAttributes, SeedsInput
from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def calculate_feedstock_emission_kgco2eq(
    feedstock: FeedstockData,
    cultivation_factors: list,
    seeds_factors: list,
    n2o_cultivation_factors: list,
    energy_factors: list,
    input_data=None
) -> float:
    """
    Calcule les émissions d'un substrat en kgCO₂eq
    
    Logique :
    - Si c'est une culture (crop_attributes existe) → calcul interne (valeur directe ou calcul d'activité)
    - Si ce n'est PAS une culture → utiliser production_emission_value_kgco2eq_per_tfm si fourni, sinon 0
    
    Args:
        feedstock: Données du substrat
        cultivation_factors: Liste des facteurs d'émission cultivation
        seeds_factors: Liste des facteurs d'émission pour les semences
        n2o_cultivation_factors: Liste des facteurs d'émission N2O
        energy_factors: Liste des facteurs d'émission énergétiques
        input_data: Schéma d'entrée complet (optionnel, pour accès à methodology)
        
    Returns:
        Émissions en kgCO₂eq
    """
    # Si c'est une culture → utiliser le calcul interne
    if feedstock.crop_attributes is not None:
        return calculate_crop_emission_from_activity_data(
            crop_attrs=feedstock.crop_attributes,
            feedstock=feedstock,
            cultivation_factors=cultivation_factors,
            seeds_factors=seeds_factors,
            n2o_cultivation_factors=n2o_cultivation_factors,
            energy_factors=energy_factors,
            input_data=input_data  # Passer input_data pour accès à methodology
        )
    
    # Si ce n'est PAS une culture → utiliser production_emission_value_kgco2eq_per_tfm
    if feedstock.upstream_emission_intensity_kgco2eq_per_tfm is not None:
        return feedstock.upstream_emission_intensity_kgco2eq_per_tfm * feedstock.quantity_tons
    
    # Si pas de valeur fournie pour un non-culture → 0 (déchet ou valeur non renseignée)
    return 0.0


def calculate_crop_emission_from_activity_data(
    crop_attrs: CropAttributes,
    feedstock: FeedstockData,
    cultivation_factors: list,
    seeds_factors: list,
    n2o_cultivation_factors: list,
    energy_factors: list,
    input_data: Optional[CalculationInputSchema] = None
) -> float:
    """
    Calcule les émissions d'une culture à partir des données d'activité et facteurs d'émission
    
    Formule : données d'activité × facteurs d'émission
    Exclut : séquestration carbone (soil_carbon_storage) et destruction de prairies (grassland_destruction_area_ha)
    
    Composantes calculées :
    - Émissions semences (facteurs dans emission_factors.seeds)
    - Émissions fertilisants azotés chimiques (facteurs dans FertilizerInput + N2O via emission_factors.n2o_cultivation)
    - Émissions fertilisants azotés organiques (facteurs dans FertilizerInput + N2O via emission_factors.n2o_cultivation)
    - Émissions autres fertilisants (facteurs dans FertilizerInput)
    - Émissions produits phytosanitaires (facteurs dans PhytosanitaryProductInput)
    - Émissions consommation diesel (facteurs dans emission_factors.energy avec method_code "diesel_agriculture")
    - Émissions consommation électricité (facteurs dans emission_factors.energy avec method_code "electricity_agriculture")
    
    Args:
        feedstock: Données du substrat (avec crop_attributes)
        cultivation_factors: Liste des facteurs d'émission cultivation (non utilisés ici, facteurs dans les inputs)
        seeds_factors: Liste des facteurs d'émission pour les semences
        n2o_cultivation_factors: Liste des facteurs d'émission N2O pour les cultures (direct, indirect NH3, total)
        energy_factors: Liste des facteurs d'émission énergétiques pour ITK (diesel, électricité agricole)
        
    Returns:
        Émissions totales en kgCO₂eq
    """
    if crop_attrs is None:
        return 0.0
    
    total_emission_kgco2eq = 0.0
    
    # Calculer le rendement en tFM/ha pour convertir les valeurs par ha
    # Si pas de rendement, on ne peut pas convertir les valeurs par ha
    if crop_attrs.crop_yield_tdm_per_ha is None or crop_attrs.crop_yield_tdm_per_ha <= 0:
        # Si pas de rendement, on ne peut pas calculer correctement
        # Retourner 0 ou utiliser une valeur par défaut selon les besoins
        # Pour l'instant, on retourne 0 et on laisse l'utilisateur renseigner une valeur directe
        return 0.0
    
    # Convertir le rendement de tDM/ha vers tFM/ha
    # Approximatif : on suppose que dry_matter_rate est représentatif
    yield_tfm_per_ha = crop_attrs.crop_yield_tdm_per_ha / feedstock.dry_matter_fraction if feedstock.dry_matter_fraction > 0 else 0.0
    
    if yield_tfm_per_ha <= 0:
        return 0.0
    
    # Récupérer le GWP depuis la méthodologie
    if input_data and hasattr(input_data, 'methodology') and input_data.methodology:
        gwp_method = input_data.methodology.gwp_method
    else:
        gwp_method = "AR6_100"  # Valeur par défaut
    
    # 0. Semences
    if crop_attrs.crop_type:
        seeds_emission_kgco2eq = _calculate_seeds_emission_kgco2eq(
            crop_type=crop_attrs.crop_type,
            seeds_input=crop_attrs.seeds,  # NOUVEAU : utiliser SeedsInput
            seeds_factors_from_db=seeds_factors,
            yield_tfm_per_ha=yield_tfm_per_ha,
            quantity_tons=feedstock.quantity_tons
        )
        total_emission_kgco2eq += seeds_emission_kgco2eq
    
    # 1. Fertilisants azotés chimiques
    if crop_attrs.chemical_n_fertilizers:
        for fert in crop_attrs.chemical_n_fertilizers:
            # Charger les facteurs d'émission depuis DEFAULT_CONSTANTS
            fertilizer_emissions = DEFAULT_CONSTANTS.synthetic_fertilizer_emission_factors.get_fertilizer_emissions(
                fert.fertilizer_type_code
            )
            
            # IMPORTANT: amount_kgN_per_ha est déjà dans l'unité du facteur d'émission (kg N/ha)
            # Calculer les émissions brutes (CO2, CH4, N2O) en kg par hectare
            co2_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["co2"] / 1000.0)
            ch4_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["ch4"] / 1000.0)
            n2o_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["n2o"] / 1000.0)
            
            # Appliquer les GWP depuis la méthodologie
            gwp_values = DEFAULT_CONSTANTS.get_gwp(gwp_method)
            emission_kgco2eq_per_ha = (
                co2_kg_per_ha * 1.0 +  # CO2 a GWP = 1
                ch4_kg_per_ha * gwp_values["ch4"] +
                n2o_kg_per_ha * gwp_values["n2o"]
            )
            
            emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
            total_emission_kgco2eq += emission_per_tfm * feedstock.quantity_tons
            
            # Émissions N2O au champ : utiliser directement amount_kgN_per_ha (déjà en kg N/ha)
            if fert.amount_kgN_per_ha > 0:
                n2o_emission_kgco2eq = _calculate_n2o_fertilizer_emission_kgco2eq(
                    nitrogen_amount_kg_per_ha=fert.amount_kgN_per_ha,
                    fertilizer_type="chemical",
                    yield_tfm_per_ha=yield_tfm_per_ha,
                    quantity_tons=feedstock.quantity_tons,
                    gwp_method=gwp_method
                )
                total_emission_kgco2eq += n2o_emission_kgco2eq
    
    # 2. Fertilisants azotés organiques
    if crop_attrs.organic_n_fertilizers:
        for fert in crop_attrs.organic_n_fertilizers:
            # Charger les facteurs d'émission depuis DEFAULT_CONSTANTS
            fertilizer_emissions = DEFAULT_CONSTANTS.synthetic_fertilizer_emission_factors.get_fertilizer_emissions(
                fert.fertilizer_type_code
            )
            
            # IMPORTANT: amount_kgN_per_ha est déjà dans l'unité du facteur d'émission (kg N/ha)
            # Calculer les émissions brutes (CO2, CH4, N2O) en kg par hectare
            co2_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["co2"] / 1000.0)
            ch4_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["ch4"] / 1000.0)
            n2o_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["n2o"] / 1000.0)
            
            # Appliquer les GWP depuis la méthodologie
            gwp_values = DEFAULT_CONSTANTS.get_gwp(gwp_method)
            emission_kgco2eq_per_ha = (
                co2_kg_per_ha * 1.0 +  # CO2 a GWP = 1
                ch4_kg_per_ha * gwp_values["ch4"] +
                n2o_kg_per_ha * gwp_values["n2o"]
            )
            
            emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
            total_emission_kgco2eq += emission_per_tfm * feedstock.quantity_tons
            
            # Émissions N2O au champ : utiliser directement amount_kgN_per_ha (déjà en kg N/ha)
            if fert.amount_kgN_per_ha > 0:
                n2o_emission_kgco2eq = _calculate_n2o_fertilizer_emission_kgco2eq(
                    nitrogen_amount_kg_per_ha=fert.amount_kgN_per_ha,
                    fertilizer_type="organic",
                    yield_tfm_per_ha=yield_tfm_per_ha,
                    quantity_tons=feedstock.quantity_tons,
                    gwp_method=gwp_method
                )
                total_emission_kgco2eq += n2o_emission_kgco2eq
    
    # 3. Autres fertilisants (P, K, NPK, MgO, Na, etc.)
    if crop_attrs.other_fertilizers:
        for fert in crop_attrs.other_fertilizers:
            # Charger les facteurs d'émission depuis DEFAULT_CONSTANTS
            fertilizer_emissions = DEFAULT_CONSTANTS.synthetic_fertilizer_emission_factors.get_fertilizer_emissions(
                fert.fertilizer_type_code
            )
            
            # IMPORTANT: amount_kgN_per_ha est déjà dans l'unité du facteur d'émission
            # (kg P₂O₅/ha si facteur en kg P₂O₅, kg K₂O/ha si facteur en kg K₂O, etc.)
            # Calculer les émissions brutes (CO2, CH4, N2O) en kg par hectare
            co2_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["co2"] / 1000.0)
            ch4_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["ch4"] / 1000.0)
            n2o_kg_per_ha = fert.amount_kgN_per_ha * (fertilizer_emissions["n2o"] / 1000.0)
            
            # Appliquer les GWP depuis la méthodologie
            gwp_values = DEFAULT_CONSTANTS.get_gwp(gwp_method)
            emission_kgco2eq_per_ha = (
                co2_kg_per_ha * 1.0 +  # CO2 a GWP = 1
                ch4_kg_per_ha * gwp_values["ch4"] +
                n2o_kg_per_ha * gwp_values["n2o"]
            )
            
            emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
            total_emission_kgco2eq += emission_per_tfm * feedstock.quantity_tons
    
    # 4. Produits phytosanitaires
    if crop_attrs.plant_protection_products:
        for product in crop_attrs.plant_protection_products:
            product_factor_value = _normalize_emission_factor(
                product.emission_factor_value,
                product.emission_factor_unit
            )
            emission_kgco2eq_per_ha = product.amount_kg_per_ha * product_factor_value
            emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
            total_emission_kgco2eq += emission_per_tfm * feedstock.quantity_tons
    
    # 5. Consommation diesel
    if crop_attrs.diesel_use_l_per_ha is not None:
        # Facteur d'émission diesel agricole (gCO₂eq/l)
        # À récupérer depuis emission_factors.energy avec method_code "diesel_agriculture"
        ef_diesel_factor = _find_energy_factor("diesel_agriculture", energy_factors)
        if ef_diesel_factor:
            # Convertir selon l'unité du facteur
            ef_diesel_kgco2eq_per_l = ef_diesel_factor.value
            if ef_diesel_factor.unit.startswith("g"):
                ef_diesel_kgco2eq_per_l = ef_diesel_kgco2eq_per_l / 1000.0  # Convertir en kgCO2eq/l
        else:
            # Valeur par défaut si facteur non trouvé (ISCC 205) : 3.14 kgCO₂eq/l
            ef_diesel_kgco2eq_per_l = DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l
        
        emission_kgco2eq_per_ha = crop_attrs.diesel_use_l_per_ha * ef_diesel_kgco2eq_per_l
        emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
        total_emission_kgco2eq += emission_per_tfm * feedstock.quantity_tons
    
    # 6. Consommation électricité agricole
    if crop_attrs.electricity_use_kwh_per_ha is not None:
        # Facteur d'émission électricité agricole (kgCO₂eq/kWh)
        # À récupérer depuis emission_factors.energy avec method_code "electricity_agriculture"
        ef_electricity_factor = _find_energy_factor("electricity_agriculture", energy_factors)
        if ef_electricity_factor:
            # Convertir selon l'unité du facteur
            ef_electricity_kgco2eq_per_kwh = ef_electricity_factor.value
            if ef_electricity_factor.unit.startswith("g"):
                ef_electricity_kgco2eq_per_kwh = ef_electricity_kgco2eq_per_kwh / 1000.0  # Convertir en kgCO2eq/kWh
        else:
            # Valeur par défaut si facteur non trouvé (France RED)
            ef_electricity_kgco2eq_per_kwh = DEFAULT_CONSTANTS.calculation_coefficients.agriculture_electricity_emission_factor_default_kgco2eq_per_kwh
        
        emission_kgco2eq_per_ha = crop_attrs.electricity_use_kwh_per_ha * ef_electricity_kgco2eq_per_kwh
        emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
        total_emission_kgco2eq += emission_per_tfm * feedstock.quantity_tons
    
    return total_emission_kgco2eq


def _find_seeds_factor(crop_type: str, factors: list):
    """
    Trouve le facteur d'émission pour les semences selon le type de culture
    
    Args:
        crop_type: Type de culture (ex: "maize", "wheat", "sugarbeet")
        factors: Liste des facteurs d'émission cultivation chargés depuis la DB
    
    Returns:
        Facteur d'émission si trouvé, sinon None (on utilisera DEFAULT_CONSTANTS)
    """
    if not factors:
        return None
    
    crop_type_normalized = crop_type.strip().lower()
    
    # Si les facteurs ont un champ seeding_category, chercher par correspondance exacte
    for factor in factors:
        if hasattr(factor, 'seeding_category') and factor.seeding_category:
            seeding_category = factor.seeding_category.strip().lower()
            if seeding_category == crop_type_normalized:
                return factor
    
    return None


def _normalize_emission_factor(value: float, unit: str) -> float:
    """
    Normalise un facteur d'émission en kgCO2eq/kg (ou kgCO2eq/kg N, kgCO2eq/kg P₂O₅, etc.)
    
    Args:
        value: Valeur du facteur
        unit: Unité du facteur ('gCO2eq/kg', 'kgCO2eq/kg', 'gCO2eq/kg N', 'kgCO2eq/kg N', 
              'gCO2eq/kg P₂O₅', 'kgCO2eq/kg K₂O', 'kgCO2eq/kg NPK', etc.)
    
    Returns:
        Facteur normalisé en kgCO2eq/kg (ou kgCO2eq/kg N, kgCO2eq/kg P₂O₅, etc.)
    
    Raises:
        ValueError: Si l'unité n'est pas reconnue
    """
    unit_lower = unit.lower().strip()
    
    # Gérer les unités en g (grammes)
    if unit_lower.startswith("g"):
        # Convertir g → kg (peut être "gCO2eq/kg", "gCO2eq/kg N", "gCO2eq/kg P₂O₅", etc.)
        return value / 1000.0
    elif unit_lower.startswith("kg"):
        # Déjà en kg (peut être "kgCO2eq/kg", "kgCO2eq/kg N", "kgCO2eq/kg P₂O₅", etc.)
        return value
    else:
        raise ValueError(f"Unité de facteur d'émission non reconnue: {unit}")


def _calculate_seeds_emission_kgco2eq(
    crop_type: str,
    seeds_input: Optional[SeedsInput],
    seeds_factors_from_db: list,
    yield_tfm_per_ha: float,
    quantity_tons: float
) -> float:
    """
    Calcule les émissions des semences en kgCO2eq
    
    Args:
        crop_type: Type de culture
        seeds_input: Données de semences (SeedsInput) - si None, utilise les valeurs par défaut
        seeds_factors_from_db: Facteurs chargés depuis la DB
        yield_tfm_per_ha: Rendement en tFM/ha
        quantity_tons: Masse annuelle d'intrant en tonnes
    
    Returns:
        Émissions totales en kgCO2eq
    """
    # 1. Déterminer la quantité de semences en kg/ha
    if seeds_input:
        # Utiliser la valeur fournie par l'utilisateur
        seeds_quantity_kg_per_ha = seeds_input.get_quantity_kg_per_ha()
    else:
        # Utiliser la valeur par défaut selon le type de culture
        seeds_quantity_kg_per_ha = DEFAULT_CONSTANTS.seeds_emission_factors.get_seeds_consumption_kg_per_ha(crop_type)
        
        if seeds_quantity_kg_per_ha <= 0:
            return 0.0
    
    # 2. Déterminer le facteur d'émission
    seeds_factor = _find_seeds_factor(crop_type, seeds_factors_from_db)
    
    if seeds_factor:
        # Utiliser le facteur depuis la DB
        seeds_ef_kgco2eq_per_kg = _normalize_emission_factor(
            seeds_factor.value,
            seeds_factor.unit
        )
    else:
        # Utiliser la valeur par défaut depuis DEFAULT_CONSTANTS (en gCO2eq/kg)
        seeds_ef_gco2eq_per_kg = DEFAULT_CONSTANTS.seeds_emission_factors.get_seeds_ef_gco2eq_per_kg(crop_type)
        seeds_ef_kgco2eq_per_kg = seeds_ef_gco2eq_per_kg / 1000.0  # Convertir g → kg
    
    # 3. Calculer les émissions
    # Émissions par hectare : quantité (kg/ha) × facteur (kgCO2eq/kg)
    emission_kgco2eq_per_ha = seeds_quantity_kg_per_ha * seeds_ef_kgco2eq_per_kg
    
    # 4. Normaliser par rendement et masse annuelle
    if yield_tfm_per_ha > 0:
        emission_per_tfm = emission_kgco2eq_per_ha / yield_tfm_per_ha
    else:
        return 0.0
    
    total_emission_kgco2eq = emission_per_tfm * quantity_tons
    
    return total_emission_kgco2eq


def _calculate_n2o_fertilizer_emission_kgco2eq(
    nitrogen_amount_kg_per_ha: float,
    fertilizer_type: str,  # "chemical" ou "organic"
    yield_tfm_per_ha: float,
    quantity_tons: float,
    gwp_method: str = "AR6_100"  # Valeur par défaut, mais devrait être passé depuis input_data
) -> float:
    """
    Calcule les émissions N2O des fertilisants azotés selon la méthode IPCC
    
    Formule IPCC :
    - N2O direct = N appliqué × EF1
    - N2O indirect NH3 = N volatilisé × EF4 = N appliqué × FracNH3 × EF4
    - N2O indirect leaching = N lessivé × EF5 = N appliqué × FracLeach × EF5
    - Total N2O = (N2O direct + N2O indirect NH3 + N2O indirect leaching) × GWP_N2O
    
    Args:
        nitrogen_amount_kg_per_ha: Quantité d'azote appliquée (kg N/ha)
        fertilizer_type: Type de fertilisant ("chemical" ou "organic")
        yield_tfm_per_ha: Rendement en tFM/ha
        quantity_tons: Masse annuelle d'intrant en tonnes
        gwp_method: Méthode GWP à utiliser ("RED_CI", "AR5_100", "AR6_100")
    
    Returns:
        Émissions totales en kgCO2eq
    """
    n2o_factors = DEFAULT_CONSTANTS.n2o_cultivation_factors
    
    # 1. N2O direct (kgN2O-N/ha)
    # Utiliser le facteur approprié selon le type de fertilisant (chimique ou organique)
    n2o_direct_ef = n2o_factors.n2o_direct_ef_chemical_kg_n2o_n_per_kg_n if fertilizer_type == "chemical" else n2o_factors.n2o_direct_ef_organic_kg_n2o_n_per_kg_n
    n2o_direct_kg_n2o_n_per_ha = nitrogen_amount_kg_per_ha * n2o_direct_ef
    
    # 2. N2O indirect NH3 (kgN2O-N/ha)
    nh3_fraction = n2o_factors.nh3_fraction_chemical if fertilizer_type == "chemical" else n2o_factors.nh3_fraction_organic
    n_volatilized_kg_per_ha = nitrogen_amount_kg_per_ha * nh3_fraction
    n2o_indirect_nh3_kg_n2o_n_per_ha = n_volatilized_kg_per_ha * n2o_factors.n2o_indirect_nh3_ef_kg_n2o_n_per_kg_n
    
    # 3. N2O indirect leaching (kgN2O-N/ha)
    n_leached_kg_per_ha = nitrogen_amount_kg_per_ha * n2o_factors.leaching_fraction_default
    n2o_indirect_leaching_kg_n2o_n_per_ha = n_leached_kg_per_ha * n2o_factors.n2o_indirect_leaching_ef_kg_n2o_n_per_kg_n
    
    # 4. Total N2O (kgN2O-N/ha)
    total_n2o_n_kg_per_ha = (
        n2o_direct_kg_n2o_n_per_ha +
        n2o_indirect_nh3_kg_n2o_n_per_ha +
        n2o_indirect_leaching_kg_n2o_n_per_ha
    )
    
    # 5. Convertir N2O-N en N2O (multiplication par 44/28)
    total_n2o_kg_per_ha = total_n2o_n_kg_per_ha * (44.0 / 28.0)
    
    # 6. Convertir N2O en CO2eq (multiplication par GWP)
    # Utiliser le GWP depuis DEFAULT_CONSTANTS (selon la méthodologie)
    gwp_values = DEFAULT_CONSTANTS.get_gwp(gwp_method)
    gwp_n2o = gwp_values["n2o"]
    total_co2eq_kg_per_ha = total_n2o_kg_per_ha * gwp_n2o
    
    # 7. Conversion par hectare → total par tonne
    if yield_tfm_per_ha > 0:
        emission_per_tfm = total_co2eq_kg_per_ha / yield_tfm_per_ha
    else:
        return 0.0
    
    # 8. Total pour la masse annuelle
    total_emission_kgco2eq = emission_per_tfm * quantity_tons
    
    return total_emission_kgco2eq


def _find_energy_factor(method_code: str, factors: list):
    """Trouve le facteur d'émission énergétique correspondant par method_code"""
    for factor in factors:
        if factor.method_code.lower() == method_code.lower():
            return factor
    return None


class EecCalculator:
    """Calculateur pour la phase Eec (cultivation)"""
    
    def calculate(self, input_data: CalculationInputSchema) -> Dict[str, float]:
        """
        Calcule les émissions Eec (cultivation) en kgCO₂eq (brut)
        et le coefficient Eec en gCO₂eq/MJ pour chaque feedstock
        
        Returns:
            {
                "total_kgco2eq": float,  # Total Eec (kgCO₂eq)
                "by_feedstock": [...]  # Détails par feedstock avec eec_kgco2eq et eec_coefficient_gco2eq_per_mj
            }
        """
        total_eec_kgco2eq = 0.0
        feedstock_details = []
        
        # Récupérer le LHV depuis les constantes (on assimile biométhane à CH₄)
        lhv_mj_per_m3 = DEFAULT_CONSTANTS.physical.biomethane_lower_heating_value_mj_per_m3
        
        # Calculer l'énergie totale réalisée (biométhane injecté × LHV)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        total_real_energy_mj = biomethane_injected_m3 * lhv_mj_per_m3
        
        # Calculer les énergies théoriques par intrant et la somme totale théorique
        feedstock_theoretical_energies = []
        total_theoretical_energy_mj = 0.0
        for feedstock in input_data.feedstock_data:
            bmp_aggregated = calculate_aggregated_bmp_nm3ch4_per_tfm(
                bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
                organic_matter_rate=feedstock.organic_matter_fraction,
                dry_matter_rate=feedstock.dry_matter_fraction
            )
            ch4_production_nm3 = feedstock.quantity_tons * bmp_aggregated
            energy_theoretical_mj = ch4_production_nm3 * lhv_mj_per_m3
            feedstock_theoretical_energies.append(energy_theoretical_mj)
            total_theoretical_energy_mj += energy_theoretical_mj
        
        # Calculer les émissions pour chaque substrat
        for idx, feedstock in enumerate(input_data.feedstock_data):
            # 1. Calculer les émissions Eec (kgCO₂eq)
            # Les facteurs cultivation peuvent contenir des facteurs de semences (si seeding_category est renseigné)
            # On passe les facteurs cultivation comme seeds_factors car _calculate_seeds_emission_kgco2eq
            # cherche parmi tous les facteurs ceux qui ont un seeding_category
            # Les facteurs N2O sont maintenant dans DEFAULT_CONSTANTS.n2o_cultivation_factors
            # Passer input_data pour que calculate_crop_emission_from_activity_data puisse accéder à methodology
            # On doit modifier calculate_feedstock_emission_kgco2eq pour accepter input_data
            # Pour l'instant, on passe None et on modifie calculate_crop_emission_from_activity_data pour utiliser input_data
            eec_kgco2eq = calculate_feedstock_emission_kgco2eq(
                feedstock,
                input_data.emission_factors.cultivation,
                input_data.emission_factors.cultivation,  # seeds_factors : utiliser les facteurs cultivation (peuvent contenir des facteurs de semences)
                [],  # n2o_cultivation_factors : non utilisé, les facteurs sont dans DEFAULT_CONSTANTS
                input_data.emission_factors.energy,
                input_data  # Passer input_data pour accès à methodology
            )
            
            # 2. Calculer l'énergie théorique produite en MJ à partir de ce feedstock (pour Sn)
            energy_theoretical_mj = feedstock_theoretical_energies[idx]
            
            # 3. Calculer Sn (fraction énergétique) basée sur l'énergie théorique
            if total_theoretical_energy_mj > 0:
                sn = energy_theoretical_mj / total_theoretical_energy_mj
            else:
                sn = 0.0
            
            # 4. Énergie réalisée associée à cet intrant : biométhane injecté × Sn
            if total_real_energy_mj > 0 and sn > 0:
                energy_real_mj_for_feedstock = total_real_energy_mj * sn
            else:
                energy_real_mj_for_feedstock = energy_theoretical_mj  # Fallback sur théorique
            
            # 5. Coefficient Eec en gCO₂eq/MJ (normalisé par l'énergie réalisée)
            if energy_real_mj_for_feedstock > 0:
                eec_coefficient_gco2eq_per_mj = (eec_kgco2eq * 1000.0) / energy_real_mj_for_feedstock
            else:
                eec_coefficient_gco2eq_per_mj = 0.0
            
            total_eec_kgco2eq += eec_kgco2eq
            
            feedstock_details.append({
                "feedstock_index": idx,
                "category_code": feedstock.category_code,
                "eec_kgco2eq": eec_kgco2eq,
                "eec_coefficient_gco2eq_per_mj": eec_coefficient_gco2eq_per_mj,
                "energy_produced_mj": energy_theoretical_mj,  # Conserver l'énergie théorique pour référence
                "is_crop": feedstock.crop_attributes is not None,
                "calculation_method": self._get_calculation_method(feedstock),
            })
        
        return {
            "total_kgco2eq": total_eec_kgco2eq,
            "by_feedstock": feedstock_details,
        }
    
    def _get_calculation_method(self, feedstock: FeedstockData) -> str:
        """Retourne la méthode de calcul utilisée"""
        if feedstock.crop_attributes is not None:
            return "calculated_from_activity"  # Culture : calcul interne
        if feedstock.upstream_emission_intensity_kgco2eq_per_tfm is not None:
            return "direct_value"  # Non-culture : valeur directe fournie
        return "zero"  # Pas de valeur fournie → 0
