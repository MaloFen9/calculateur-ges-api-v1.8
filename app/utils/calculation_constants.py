"""
Constantes centralisées pour les calculs GES
Toutes les constantes sont catégorisées et versionnées
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, Any
from enum import Enum


# ===== CATÉGORIES DE CONSTANTES =====

class ConstantCategory(str, Enum):
    """Catégories de constantes"""
    # Constantes physiques/chimiques
    PHYSICAL_PROPERTIES = "physical_properties"  # Propriétés des gaz, conversions
    GWP_VALUES = "gwp_values"  # Potentiels de réchauffement global
    
    # Facteurs d'émission (à charger depuis la base)
    EMISSION_FACTORS = "emission_factors"  # Facteurs d'émission (cultivation, energy, transport, site)
    
    # Valeurs par défaut (scénarios, technologies)
    DEFAULT_VALUES = "default_values"  # CH4 slip, fuites biogaz, etc.
    
    # Coefficients de calcul
    CALCULATION_COEFFICIENTS = "calculation_coefficients"  # Facteurs N2O, taux de conversion, etc.
    
    # Paramètres de scénarios
    SCENARIO_PARAMETERS = "scenario_parameters"  # Paramètres pour scénarios par défaut


# ===== FONCTION DE NORMALISATION CENTRALISÉE =====

def _normalize_code(code: str, replacements: Optional[Dict[str, str]] = None) -> str:
    """
    Normalise un code d'entrée de façon homogène
    
    Args:
        code: Code à normaliser
        replacements: Dictionnaire de remplacements supplémentaires (ex: {" ": "_", "-": "_"})
    
    Returns:
        Code normalisé (trim, lower, remplacements appliqués)
    
    Raises:
        ValueError: Si code est vide ou None
    """
    if not code:
        raise ValueError("Code ne peut pas être vide ou None")
    normalized = code.strip().lower()
    if replacements:
        for old, new in replacements.items():
            normalized = normalized.replace(old, new)
    return normalized


# ===== STRUCTURE DE MÉTADONNÉES =====

@dataclass(frozen=True)
class ConstantMetadata:
    """Métadonnées pour chaque constante"""
    source: str  # Ex: "RED II, 2021", "IPCC AR5", "JRC 2024"
    version: str  # Ex: "RED_II_2021", "AR5_100", "JRC_2024"
    source_url: Optional[str] = None
    valid_from: Optional[str] = None  # Date de validité
    valid_to: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None


# ===== 1. CONSTANTES PHYSIQUES/CHIMIQUES =====

@dataclass(frozen=True)
class PhysicalConstants:
    """Constantes physiques et chimiques"""
    
    # PCI du biométhane/CH4
    biomethane_lower_heating_value_mj_per_m3: float = 35.8  # MJ/m³ CH₄
    
    # Conversions
    mj_to_kwh: float = 0.277778
    
    # Propriétés CH4
    ch4_lhv_mj_per_kg: float = 50.0
    ch4_lhv_mj_per_m3: float = 35.8
    ch4_volumic_mass_kg_per_m3: float = 0.7173 # source : Air Liquide - Encyclopédie des gaz, 0°C, 1 atm
    
    # Propriétés CO2
    co2_volumic_mass_kg_per_m3: float = 1.9763 # source : Air Liquide - Encyclopédie des gaz, 0°C, 1 atm
    
    # Propriétés N2O
    n2o_volumic_mass_kg_per_m3: float = 1.978
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="IPCC, standards physiques",
        version="standard_2024",
        description="Propriétés physiques des gaz (conditions normales)"
    ))
    
    @property
    def ch4_lhv_kwh_per_kg(self) -> float:
        """LHV CH4 en kWh/kg"""
        return self.ch4_lhv_mj_per_kg * self.mj_to_kwh
    
    @property
    def ch4_lhv_kwh_per_m3(self) -> float:
        """LHV CH4 en kWh/m³"""
        return self.ch4_lhv_mj_per_m3 * self.mj_to_kwh


# ===== 2. VALEURS GWP =====

@dataclass(frozen=True)
class GWPConstants:
    """Potentiels de réchauffement global"""
    
    # AR4 (100 ans)
    ar4_100_ch4: float = 25.0
    ar4_100_n2o: float = 298.0
    
    # AR5 (100 ans)
    ar5_100_ch4: float = 28.0
    ar5_100_n2o: float = 265.0
    
    # AR6 (100 ans)
    ar6_100_ch4: float = 27.0
    ar6_100_n2o: float = 273.0
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="IPCC AR4/AR5/AR6",
        version="AR4_AR5_AR6_2024",
        description="Potentiels de réchauffement global selon différentes méthodes"
    ))
    
    def get_gwp_values(self, method: str = "AR6_100") -> Dict[str, float]:
        """
        Retourne les valeurs GWP selon la méthode
        
        Args:
            method: Méthode GWP ("AR4_100", "AR5_100", "AR6_100")
            
        Returns:
            Dictionnaire avec ch4 et n2o
        """
        method_normalized = _normalize_code(method)
        if method_normalized == "ar4_100":
            return {"ch4": self.ar4_100_ch4, "n2o": self.ar4_100_n2o, "co2": 1.0}
        elif method_normalized == "ar5_100":
            return {"ch4": self.ar5_100_ch4, "n2o": self.ar5_100_n2o, "co2": 1.0}
        elif method_normalized == "ar6_100":
            return {"ch4": self.ar6_100_ch4, "n2o": self.ar6_100_n2o, "co2": 1.0}
        else:
            raise ValueError(f"Méthode GWP non reconnue: {method}")


# ===== 3. FACTEURS D'ÉMISSION (référence, chargement depuis DB) =====

# Note: Les facteurs d'émission seront chargés depuis la base de données
# Cette structure définit uniquement les catégories et la structure

@dataclass(frozen=True)
class EmissionFactorReference:
    """Référence à un facteur d'émission (chargé depuis la DB)"""
    category: str  # "cultivation", "energy", "transport", "site"
    code: str  # Code unique du facteur
    metadata: ConstantMetadata


# ===== 4. VALEURS PAR DÉFAUT (scénarios, technologies) =====

@dataclass(frozen=True)
class DefaultValuesConstants:
    """Valeurs par défaut pour scénarios et technologies"""
    
    # ===== CONSTANTES CH4 SLIP PAR TECHNOLOGIE (source de vérité) =====
    # Source : JRC 2024
    CH4_SLIP_PSA: float = 3.0  # Pressure Swing Adsorption
    CH4_SLIP_WATER_SCRUBBING: float = 1.5  # Water scrubbing
    CH4_SLIP_ORGANIC_SOLVENTS: float = 0.1  # Absorption with organic solvents
    CH4_SLIP_AMINE_SCRUBBING: float = 0.1  # Amine scrubbing
    CH4_SLIP_MEMBRANE: float = 0.75  # Membrane separation
    
    # ===== CONSTANTES SCÉNARIOS FUITES BIOGAZ (source de vérité) =====
    # Source : ADEME (France), JRC, ISCC
    BIOGAS_LEAKS_BEST_PRACTICE_ADEME_FR: float = 0.3  # Best practice ADEME (France) - 0.3%
    BIOGAS_LEAKS_BEST_PRACTICE_JRC: float = 0.5  # Best practice JRC - 0.5%
    BIOGAS_LEAKS_STANDARD_ISCC: float = 1.0  # Standard ISCC - 1%
    
    # ===== DICTIONNAIRES (construits dynamiquement depuis les constantes) =====
    
    @property
    def ch4_slip_by_technology(self) -> Dict[str, float]:
        """
        Dictionnaire CH4 slip construit depuis les constantes individuelles
        
        Returns:
            Dictionnaire avec toutes les technologies et leurs alias
        """
        return {
            # Technologies principales
            "pressure_swing_adsorption": self.CH4_SLIP_PSA,
            "water_scrubbing": self.CH4_SLIP_WATER_SCRUBBING,
            "absorption_with_organic_solvents": self.CH4_SLIP_ORGANIC_SOLVENTS,
            "amine_scrubbing": self.CH4_SLIP_AMINE_SCRUBBING,
            "membrane_separation": self.CH4_SLIP_MEMBRANE,
            # Alias pour compatibilité
            "psa": self.CH4_SLIP_PSA,
            "membrane": self.CH4_SLIP_MEMBRANE,
            "organic_solvents": self.CH4_SLIP_ORGANIC_SOLVENTS,
        }
    
    @property
    def biogas_leaks_scenarios(self) -> Dict[str, float]:
        """
        Dictionnaire scénarios de fuites biogaz construit depuis les constantes individuelles
        
        Returns:
            Dictionnaire avec tous les scénarios
        """
        return {
            "best_practice_ademe_fr": self.BIOGAS_LEAKS_BEST_PRACTICE_ADEME_FR,
            "best_practice_jrc": self.BIOGAS_LEAKS_BEST_PRACTICE_JRC,
            "standard_iscc": self.BIOGAS_LEAKS_STANDARD_ISCC,
        }
    
    # Facteurs d'émission pour l'autoconsommation de biogaz
    # Source : Solid and gaseous bioenergy pathways: input values and GHG emissions, JRC, 2017
    
    # Chaudière (BOILER)
    boiler_thermal_efficiency: float = 0.90  # MJheat/MJgas (90%)
    boiler_unburned_ch4_g_per_mjheat: float = 0.0028  # g CH4/MJheat
    boiler_unburned_n2o_g_per_mjheat: float = 0.00112  # g N2O/MJheat
    
    # Cogénération (CHP)
    chp_unburned_ch4_percent: float = 0.017  # 1.7% du CH4 dans le biogaz consommé
    chp_unburned_n2o_g_per_mjbiogas: float = 0.00141  # g N2O/MJbiogas
    
    # Valeur par défaut pour le % CH4 dans le biogaz
    # Source : Valeur standard pour biogaz agricole
    biogas_default_ch4_content_percent: float = 60.0  # 60% CH4 dans le biogaz (valeur par défaut)
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="JRC 2024, ADEME, ISCC",
        version="JRC_2024",
        description="Valeurs par défaut pour technologies et scénarios"
    ))
    
    def get_ch4_slip_percent(self, technology_code: str, strict: bool = True) -> float:
        """
        Retourne la valeur par défaut du CH4 slip selon la technologie
        
        Args:
            technology_code: Code de la technologie d'épuration
            strict: Si True, lève une exception si non trouvé. Si False, retourne 0.0
        
        Returns:
            Pourcentage de CH4 slip par défaut (%)
            
        Raises:
            TechnologyNotFoundError: Si la technologie n'est pas reconnue et strict=True
        """
        code_normalized = _normalize_code(technology_code, {" ": "_", "-": "_"})
        
        if code_normalized in self.ch4_slip_by_technology:
            return self.ch4_slip_by_technology[code_normalized]
        
        if strict:
            raise TechnologyNotFoundError(
                f"Technologie d'épuration non reconnue: {technology_code}. "
                f"Technologies supportées: {list(self.ch4_slip_by_technology.keys())}"
            )
        return 0.0
    
    def get_biogas_leaks_percent(self, scenario_code: str, strict: bool = True) -> float:
        """
        Retourne la valeur de fuites biogaz selon le scénario
        
        Args:
            scenario_code: Code du scénario
            strict: Si True, lève une exception si non trouvé. Si False, retourne 0.0
        
        Returns:
            Pourcentage de fuites (%)
            
        Raises:
            ScenarioNotFoundError: Si le scénario n'est pas reconnu et strict=True
        """
        scenario_normalized = _normalize_code(scenario_code)
        
        if scenario_normalized in self.biogas_leaks_scenarios:
            return self.biogas_leaks_scenarios[scenario_normalized]
        
        if strict:
            raise ScenarioNotFoundError(
                f"Scénario de fuites biogaz non reconnu: {scenario_code}. "
                f"Scénarios supportés: {list(self.biogas_leaks_scenarios.keys())}"
            )
        return 0.0


# ===== 5. COEFFICIENTS DE CALCUL =====

@dataclass(frozen=True)
class CalculationCoefficientsConstants:
    """Coefficients utilisés dans les calculs"""
    
    # Facteurs N2O (IPCC Guidelines)
    n2o_direct_emission_factor: float = 0.01  # kg N2O-N / kg N appliqué
    n2o_indirect_nh3_factor: float = 0.01  # kg N2O-N / kg NH3 volatilisé
    n2o_indirect_no3_factor: float = 0.0075  # kg N2O-N / kg NO3 lixivié
    
    # Facteur d'émission pour le retournement de prairies permanentes (El)
    grassland_destruction_ef_kgco2eq_per_ha: float = 4150.0  # 4.15 tCO₂eq/ha = 4150 kgCO₂eq/ha
    
    # Facteur de crédit carbone pour les effluents d'élevage (Esca)
    effluent_carbon_credit_kgco2eq_per_ton_om: float = 54.0 / 0.07  # 771.43 kgCO₂eq/tonne de matière organique
    
    # Facteurs d'émission énergétiques par défaut (EP - Émissions du site)
    # Source : RED II, DBFZ 2016
    electricity_emission_factor_default_gco2eq_per_kwh: float = 74.0  # gCO₂eq/kWh (France RED)
    natural_gas_emission_factor_default_gco2eq_per_mj: float = 80.0  # gCO₂eq/MJ (RED)
    wood_chips_emission_factor_default_gco2eq_per_mj: float = 0.43  # gCO₂eq/MJ (DBFZ, Handreichung Biomethan, 2016)
    
    # Facteurs de calcul digestat CH4 (EP)
    # Source : JRC 2017, JRC 2024
    digestate_quantity_estimation_factor: float = 0.85  # 85% de la masse des intrants
    digestate_liquid_fraction: float = 0.85  # 85% phase liquide après séparation
    digestate_solid_fraction: float = 0.15  # 15% phase solide après séparation
    
    # Facteurs de correction température pour RMP digestat CH4
    # Source : JRC 2024 - "Methane emissions in the biogas and biomethane supply chain"
    rmp_temperature_factor_below_20c: float = 0.25  # Température < 20°C
    rmp_temperature_factor_above_20c: float = 0.75  # Température >= 20°C

    # Part du PMR émise par le digestat SOLIDE stocké : le MCF du stockage solide
    # en zone tempérée, sans paramètre de température (NEO-DEM-100). Les facteurs
    # de température ci-dessus ne portent que sur le stockage liquide.
    # Source : GIEC 2019, vol. 4 (AFOLU), chap. 10, tableau 10.17, zone tempérée
    digestate_solid_rmp_emission_fraction: float = 0.04

    # Part du PMR émise par le digestat LIQUIDE quand le PMR est mesuré à 20 °C
    # sur 60 jours (NEO-DEM-102) : tout le potentiel exprimé, sans température.
    digestate_liquid_rmp_20c_60d_emission_fraction: float = 1.0
    
    # Taux d'émissions CH4 résiduelles digestat (méthode "default")
    # Source : JRC 2017 - "Solid and gaseous bioenergy pathways: input values and GHG emissions"
    digestate_ch4_emission_rate_hrt_above_100: float = 0.014  # 1.4% si HRT > 100 jours ou post-digesteur
    digestate_ch4_emission_rate_crops: float = 0.022  # 2.2% pour cultures
    digestate_ch4_emission_rate_manure: float = 0.10  # 10% pour effluents d'élevage
    digestate_ch4_emission_rate_biowaste: float = 0.025  # 2.5% pour autres biodéchets
    
    # Facteurs de transport par défaut (ETD - Transport des matières premières)
    # Source : Valeurs standard pour transport routier
    transport_diesel_consumption_loaded_l_per_km: float = 0.49  # Consommation diesel camion chargé (l/km)
    transport_diesel_consumption_empty_l_per_km: float = 0.25  # Consommation diesel camion vide (l/km)
    transport_truck_payload_tons: float = 27.0  # Payload camion standard (tonnes)
    transport_diesel_emission_factor_kgco2eq_per_l: float = 3.14  # Facteur d'émission diesel (kgCO₂eq/l) - ISCC 205
    
    # Valeur de référence combustible fossile RED II (EU)
    # Source : RED II Annexe V, comparateur fossile pour biométhane (chauffage)
    fossil_fuel_reference_gco2eq_per_mj: float = 80.0  # gCO₂eq/MJ

    # Facteur d'émission électricité agricole par défaut (EEC)
    # Source : Valeur standard pour électricité agricole (France RED)
    agriculture_electricity_emission_factor_default_kgco2eq_per_kwh: float = 0.074  # kgCO₂eq/kWh
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="IPCC Guidelines, RED II, JRC 2017, JRC 2024, DBFZ 2016, ISCC 205",
        version="IPCC_2019_RED_II_2021_JRC_2024",
        description="Coefficients pour calculs d'émissions N2O, changement d'affectation des terres, crédits carbone, émissions du site (EP), et transport (ETD)"
    ))


# ===== 6. FACTEURS N2O DIGESTAT =====

@dataclass(frozen=True)
class DigestateN2OFactorsConstants:
    """Facteurs d'émission N2O pour le stockage du digestat"""
    
    # Facteur de conversion massique N → N2O
    # Source : Masse molaire N2O = 44, 2N = 28
    n2o_molar_conversion_factor: float = 44.0 / 28.0  # 1.5714
    
    # Facteurs d'émission N2O directs par type de stockage
    # Source : Guidebook EMEP/EEA 2019 (chap. 3.B Manure management), Table 3.8
    # Unités : kg N-N2O / kg TAN (avant conversion massique)
    n2o_direct_ef_by_storage_type: Dict[str, float] = field(default_factory=lambda: {
        # Phase liquide
        "open_without_crust": 0.0,
        "open_with_crust": 0.01,  # 1% avec croûte
        "open_with_straw": 0.0,
        "open_with_pellets": 0.0,
        "covered_floating_plastic": 0.0,
        "covered_tent_no_crust": 0.0,
        "covered_tent_with_crust": 0.01,  # 1% avec croûte
        "covered_concrete_no_crust": 0.0,
        "covered_concrete_with_crust": 0.01,  # 1% avec croûte
        # Phase solide
        "solid_open_standard": 0.02,  # 2% TAN
        "solid_open_with_additives": 0.01,  # 1% TAN (2% × 50% abattement selon IPCC 2019)
        # Stockage fermé
        "closed_gas_tight": 0.0,
    })
    
    # Facteurs d'émission N2O indirects via NH3 par type de stockage
    # Source : Calculé à partir des valeurs de la base de données Neometh
    # Unités : kg N-N2O / kg N (azote total)
    n2o_indirect_nh3_ef_by_storage_type: Dict[str, float] = field(default_factory=lambda: {
        # Phase liquide
        "open_without_crust": 0.0015,  # 0.15% N
        "open_with_crust": 0.000825,  # 0.0825% N
        "open_with_straw": 0.0003,  # 0.03% N
        "open_with_pellets": 0.000225,  # 0.0225% N
        "covered_floating_plastic": 0.000225,  # 0.0225% N
        "covered_tent_no_crust": 0.00015,  # 0.015% N
        "covered_tent_with_crust": 0.00015,  # 0.015% N
        "covered_concrete_no_crust": 0.00015,  # 0.015% N
        "covered_concrete_with_crust": 0.00015,  # 0.015% N
        # Phase solide
        "solid_open_standard": 0.00192,  # 0.192% N
        "solid_open_with_additives": 0.00192,  # 0.192% N
        # Stockage fermé
        "closed_gas_tight": 0.0,
    })
    
    # Facteurs d'émission N2O indirects via lixiviation
    # Source : Justification technique (stockages étanches au sol)
    # Unités : kg N-N2O / kg N
    n2o_indirect_leaching_ef: float = 0.0  # Pas d'émissions par lixiviation pour le stockage digestat
    
    # Constantes de calcul
    # Source : JRC, "Solid and gaseous bioenergy pathways: input values and GHG emissions", 2017
    n_loss_in_digester_percent: float = 0.06  # 6% de perte d'azote dans le digesteur
    
    # Répartition de l'azote entre phases liquide et solide après séparation
    # Source : Nutrient Recovery by Biogas Digestate Processing, IEA Bioenergy
    nitrogen_liquid_fraction: float = 0.70  # 70% de l'azote total dans la phase liquide
    nitrogen_solid_fraction: float = 0.30  # 30% de l'azote total dans la phase solide
    
    # Répartition du TAN entre phases liquide et solide après séparation
    # Source : Nutrient Recovery by Biogas Digestate Processing, IEA Bioenergy
    tan_liquid_fraction: float = 0.75  # 75% du TAN total dans la phase liquide
    tan_solid_fraction: float = 0.25  # 25% du TAN total dans la phase solide
    
    # Proportion de TAN (Total Ammoniacal Nitrogen) dans l'azote total
    # Source : Guidebook EMEP/EEA 2019 (chap. 3.B Manure management), Table 3.8
    tan_fraction: float = 0.60  # 60% de TAN dans l'azote total
    
    # Facteurs d'émission pour la volatilisation NH3 (en %TAN)
    # Source : EMEP/EEA Guidebook 2019, Table 3.9 "Dairy cattle"
    ef_nh3_volatilization_liquid: float = 0.25  # 25% du TAN se volatilise en NH3 (phase liquide)
    ef_nh3_volatilization_solid: float = 0.32  # 32% du TAN se volatilise en NH3 (phase solide)
    
    # Facteur d'émission pour la conversion NH3 → N2O (EF4)
    # Source : IPCC 2019, Chapter 11
    ef4_nh3_to_n2o: float = 0.01  # 1% du N-NH3 se convertit en N-N2O
    
    # Facteurs d'abattement NH3 selon le type de stockage
    # Source : Guide sur le biogaz, FNR 2010, Tableau 10.5
    # Applicable uniquement à la phase liquide
    nh3_abatement_factor_by_storage_type: Dict[str, float] = field(default_factory=lambda: {
        "open_without_crust": 1.0,  # Pas de réduction
        "open_with_crust": 0.55,  # Réduction de 45%
        "open_with_straw": 0.20,  # Réduction de 80%
        "open_with_pellets": 0.15,  # Réduction de 85%
        "covered_floating_plastic": 0.15,  # Réduction de 85%
        "covered_tent_no_crust": 0.10,  # Réduction de 90%
        "covered_tent_with_crust": 0.10,  # Réduction de 90%
        "covered_concrete_no_crust": 0.10,  # Réduction de 90%
        "covered_concrete_with_crust": 0.10,  # Réduction de 90%
        "closed_gas_tight": 0.0,  # Réduction de 100%
    })
    
    # Note : L'abattement N2O direct pour la phase solide avec additifs (50% selon IPCC 2019 Chapter 10, Table 10.21)
    # est déjà intégré dans la valeur de "solid_open_with_additives" (0.01 = 0.02 × 0.5)
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="Guidebook EMEP/EEA 2019 (base 2% TAN) + IPCC 2019 Chapter 10 Table 10.21 (abattement 50% pour additifs)",
        version="EMEP_EEA_2019_IPCC_2019",
        description="Facteurs d'émission N2O pour le stockage du digestat. solid_open_with_additives = 0.01 (2% × 50% abattement)"
    ))
    
    def get_n2o_direct_ef(self, storage_type_code: str, is_solid_with_additives: bool = False) -> float:
        """
        Récupère le facteur d'émission N2O direct selon le type de stockage
        
        Args:
            storage_type_code: Code du type de stockage
            is_solid_with_additives: Paramètre conservé pour compatibilité mais non utilisé
                (la valeur avec abattement est directement dans le dictionnaire pour "solid_open_with_additives")
            
        Returns:
            Facteur d'émission N2O direct (kg N-N2O / kg TAN)
        """
        code_normalized = _normalize_code(storage_type_code)
        return self.n2o_direct_ef_by_storage_type.get(code_normalized, 0.01)
    
    def get_n2o_indirect_nh3_ef(self, storage_type_code: str, is_solid: bool = False, strict: bool = True) -> float:
        """
        Récupère le facteur d'émission N2O indirect via NH3 selon le type de stockage
        
        Args:
            storage_type_code: Code du type de stockage
            is_solid: True si phase solide, False si phase liquide
            strict: Si True, lève une exception si non trouvé. Si False, retourne valeur par défaut
        
        Returns:
            Facteur d'émission N2O indirect via NH3 (kg N-N2O / kg N)
        
        Raises:
            ConstantNotFoundError: Si le type de stockage n'est pas reconnu et strict=True
        """
        code_normalized = _normalize_code(storage_type_code)
        
        # Solid phase: try direct lookup first, then fall back to substring matching
        if is_solid:
            if code_normalized in self.n2o_indirect_nh3_ef_by_storage_type:
                key = code_normalized
            elif "standard" in code_normalized or "open" in code_normalized:
                key = "solid_open_standard"
            elif "additives" in code_normalized:
                key = "solid_open_with_additives"
            else:
                key = "solid_open_standard"  # Fallback
            
            ef = self.n2o_indirect_nh3_ef_by_storage_type.get(key)
            if ef is None:
                if strict:
                    raise ConstantNotFoundError(
                        f"Type de stockage solide non reconnu: {storage_type_code}"
                    )
                return 0.00192  # Valeur par défaut
            return ef
        
        # Phase liquide : utiliser le mapping direct
        ef = self.n2o_indirect_nh3_ef_by_storage_type.get(code_normalized)
        if ef is None:
            if strict:
                raise ConstantNotFoundError(
                    f"Type de stockage liquide non reconnu: {storage_type_code}. "
                    f"Types supportés: {list(self.n2o_indirect_nh3_ef_by_storage_type.keys())}"
                )
            return 0.0015  # Valeur par défaut
        return ef
    
    def get_n2o_indirect_leaching_ef(self, storage_type_code: Optional[str] = None) -> float:
        """
        Récupère le facteur d'émission N2O indirect via lixiviation
        
        Args:
            storage_type_code: Code du type de stockage (optionnel, non utilisé)
            
        Returns:
            Facteur d'émission N2O indirect via lixiviation (kg N-N2O / kg N)
        """
        return self.n2o_indirect_leaching_ef


# ===== 6. FACTEURS D'ÉMISSION SEMENCES =====

@dataclass(frozen=True)
class SeedsEmissionFactorsConstants:
    """Facteurs d'émission pour les semences par type de culture"""
    
    # Facteurs d'émission (gCO2eq/kg de semences)
    # Source: Annex IX to Implementing Regulation (EU) 2022/996-1005 (RED)
    seeds_ef_gco2eq_per_kg_by_crop_type: Dict[str, float] = field(default_factory=lambda: {
        "maize": 310.6,
        "wheat": 283.9,
        "sugarbeet": 3651.7,
        "rapeseed": 756.5,
        "barley": 310.6,
        "rye": 312.1,
        "sunflower": 756.5,
        "triticale": 300.2,
        # Valeur par défaut (maize)
        "default": 310.6,
    })
    
    # Consommation unitaire par défaut (kg/ha)
    # Source: Kafka, L., Reimann, F., Graser, G., & Menrad, K. (2025)
    seeds_consumption_kg_per_ha_by_crop_type: Dict[str, float] = field(default_factory=lambda: {
        "maize": 36.0,
        "wheat": 250.0,
        "sugarbeet": 1.92,
        "rapeseed": 5.67,
        "barley": 206.0,
        "rye": 199.0,
        "sunflower": 4.725,
        "triticale": 225.0,
        # Valeur par défaut (maize)
        "default": 36.0,
    })
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="Annex IX to Implementing Regulation (EU) 2022/996-1005 (RED), Kafka et al. (2025)",
        version="EU_2022_996",
        description="Facteurs d'émission et consommation par défaut pour les semences"
    ))
    
    def get_seeds_ef_gco2eq_per_kg(self, crop_type: str, strict: bool = False) -> float:
        """
        Retourne le facteur d'émission pour les semences selon le type de culture
        
        Args:
            crop_type: Type de culture (ex: "maize", "wheat", "sunflower")
            strict: Si True, lève une exception si non trouvé. Si False, retourne valeur par défaut
        
        Returns:
            Facteur d'émission en gCO2eq/kg
        
        Raises:
            CropTypeNotFoundError: Si le type de culture n'est pas reconnu et strict=True
        """
        crop_type_normalized = _normalize_code(crop_type)
        ef = self.seeds_ef_gco2eq_per_kg_by_crop_type.get(crop_type_normalized)
        
        if ef is None:
            if strict:
                raise CropTypeNotFoundError(
                    f"Type de culture non reconnu: {crop_type}. "
                    f"Types supportés: {list(self.seeds_ef_gco2eq_per_kg_by_crop_type.keys())}"
                )
            return self.seeds_ef_gco2eq_per_kg_by_crop_type["default"]
        return ef
    
    def get_seeds_consumption_kg_per_ha(self, crop_type: str, strict: bool = False) -> float:
        """
        Retourne la consommation unitaire par défaut selon le type de culture
        
        Args:
            crop_type: Type de culture (ex: "maize", "wheat", "sunflower")
            strict: Si True, lève une exception si non trouvé. Si False, retourne valeur par défaut
        
        Returns:
            Consommation en kg/ha
        
        Raises:
            CropTypeNotFoundError: Si le type de culture n'est pas reconnu et strict=True
        """
        crop_type_normalized = _normalize_code(crop_type)
        consumption = self.seeds_consumption_kg_per_ha_by_crop_type.get(crop_type_normalized)
        
        if consumption is None:
            if strict:
                raise CropTypeNotFoundError(
                    f"Type de culture non reconnu: {crop_type}. "
                    f"Types supportés: {list(self.seeds_consumption_kg_per_ha_by_crop_type.keys())}"
                )
            return self.seeds_consumption_kg_per_ha_by_crop_type["default"]
        return consumption


# ===== 7. FACTEURS D'ÉMISSION FERTILISANTS DE SYNTHÈSE =====

@dataclass(frozen=True)
class SyntheticFertilizerEmissionFactorsConstants:
    """
    Facteurs d'émission pour les fertilisants de synthèse (émissions brutes)
    Source: Annex IX to Implementing Regulation (EU) 2022/996-1005 (RED)
    
    Les émissions sont fournies séparément pour CO2, CH4 et N2O (en g/kg)
    Les GWP sont appliqués dans le calcul selon la méthodologie choisie (AR5_100 par défaut)
    """
    
    # Structure : {type: {"co2": gCO2/kg, "ch4": gCH4/kg, "n2o": gN2O/kg}}
    # Unités selon le type : kg N pour azotés, kg P₂O₅ pour phosphorés, kg K₂O pour potassiques, kg NPK pour composés
    fertilizer_emissions_by_type: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        # Synthetic N-fertilisers (kg N)
        "ammonium_nitrate": {
            "co2": 2671.0,  # gCO2/kg N
            "ch4": 6.9,      # gCH4/kg N
            "n2o": 2.1       # gN2O/kg N
        },
        "ammonium_nitrate_variant": {
            "co2": 2561.0,  # gCO2/kg N
            "ch4": 8.9,      # gCH4/kg N
            "n2o": 1.3       # gN2O/kg N
        },
        "ammonium_sulfate": {
            "co2": 2560.0,
            "ch4": 6.5,
            "n2o": 0.0
        },
        "anhydrous_ammonia": {
            "co2": 2662.0,
            "ch4": 6.8,
            "n2o": 0.0
        },
        "calcium_ammonium_nitrate": {
            "co2": 2863.0,
            "ch4": 7.3,
            "n2o": 2.1
        },
        "calcium_nitrate": {
            "co2": 2653.0,
            "ch4": 7.0,
            "n2o": 5.1
        },
        "urea": {
            "co2": 1703.0,
            "ch4": 9.3,
            "n2o": 0.0
        },
        "urea_ammonium_nitrate": {
            "co2": 2182.0,
            "ch4": 7.5,
            "n2o": 1.1
        },
        
        # Organic N-fertilisers (kg N)
        "digestate_or_composting": {
            "co2": 0.0,
            "ch4": 0.0,
            "n2o": 0.0
        },
        
        # P2O5-fertilisers (kg P2O5)
        "triple_superphosphate": {
            "co2": 517.0,   # gCO2/kg P2O5
            "ch4": 0.9,      # gCH4/kg P2O5
            "n2o": 0.0       # gN2O/kg P2O5
        },
        "rock_phosphate": {
            "co2": 95.0,
            "ch4": 0.0,
            "n2o": 0.0
        },
        "mono_ammonium_phosphate": {
            "co2": 967.0,
            "ch4": 2.5,
            "n2o": 0.0
        },
        "di_ammonium_phosphate": {
            "co2": 1459.0,
            "ch4": 3.7,
            "n2o": 0.0
        },
        
        # K2O-fertilisers (kg K2O)
        "muriate_of_potash": {
            "co2": 409.0,   # gCO2/kg K2O
            "ch4": 0.17,    # gCH4/kg K2O (corrigé selon Annex IX)
            "n2o": 0.0       # gN2O/kg K2O
        },
        
        # Other fertilisers (kg)
        "npk_15_15_15": {
            "co2": 4261.0,  # gCO2/kg NPK
            "ch4": 10.0,     # gCH4/kg NPK
            "n2o": 1.7       # gN2O/kg NPK
        },
        "mgo": {
            "co2": 769.0,
            "ch4": 0.0,
            "n2o": 0.0
        },
        "sodium_fertiliser": {
            "co2": 1620.0,
            "ch4": 0.0,
            "n2o": 0.0
        }
    })
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="Annex IX to Implementing Regulation (EU) 2022/996-1005 (RED)",
        version="EU_2022_996",
        description="Facteurs d'émission bruts (CO2, CH4, N2O) pour les fertilisants de synthèse (production)"
    ))
    
    def get_fertilizer_emissions(self, fertilizer_type: str, strict: bool = True) -> Dict[str, float]:
        """
        Retourne les émissions brutes (CO2, CH4, N2O) pour un fertilisant de synthèse
        
        Args:
            fertilizer_type: Type de fertilisant (ex: "urea", "ammonium_nitrate", "triple_superphosphate", "muriate_of_potash")
            strict: Si True, lève une exception si non trouvé. Si False, retourne {"co2": 0.0, "ch4": 0.0, "n2o": 0.0}
        
        Returns:
            Dictionnaire avec "co2", "ch4", "n2o" en g/kg (dans l'unité du facteur)
        
        Raises:
            FertilizerTypeNotFoundError: Si le type de fertilisant n'est pas reconnu et strict=True
        """
        fertilizer_type_normalized = _normalize_code(fertilizer_type, {" ": "_"})
        emissions = self.fertilizer_emissions_by_type.get(fertilizer_type_normalized)
        
        if emissions is None:
            if strict:
                raise FertilizerTypeNotFoundError(
                    f"Type de fertilisant non reconnu: {fertilizer_type}. "
                    f"Types supportés: {list(self.fertilizer_emissions_by_type.keys())}"
                )
            return {"co2": 0.0, "ch4": 0.0, "n2o": 0.0}
        return emissions


# ===== 8. FACTEURS D'ÉMISSION PRODUITS PHYTOSANITAIRES =====

@dataclass(frozen=True)
class PhytosanitaryProductEmissionFactorsConstants:
    """Facteurs d'émission pour les produits phytosanitaires (PPP)"""
    
    # Facteurs d'émission (kgCO2eq/kg de produit)
    # Source: ISCC 205, v4.1, 2024: Ecoinvent v. 3.9.1 2022
    ppp_ef_kgco2eq_per_kg_by_type: Dict[str, float] = field(default_factory=lambda: {
        "glyphosate": 11.691,  # ISCC 205, v4.1, 2024: Ecoinvent v. 3.9.1 2022: market for glyphosate (GLO)
        # Valeur par défaut (moyenne estimée pour produits phytosanitaires)
        "default": 10.0,
    })
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="ISCC 205, v4.1, 2024: Ecoinvent v. 3.9.1 2022",
        version="ISCC_205_v4.1_2024",
        description="Facteurs d'émission pour les produits phytosanitaires (production)"
    ))
    
    def get_ppp_ef_kgco2eq_per_kg(self, ppp_type: str, strict: bool = False) -> float:
        """
        Retourne le facteur d'émission pour un produit phytosanitaire
        
        Args:
            ppp_type: Type de produit phytosanitaire (ex: "glyphosate")
            strict: Si True, lève une exception si non trouvé. Si False, retourne valeur par défaut
        
        Returns:
            Facteur d'émission en kgCO2eq/kg
        
        Raises:
            ConstantNotFoundError: Si le type de produit n'est pas reconnu et strict=True
        """
        ppp_type_normalized = _normalize_code(ppp_type, {" ": "_"})
        ef = self.ppp_ef_kgco2eq_per_kg_by_type.get(ppp_type_normalized)
        
        if ef is None:
            if strict:
                raise ConstantNotFoundError(
                    f"Type de produit phytosanitaire non reconnu: {ppp_type}. "
                    f"Types supportés: {list(self.ppp_ef_kgco2eq_per_kg_by_type.keys())}"
                )
            return self.ppp_ef_kgco2eq_per_kg_by_type["default"]
        return ef


# ===== 9. FACTEURS D'ÉMISSION N2O CULTIVATION =====

@dataclass(frozen=True)
class N2OCultivationFactorsConstants:
    """Facteurs d'émission N2O pour les cultures (émissions au champ)"""
    
    # Facteurs d'émission N2O direct (kgN2O-N/kgN appliqué)
    # Source: IPCC (2019), Chapter 11 - Tier 1
    n2o_direct_ef_chemical_kg_n2o_n_per_kg_n: float = 0.010  # EF1, default, pour N_synt (fertilisants chimiques)
    n2o_direct_ef_organic_kg_n2o_n_per_kg_n: float = 0.006  # EF1, other N inputs, pour N_org (fertilisants organiques)
    
    # Facteurs d'émission N2O indirect NH3 (kgN2O-N/kgN volatilisé)
    # Source: IPCC (2019), Chapter 11 - Tier 1
    n2o_indirect_nh3_ef_kg_n2o_n_per_kg_n: float = 0.010  # EF4, Emission factor atmospheric deposition
    
    # Facteurs d'émission N2O indirect leaching (kgN2O-N/kgN lessivé)
    # Source: IPCC (2019), Chapter 11 - Tier 1
    n2o_indirect_leaching_ef_kg_n2o_n_per_kg_n: float = 0.011  # EF5, Emission factor leaching/runoff (NO3-)
    
    # Fractions de volatilisation NH3 pour fertilisants chimiques et organiques
    # Source: IPCC (2019), Chapter 11 - Tier 1
    nh3_fraction_chemical: float = 0.11  # Frac_GASF, 11% pour fertilisants chimiques (N_synt)
    nh3_fraction_organic: float = 0.21  # Frac_GASM, 21% pour fertilisants organiques (N_org)
    
    # Fraction de lessivage par défaut
    # Source: IPCC (2019), Chapter 11 - Tier 1
    leaching_fraction_default: float = 0.24  # Frac_LEACH, 24% pour N_synt et N_org
    
    metadata: ConstantMetadata = field(default_factory=lambda: ConstantMetadata(
        source="IPCC Guidelines 2019, Chapitre 11",
        version="IPCC_2019",
        description="Facteurs d'émission N2O pour les cultures (direct, indirect NH3, indirect leaching)"
    ))


# ===== REGISTRE CENTRAL DES CONSTANTES =====

@dataclass
class CalculationConstants:
    """Registre central de toutes les constantes"""
    
    physical: PhysicalConstants
    gwp: GWPConstants
    default_values: DefaultValuesConstants
    calculation_coefficients: CalculationCoefficientsConstants
    digestate_n2o_factors: DigestateN2OFactorsConstants
    seeds_emission_factors: SeedsEmissionFactorsConstants
    synthetic_fertilizer_emission_factors: SyntheticFertilizerEmissionFactorsConstants
    phytosanitary_product_emission_factors: PhytosanitaryProductEmissionFactorsConstants
    n2o_cultivation_factors: N2OCultivationFactorsConstants
    
    # Facteurs d'émission (chargés dynamiquement depuis la DB)
    # Sera rempli par EmissionFactorService
    emission_factors: Optional[Dict[str, Any]] = None
    
    def get_gwp(self, method: str = "AR6_100") -> Dict[str, float]:
        """Retourne les valeurs GWP selon la méthode"""
        return self.gwp.get_gwp_values(method)
    
    def convert_ch4_m3_to_kg(self, ch4_volume_m3: float) -> float:
        """
        Convertit un volume de CH₄ (m³) en masse (kg)
        
        Args:
            ch4_volume_m3: Volume de CH₄ en m³ (conditions normales)
            
        Returns:
            Masse de CH₄ en kg
        """
        return ch4_volume_m3 * self.physical.ch4_volumic_mass_kg_per_m3
    
    def convert_ch4_kg_to_co2eq(self, ch4_mass_kg: float, gwp_method: str = "AR6_100") -> float:
        """
        Convertit une masse de CH₄ (kg) en équivalent CO₂ (kg CO₂eq)
        
        Args:
            ch4_mass_kg: Masse de CH₄ en kg
            gwp_method: Méthode GWP à utiliser ("AR4_100", "AR5_100", "AR6_100")
            
        Returns:
            Équivalent CO₂ en kg CO₂eq
        """
        gwp_values = self.get_gwp(gwp_method)
        return ch4_mass_kg * gwp_values["ch4"]
    
    def convert_n2o_kg_to_co2eq(self, n2o_mass_kg: float, gwp_method: str = "AR6_100") -> float:
        """
        Convertit une masse de N₂O (kg) en équivalent CO₂ (kg CO₂eq)
        
        Args:
            n2o_mass_kg: Masse de N₂O en kg
            gwp_method: Méthode GWP à utiliser ("AR4_100", "AR5_100", "AR6_100")
            
        Returns:
            Équivalent CO₂ en kg CO₂eq
        """
        gwp_values = self.get_gwp(gwp_method)
        return n2o_mass_kg * gwp_values["n2o"]


# ===== INSTANCE PAR DÉFAUT =====

DEFAULT_CONSTANTS = CalculationConstants(
    physical=PhysicalConstants(),
    gwp=GWPConstants(),
    default_values=DefaultValuesConstants(),
    calculation_coefficients=CalculationCoefficientsConstants(),
    digestate_n2o_factors=DigestateN2OFactorsConstants(),
    seeds_emission_factors=SeedsEmissionFactorsConstants(),
    synthetic_fertilizer_emission_factors=SyntheticFertilizerEmissionFactorsConstants(),
    phytosanitary_product_emission_factors=PhytosanitaryProductEmissionFactorsConstants(),
    n2o_cultivation_factors=N2OCultivationFactorsConstants()
)


# ===== EXCEPTIONS TYPÉES =====

class ConstantNotFoundError(ValueError):
    """Exception levée quand une constante n'est pas trouvée"""
    pass


class TechnologyNotFoundError(ConstantNotFoundError):
    """Exception levée quand une technologie n'est pas reconnue"""
    pass


class FertilizerTypeNotFoundError(ConstantNotFoundError):
    """Exception levée quand un type de fertilisant n'est pas reconnu"""
    pass


class CropTypeNotFoundError(ConstantNotFoundError):
    """Exception levée quand un type de culture n'est pas reconnu"""
    pass


class ScenarioNotFoundError(ConstantNotFoundError):
    """Exception levée quand un scénario n'est pas reconnu"""
    pass


# ===== DATACLASSES POUR COMPATIBILITÉ (niveau module) =====

@dataclass(frozen=True)
class GasProperties:
    """Propriétés d'un gaz (utilisé par get_gas_properties)"""
    lhv_mj_per_kg: float
    lhv_mj_per_m3: float
    lhv_kwh_per_kg: float
    lhv_kwh_per_m3: float
    volumic_mass_kg_per_m3: float


@dataclass(frozen=True)
class GWPValues:
    """Valeurs GWP (utilisé par get_gwp)"""
    co2: float
    ch4: float
    n2o: float


# ===== FONCTIONS UTILITAIRES =====
# Helpers stables utilisés par le moteur de calcul et les couches d'appel

def get_gas_properties(gas_name: str) -> GasProperties:
    """
    Récupère les propriétés physiques d'un gaz par son nom.
    
    Args:
        gas_name: Nom du gaz ("CH4", "CO2", "N2O")
        
    Returns:
        Objet GasProperties avec les propriétés du gaz
    """
    constants = DEFAULT_CONSTANTS.physical
    gas_upper = gas_name.upper()
    
    if gas_upper == "CH4":
        return GasProperties(
            lhv_mj_per_kg=constants.ch4_lhv_mj_per_kg,
            lhv_mj_per_m3=constants.ch4_lhv_mj_per_m3,
            lhv_kwh_per_kg=constants.ch4_lhv_kwh_per_kg,
            lhv_kwh_per_m3=constants.ch4_lhv_kwh_per_m3,
            volumic_mass_kg_per_m3=constants.ch4_volumic_mass_kg_per_m3
        )
    elif gas_upper == "CO2":
        return GasProperties(
            lhv_mj_per_kg=0.0,
            lhv_mj_per_m3=0.0,
            lhv_kwh_per_kg=0.0,
            lhv_kwh_per_m3=0.0,
            volumic_mass_kg_per_m3=constants.co2_volumic_mass_kg_per_m3
        )
    elif gas_upper == "N2O":
        return GasProperties(
            lhv_mj_per_kg=0.0,
            lhv_mj_per_m3=0.0,
            lhv_kwh_per_kg=0.0,
            lhv_kwh_per_m3=0.0,
            volumic_mass_kg_per_m3=constants.n2o_volumic_mass_kg_per_m3
        )
    else:
        raise KeyError(f"Gaz non reconnu: {gas_name}")


def get_gwp(method: str = "AR6_100") -> GWPValues:
    """
    Récupère les valeurs GWP (CH4, N2O) pour une méthode donnée.
    
    Args:
        method: Méthode de calcul ("AR4_100", "AR5_100", "AR6_100")
        
    Returns:
        Objet GWPValues avec co2, ch4, n2o
    """
    gwp_values = DEFAULT_CONSTANTS.get_gwp(method)
    return GWPValues(
        co2=gwp_values["co2"],
        ch4=gwp_values["ch4"],
        n2o=gwp_values["n2o"]
    )


def convert_ch4_m3_to_kg(ch4_volume_m3: float) -> float:
    """Convertit un volume de CH₄ (m³) en masse (kg) - compatibilité"""
    return DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(ch4_volume_m3)


def convert_ch4_kg_to_co2eq(ch4_mass_kg: float, gwp_method: str = "AR6_100") -> float:
    """Convertit une masse de CH₄ (kg) en équivalent CO₂ (kg CO₂eq) - compatibilité"""
    return DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_mass_kg, gwp_method)


def convert_n2o_kg_to_co2eq(n2o_mass_kg: float, gwp_method: str = "AR6_100") -> float:
    """Convertit une masse de N₂O (kg) en équivalent CO₂ (kg CO₂eq) - compatibilité"""
    return DEFAULT_CONSTANTS.convert_n2o_kg_to_co2eq(n2o_mass_kg, gwp_method)
