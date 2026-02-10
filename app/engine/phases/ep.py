"""
Phase Ep : Émissions du site (process)
Décomposition des émissions selon les catégories :
1. Electricity consumption (from grid)
2. Heat consumption (from external sources)
3. Biogas processing
4. Biogas selfconsumption
5. Biogas upgrading
6. Digestate storage

Toutes les émissions sont calculées en brut (kgCO₂eq) et normalisées à la fin par MJ.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class EpCalculator:
    """Calculateur pour la phase Ep (émissions du site - process)"""
    
    def calculate(self, input_data: CalculationInputSchema) -> Dict[str, float]:
        """
        Calcule les émissions Ep (process) en kgCO₂eq (brut)
        avec décomposition par catégorie
        
        Returns:
            {
                "total_kgco2eq": float,  # Total Ep (kgCO₂eq)
                "total": float,  # Total en gCO₂eq/MJ (normalisé)
                "details": {
                    "electricity_consumption_from_grid": float,  # gCO₂eq/MJ
                    "heat_consumption_from_external_sources": float,  # gCO₂eq/MJ
                    "biogas_processing": float,  # gCO₂eq/MJ
                    "biogas_selfconsumption": float,  # gCO₂eq/MJ
                    "biogas_upgrading": float,  # gCO₂eq/MJ
                    "digestate_storage_methane": float,  # gCO₂eq/MJ
                    "digestate_storage_n2o": float,  # gCO₂eq/MJ
                }
            }
        """
        # Calculer chaque catégorie
        electricity_kgco2eq = self._calculate_electricity_consumption(input_data)
        heat_kgco2eq = self._calculate_heat_consumption(input_data)
        biogas_processing_kgco2eq = self._calculate_biogas_processing(input_data)
        biogas_selfconsumption_kgco2eq = self._calculate_biogas_selfconsumption(input_data)
        biogas_upgrading_kgco2eq = self._calculate_biogas_upgrading(input_data)
        digestate_storage_methane_kgco2eq = self._calculate_digestate_storage_methane(input_data)
        digestate_storage_n2o_kgco2eq = self._calculate_digestate_storage_n2o(input_data)
        
        # Total en kgCO₂eq
        total_kgco2eq = (
            electricity_kgco2eq +
            heat_kgco2eq +
            biogas_processing_kgco2eq +
            biogas_selfconsumption_kgco2eq +
            biogas_upgrading_kgco2eq +
            digestate_storage_methane_kgco2eq +
            digestate_storage_n2o_kgco2eq
        )
        
        # Normaliser en gCO₂eq/MJ
        lhv_mj_per_m3 = DEFAULT_CONSTANTS.physical.biomethane_lower_heating_value_mj_per_m3
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        total_energy_mj = biomethane_injected_m3 * lhv_mj_per_m3
        
        if total_energy_mj > 0:
            total_gco2eq_per_mj = (total_kgco2eq * 1000.0) / total_energy_mj
            electricity_gco2eq_per_mj = (electricity_kgco2eq * 1000.0) / total_energy_mj
            heat_gco2eq_per_mj = (heat_kgco2eq * 1000.0) / total_energy_mj
            biogas_processing_gco2eq_per_mj = (biogas_processing_kgco2eq * 1000.0) / total_energy_mj
            biogas_selfconsumption_gco2eq_per_mj = (biogas_selfconsumption_kgco2eq * 1000.0) / total_energy_mj
            biogas_upgrading_gco2eq_per_mj = (biogas_upgrading_kgco2eq * 1000.0) / total_energy_mj
            digestate_storage_methane_gco2eq_per_mj = (digestate_storage_methane_kgco2eq * 1000.0) / total_energy_mj
            digestate_storage_n2o_gco2eq_per_mj = (digestate_storage_n2o_kgco2eq * 1000.0) / total_energy_mj
        else:
            total_gco2eq_per_mj = 0.0
            electricity_gco2eq_per_mj = 0.0
            heat_gco2eq_per_mj = 0.0
            biogas_processing_gco2eq_per_mj = 0.0
            biogas_selfconsumption_gco2eq_per_mj = 0.0
            biogas_upgrading_gco2eq_per_mj = 0.0
            digestate_storage_methane_gco2eq_per_mj = 0.0
            digestate_storage_n2o_gco2eq_per_mj = 0.0
        
        return {
            "total_kgco2eq": total_kgco2eq,
            "total": total_gco2eq_per_mj,
            "details": {
                "electricity_consumption_from_grid": electricity_gco2eq_per_mj,
                "heat_consumption_from_external_sources": heat_gco2eq_per_mj,
                "biogas_processing": biogas_processing_gco2eq_per_mj,
                "biogas_selfconsumption": biogas_selfconsumption_gco2eq_per_mj,
                "biogas_upgrading": biogas_upgrading_gco2eq_per_mj,
                "digestate_storage_methane": digestate_storage_methane_gco2eq_per_mj,
                "digestate_storage_n2o": digestate_storage_n2o_gco2eq_per_mj,
            }
        }
    
    def _calculate_electricity_consumption(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions liées à la consommation électrique depuis le réseau
        
        Formule : consommation (kWh) × facteur d'émission (gCO₂eq/kWh) / 1000 → kgCO₂eq
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        # Récupérer la consommation électrique depuis site_data
        electricity_consumption_kwh = input_data.site_data.electricity_consumption_kwh
        
        if electricity_consumption_kwh <= 0:
            return 0.0
        
        # Chercher le facteur d'émission électrique dans emission_factors.energy
        # avec country_code et method_code appropriés
        ef_electricity = self._find_energy_factor(
            input_data.emission_factors.energy,
            country_code=None,  # Peut être spécifique au pays
            method_code="electricity_grid"  # Code à ajuster selon la base de données
        )
        
        if ef_electricity:
            # Convertir selon l'unité du facteur
            ef_gco2eq_per_kwh = ef_electricity.value
            if ef_electricity.unit.startswith("g"):
                # Déjà en gCO2eq/kWh
                pass
            elif ef_electricity.unit.startswith("kg"):
                # Convertir en gCO2eq/kWh
                ef_gco2eq_per_kwh = ef_gco2eq_per_kwh * 1000.0
        else:
            # Valeur par défaut si facteur non trouvé (France RED)
            ef_gco2eq_per_kwh = DEFAULT_CONSTANTS.calculation_coefficients.electricity_emission_factor_default_gco2eq_per_kwh
        
        # Calcul : consommation (kWh) × facteur (gCO₂eq/kWh) / 1000 → kgCO₂eq
        emission_kgco2eq = (electricity_consumption_kwh * ef_gco2eq_per_kwh) / 1000.0
        
        return emission_kgco2eq
    
    def _calculate_heat_consumption(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions liées à la consommation de chaleur depuis des sources externes
        
        Sources possibles :
        - Gaz naturel (natural_gas_consumption_mj)
        - Bois (wood_chips_consumption_mj)
        
        Formule : consommation (MJ) × facteur d'émission (gCO₂eq/MJ) / 1000 → kgCO₂eq
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        total_emission_kgco2eq = 0.0
        
        # 1. Consommation de gaz naturel
        if input_data.site_data.natural_gas_consumption_mj is not None:
            natural_gas_mj = input_data.site_data.natural_gas_consumption_mj
            
            if natural_gas_mj > 0:
                # Chercher le facteur d'émission pour le gaz naturel
                ef_natural_gas = self._find_energy_factor(
                    input_data.emission_factors.energy,
                    country_code=None,
                    method_code="natural_gas"  # Code à ajuster selon la base de données
                )
                
                if ef_natural_gas:
                    # Convertir selon l'unité du facteur
                    ef_gco2eq_per_mj = ef_natural_gas.value
                    if ef_natural_gas.unit.startswith("g"):
                        # Déjà en gCO2eq/MJ
                        pass
                    elif ef_natural_gas.unit.startswith("kg"):
                        # Convertir en gCO2eq/MJ
                        ef_gco2eq_per_mj = ef_gco2eq_per_mj * 1000.0
                else:
                    # Valeur par défaut si facteur non trouvé (gaz naturel)
                    # Source : RED (Renewable Energy Directive)
                    ef_gco2eq_per_mj = DEFAULT_CONSTANTS.calculation_coefficients.natural_gas_emission_factor_default_gco2eq_per_mj
                
                # Calcul : consommation (MJ) × facteur (gCO₂eq/MJ) / 1000 → kgCO₂eq
                emission_kgco2eq = (natural_gas_mj * ef_gco2eq_per_mj) / 1000.0
                total_emission_kgco2eq += emission_kgco2eq
        
        # 2. Consommation de bois
        if input_data.site_data.wood_chips_consumption_mj is not None:
            wood_chips_mj = input_data.site_data.wood_chips_consumption_mj
            
            if wood_chips_mj > 0:
                # Chercher le facteur d'émission pour le bois
                ef_wood = self._find_energy_factor(
                    input_data.emission_factors.energy,
                    country_code=None,
                    method_code="wood_chips"  # Code à ajuster selon la base de données
                )
                
                if ef_wood:
                    # Convertir selon l'unité du facteur
                    ef_gco2eq_per_mj = ef_wood.value
                    if ef_wood.unit.startswith("g"):
                        # Déjà en gCO2eq/MJ
                        pass
                    elif ef_wood.unit.startswith("kg"):
                        # Convertir en gCO2eq/MJ
                        ef_gco2eq_per_mj = ef_gco2eq_per_mj * 1000.0
                else:
                    # Valeur par défaut si facteur non trouvé (bois plaquettes)
                    # Source : DBFZ, Handreichung Biomethan, 2016
                    ef_gco2eq_per_mj = DEFAULT_CONSTANTS.calculation_coefficients.wood_chips_emission_factor_default_gco2eq_per_mj
                
                # Calcul : consommation (MJ) × facteur (gCO₂eq/MJ) / 1000 → kgCO₂eq
                emission_kgco2eq = (wood_chips_mj * ef_gco2eq_per_mj) / 1000.0
                total_emission_kgco2eq += emission_kgco2eq
        
        return total_emission_kgco2eq
    
    def _calculate_biogas_processing(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions liées au traitement du biogaz (fuites de CH4)
        
        Chaîne de conversion :
        1. % de fuites appliqué sur le biométhane injecté → m³ CH4 perdus
        2. m³ CH4 → kg CH4 (densité CH4 = 0.717 kg/m³ à conditions normales)
        3. kg CH4 → kg CO₂eq (GWP CH4)
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        processing_data = input_data.site_data.biogas_processing
        
        # Récupérer le pourcentage de fuites selon la méthode choisie
        if processing_data.biogas_leaks_method == "measured":
            biogas_leaks_percent = processing_data.biogas_leaks_percent or 0.0
        elif processing_data.biogas_leaks_method == "default":
            # Utiliser la valeur par défaut selon le scénario
            if processing_data.biogas_leaks_scenario_code:
                biogas_leaks_percent = DEFAULT_CONSTANTS.default_values.get_biogas_leaks_percent(
                    processing_data.biogas_leaks_scenario_code
                )
            else:
                biogas_leaks_percent = 0.0
        else:
            biogas_leaks_percent = 0.0
        
        if biogas_leaks_percent <= 0:
            return 0.0
        
        # Appliquer le % de fuites sur le biométhane injecté (en sortie d'épuration)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        
        if biomethane_injected_m3 <= 0:
            return 0.0
        
        # 1. Calculer le volume de CH4 perdu (m³)
        # Le biométhane injecté est déjà en m³ CH4
        ch4_lost_m3 = biomethane_injected_m3 * (biogas_leaks_percent / 100.0)
        
        # 2. Convertir m³ CH4 → kg CH4
        ch4_lost_kg = DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(ch4_lost_m3)
        
        # 3. Convertir kg CH4 → kg CO₂eq
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_lost_kg, gwp_method=gwp_method)
        
        return emission_kgco2eq
    
    def _calculate_average_ch4_content(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule le pourcentage moyen de CH4 dans le biogaz
        basé sur les caractéristiques des feedstocks (pondéré par la production de CH4)
        
        Returns:
            Pourcentage moyen de CH4 dans le biogaz (%)
        """
        from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm
        
        if not input_data.feedstock_data:
            return DEFAULT_CONSTANTS.default_values.biogas_default_ch4_content_percent
        
        total_ch4_production = 0.0
        total_weighted_ch4_content = 0.0
        
        for feedstock in input_data.feedstock_data:
            # Production de CH4 pour ce feedstock
            bmp_aggregated = calculate_aggregated_bmp_nm3ch4_per_tfm(
                bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom or 0.0,
                dry_matter_rate=feedstock.dry_matter_fraction or 0.0,
                organic_matter_rate=feedstock.organic_matter_fraction or 0.0
            )
            ch4_production_m3 = feedstock.quantity_tons * bmp_aggregated
            
            # %CH4 dans le biogaz pour ce feedstock
            ch4_content = feedstock.biogas_methane_content_percent or DEFAULT_CONSTANTS.default_values.biogas_default_ch4_content_percent
            
            total_ch4_production += ch4_production_m3
            total_weighted_ch4_content += ch4_content * ch4_production_m3
        
        if total_ch4_production > 0:
            return total_weighted_ch4_content / total_ch4_production
        return DEFAULT_CONSTANTS.default_values.biogas_default_ch4_content_percent
    
    def _calculate_biogas_selfconsumption(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions liées à l'autoconsommation de biogaz
        (boiler, CHP) - gaz imbrûlés (CH4 et N2O)
        
        Pour la chaudière :
        - CH4 imbrûlé : 0.0028 g CH4/MJheat
        - N2O imbrûlé : 0.00112 g N2O/MJheat
        - Efficacité thermique : 90% (90 MJheat/MJgas)
        - Source : Solid and gaseous bioenergy pathways: input values and GHG emissions, JRC, 2017
        
        Pour le CHP :
        - CH4 imbrûlé : 1.7% du CH4 dans le biogaz
        - N2O imbrûlé : 0.00141 g N2O/MJbiogas
        - Source : Solid and gaseous bioenergy pathways: input values and GHG emissions, JRC, 2017
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        total_emission_kgco2eq = 0.0
        
        # Calculer le %CH4 moyen dans le biogaz (pondéré par la production de CH4)
        avg_ch4_content_percent = self._calculate_average_ch4_content(input_data)
        
        # LHV du biogaz = LHV_CH4 × (%CH4 / 100)
        lhv_biogas_mj_per_m3 = DEFAULT_CONSTANTS.physical.ch4_lhv_mj_per_m3 * (avg_ch4_content_percent / 100.0)
        
        # ===== CHAUDIÈRE (BOILER) =====
        biogas_self_consumption_boiler_m3 = input_data.site_data.biogas_self_consumption_boiler_m3 or 0.0
        
        if biogas_self_consumption_boiler_m3 > 0:
            # 1. Convertir m³ biogaz → MJ biogaz
            biogas_mj = biogas_self_consumption_boiler_m3 * lhv_biogas_mj_per_m3
            
            # 2. Calculer la chaleur produite (MJheat)
            # Efficacité thermique : 90% (90 MJheat/MJgas)
            heat_produced_mj = biogas_mj * DEFAULT_CONSTANTS.default_values.boiler_thermal_efficiency
            
            # 3. CH4 imbrûlé (g) → kg → kgCO₂eq
            ch4_unburned_g = heat_produced_mj * DEFAULT_CONSTANTS.default_values.boiler_unburned_ch4_g_per_mjheat
            ch4_unburned_kg = ch4_unburned_g / 1000.0
            gwp_method = input_data.methodology.gwp_method
            ch4_emission_kgco2eq = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_unburned_kg, gwp_method=gwp_method)
            
            # 4. N2O imbrûlé (g) → kg → kgCO₂eq
            n2o_unburned_g = heat_produced_mj * DEFAULT_CONSTANTS.default_values.boiler_unburned_n2o_g_per_mjheat
            n2o_unburned_kg = n2o_unburned_g / 1000.0
            n2o_emission_kgco2eq = DEFAULT_CONSTANTS.convert_n2o_kg_to_co2eq(n2o_unburned_kg, gwp_method=gwp_method)
            
            total_emission_kgco2eq += ch4_emission_kgco2eq + n2o_emission_kgco2eq
        
        # ===== COGÉNÉRATION (CHP) =====
        biogas_self_consumption_chp_m3 = input_data.site_data.biogas_self_consumption_chp_m3 or 0.0
        
        if biogas_self_consumption_chp_m3 > 0:
            # 1. Convertir m³ biogaz → MJ biogaz
            biogas_mj = biogas_self_consumption_chp_m3 * lhv_biogas_mj_per_m3
            
            # 2. CH4 imbrûlé : 1.7% du CH4 dans le biogaz consommé
            # Volume de CH4 dans le biogaz consommé
            ch4_volume_m3 = biogas_self_consumption_chp_m3 * (avg_ch4_content_percent / 100.0)
            # CH4 imbrûlé (1.7% du CH4)
            ch4_unburned_m3 = ch4_volume_m3 * DEFAULT_CONSTANTS.default_values.chp_unburned_ch4_percent
            # Convertir m³ CH4 → kg CH4 → kgCO₂eq
            ch4_unburned_kg = DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(ch4_unburned_m3)
            gwp_method = input_data.methodology.gwp_method
            ch4_emission_kgco2eq = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_unburned_kg, gwp_method=gwp_method)
            
            # 3. N2O imbrûlé : 0.00141 g N2O/MJbiogas
            n2o_unburned_g = biogas_mj * DEFAULT_CONSTANTS.default_values.chp_unburned_n2o_g_per_mjbiogas
            n2o_unburned_kg = n2o_unburned_g / 1000.0
            n2o_emission_kgco2eq = DEFAULT_CONSTANTS.convert_n2o_kg_to_co2eq(n2o_unburned_kg, gwp_method=gwp_method)
            
            total_emission_kgco2eq += ch4_emission_kgco2eq + n2o_emission_kgco2eq
        
        return total_emission_kgco2eq
    
    def _calculate_biogas_upgrading(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions liées à l'épuration du biogaz (CH4 slip dans les offgas)
        
        Principe :
        - % du biométhane injecté qui est perdu dans les offgas
        - Si abattement des offgas (oxydation, chaudière gaz pauvre, autre) → 0%
        - Si bloc de capture de CO2 existe → 0%
        - Sinon, utiliser la méthode choisie (measured ou default)
        - Note : La couverture étanche seule ne réduit pas les émissions à 0%
        
        Chaîne de conversion :
        1. Déterminer le % de CH4 slip (0% si abattement offgas ou capture CO2)
        2. % de slip appliqué sur le biométhane injecté → m³ CH4 perdus
        3. m³ CH4 → kg CH4
        4. kg CH4 → kg CO₂eq
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        upgrading_data = input_data.site_data.biogas_upgrading
        
        # 1. Déterminer le % de CH4 slip
        # Si abattement des offgas (oxydation, chaudière gaz pauvre, autre) → 0%
        if upgrading_data.off_gas_abatement:
            ch4_slip_percent = 0.0
        # Si bloc de capture de CO2 existe → 0%
        elif input_data.site_data.co2_capture_enabled:
            ch4_slip_percent = 0.0
        # Sinon, utiliser la méthode choisie
        else:
            if upgrading_data.ch4_slip_method == "measured":
                ch4_slip_percent = upgrading_data.ch4_slip_measured_percent or 0.0
            elif upgrading_data.ch4_slip_method == "default":
                # Utiliser la valeur par défaut selon la technologie
                ch4_slip_percent = DEFAULT_CONSTANTS.default_values.get_ch4_slip_percent(upgrading_data.upgrading_technology_code)
            else:
                # Par défaut, utiliser 0% si méthode non spécifiée
                ch4_slip_percent = 0.0
        
        if ch4_slip_percent <= 0:
            return 0.0
        
        # 2. Appliquer le % de slip sur le biométhane injecté (en sortie d'épuration)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        
        if biomethane_injected_m3 <= 0:
            return 0.0
        
        # 3. Calculer le volume de CH4 perdu dans les offgas (m³)
        # Le slip est un % du biométhane injecté
        ch4_lost_m3 = biomethane_injected_m3 * (ch4_slip_percent / 100.0)
        
        # 4. Convertir m³ CH4 → kg CH4
        ch4_lost_kg = DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(ch4_lost_m3)
        
        # 5. Convertir kg CH4 → kg CO₂eq
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_lost_kg, gwp_method=gwp_method)
        
        return emission_kgco2eq
    
    def _calculate_digestate_storage_methane(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions de CH4 liées au stockage du digestat
        
        Deux modes de calcul :
        1. "measured" : utilise RMP (Remaining Methanogenic Power) mesuré
           - Si digestat séparé : RMP liquide + RMP solide
           - Si non séparé : RMP liquide uniquement
           - Quantité de digestat : renseignée ou estimée (85% de la masse des intrants)
        2. "default" : calcul basé sur les options de l'ouvrage (à implémenter)
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        storage_data = input_data.site_data.digestate_storage
        method_code = storage_data.ch4_emission_method
        
        if method_code == "measured":
            return self._calculate_digestate_storage_methane_measured(input_data)
        elif method_code == "default":
            return self._calculate_digestate_storage_methane_default(input_data)
        else:
            return 0.0
    
    def _calculate_digestate_storage_methane_measured(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions CH4 en mode "measured" avec RMP
        
        Formule :
        - Phase liquide : quantité_liquide (tFM) × RMP_liquide (Nm³/tFM) × facteur_temp = CH4_liquide (Nm³)
        - Phase solide (si séparé) : quantité_solide (tFM) × RMP_solide (Nm³/tFM) × facteur_temp = CH4_solide (Nm³)
        - Total CH4 = CH4_liquide + CH4_solide
        - Conversion : Nm³ CH4 → kg CH4 → kg CO₂eq
        
        Facteur de correction selon la température :
        - Si température < 20°C : facteur = 0.25
        - Si température >= 20°C : facteur = 0.75
        
        Cette méthode de facteur de correction selon la température est préconisée par le rapport
        JRC 2024 - "Methane emissions in the biogas and biomethane supply chain".
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        storage_data = input_data.site_data.digestate_storage
        
        # 1. Déterminer la quantité de digestat
        if storage_data.digestate_quantity_method == "provided":
            # Quantité renseignée directement
            if storage_data.raw_digestate_production_tons is None:
                return 0.0
            total_digestate_tons = storage_data.raw_digestate_production_tons
        elif storage_data.digestate_quantity_method == "estimated":
            # Estimation : 85% de la masse des intrants
            total_feedstock_tons = sum(
                feedstock.quantity_tons 
                for feedstock in input_data.feedstock_data
            )
            total_digestate_tons = total_feedstock_tons * DEFAULT_CONSTANTS.calculation_coefficients.digestate_quantity_estimation_factor
        else:
            return 0.0
        
        if total_digestate_tons <= 0:
            return 0.0
        
        # 2. Calculer les émissions CH4 par phase
        total_ch4_m3 = 0.0
        
        # Phase liquide (toujours présente)
        if storage_data.liquid_remaining_methane_potential_nm3_per_ton is None:
            return 0.0
        
        rmp_liquid = storage_data.liquid_remaining_methane_potential_nm3_per_ton
        
        if storage_data.digestate_separated:
            # Digestat séparé : on doit avoir les quantités liquide et solide
            # Note: Les RMP sont en Nm³/tFM de digestat de chaque phase respective
            # Répartition standard : 85% liquide, 15% solide (selon technologie de séparation)
            liquid_digestate_tons = total_digestate_tons * DEFAULT_CONSTANTS.calculation_coefficients.digestate_liquid_fraction
            solid_digestate_tons = total_digestate_tons * DEFAULT_CONSTANTS.calculation_coefficients.digestate_solid_fraction
            
            # Appliquer le facteur de correction selon la température pour la phase liquide
            if storage_data.liquid_storage_below_20c is True:
                temperature_factor_liquid = DEFAULT_CONSTANTS.calculation_coefficients.rmp_temperature_factor_below_20c
            else:
                temperature_factor_liquid = DEFAULT_CONSTANTS.calculation_coefficients.rmp_temperature_factor_above_20c
            
            rmp_liquid_corrected = rmp_liquid * temperature_factor_liquid
            
            # CH4 phase liquide
            ch4_liquid_m3 = liquid_digestate_tons * rmp_liquid_corrected
            
            # CH4 phase solide
            if storage_data.solid_remaining_methane_potential_nm3_per_ton is None:
                return 0.0
            
            rmp_solid = storage_data.solid_remaining_methane_potential_nm3_per_ton
            
            # Appliquer le facteur de correction selon la température pour la phase solide
            if storage_data.solid_storage_below_20c is True:
                temperature_factor_solid = DEFAULT_CONSTANTS.calculation_coefficients.rmp_temperature_factor_below_20c
            else:
                temperature_factor_solid = DEFAULT_CONSTANTS.calculation_coefficients.rmp_temperature_factor_above_20c
            
            rmp_solid_corrected = rmp_solid * temperature_factor_solid
            ch4_solid_m3 = solid_digestate_tons * rmp_solid_corrected
            
            total_ch4_m3 = ch4_liquid_m3 + ch4_solid_m3
        else:
            # Digestat non séparé : toute la quantité est liquide
            # Appliquer le facteur de correction selon la température
            if storage_data.liquid_storage_below_20c is True:
                temperature_factor = DEFAULT_CONSTANTS.calculation_coefficients.rmp_temperature_factor_below_20c
            else:
                temperature_factor = DEFAULT_CONSTANTS.calculation_coefficients.rmp_temperature_factor_above_20c
            
            rmp_liquid_corrected = rmp_liquid * temperature_factor
            total_ch4_m3 = total_digestate_tons * rmp_liquid_corrected
        
        if total_ch4_m3 <= 0:
            return 0.0
        
        # 3. Convertir Nm³ CH4 → kg CH4 → kg CO₂eq
        ch4_kg = DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(total_ch4_m3)
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_kg, gwp_method=gwp_method)
        
        return emission_kgco2eq
    
    def _calculate_digestate_storage_methane_default(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions CH4 en mode "default" selon les conditions du site
        
        Méthode de calcul :
        - Si HRT > 100 jours OU post-digesteur présent : 1.4% d'émissions résiduelles sur le biométhane injecté
        - Sinon : taux différenciés au prorata des apports en CH4 :
          * 2.2% pour les cultures (crops)
          * 10% pour les effluents d'élevage (manure)
          * 2.5% pour les autres biodéchets (biowaste)
        Les taux sont appliqués sur le biométhane injecté, pondérés par la contribution de chaque type d'intrant.
        
        Source : JRC 2017 - "Solid and gaseous bioenergy pathways: input values and GHG emissions"
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        storage_data = input_data.site_data.digestate_storage
        
        # Biométhane injecté (base de calcul)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        
        if biomethane_injected_m3 <= 0:
            return 0.0
        
        # Vérifier si HRT > 100 jours OU post-digesteur présent
        hrt_above_100 = storage_data.hydraulic_retention_time_days is not None and storage_data.hydraulic_retention_time_days > 100.0
        has_post_digester = storage_data.post_digester_present is True
        
        if hrt_above_100 or has_post_digester:
            # Cas 1 : HRT > 100 jours OU post-digesteur → 1.4% d'émissions résiduelles
            emission_rate = DEFAULT_CONSTANTS.calculation_coefficients.digestate_ch4_emission_rate_hrt_above_100
        else:
            # Cas 2 : Taux différenciés au prorata des apports en CH4
            # Calculer la contribution de chaque type d'intrant à la production totale de CH4
            total_ch4_production_m3 = 0.0
            ch4_from_crops_m3 = 0.0
            ch4_from_manure_m3 = 0.0
            ch4_from_biowaste_m3 = 0.0
            
            for feedstock in input_data.feedstock_data:
                # Calculer le BMP agrégé (m³ CH4/tFM)
                bmp_aggregated_nm3ch4_per_tfm = calculate_aggregated_bmp_nm3ch4_per_tfm(
                    bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
                    dry_matter_rate=feedstock.dry_matter_fraction,
                    organic_matter_rate=feedstock.organic_matter_fraction
                )
                
                # Production de CH4 pour ce feedstock (m³)
                ch4_production_nm3 = feedstock.quantity_tons * bmp_aggregated_nm3ch4_per_tfm
                total_ch4_production_m3 += ch4_production_nm3
                
                # Classer le feedstock et accumuler selon le type
                if self._is_crop_feedstock(feedstock):
                    ch4_from_crops_m3 += ch4_production_nm3
                elif self._is_manure_feedstock(feedstock):
                    ch4_from_manure_m3 += ch4_production_nm3
                else:
                    # Autres biodéchets
                    ch4_from_biowaste_m3 += ch4_production_nm3
            
            if total_ch4_production_m3 <= 0:
                return 0.0
            
            # Calculer les émissions résiduelles au prorata
            # Taux : 2.2% pour crops, 10% pour manure, 2.5% pour biowaste
            emission_rate_crops = DEFAULT_CONSTANTS.calculation_coefficients.digestate_ch4_emission_rate_crops
            emission_rate_manure = DEFAULT_CONSTANTS.calculation_coefficients.digestate_ch4_emission_rate_manure
            emission_rate_biowaste = DEFAULT_CONSTANTS.calculation_coefficients.digestate_ch4_emission_rate_biowaste
            
            # Émissions résiduelles pondérées (basées sur la contribution relative de chaque type)
            weighted_emission_rate = (
                (ch4_from_crops_m3 / total_ch4_production_m3) * emission_rate_crops +
                (ch4_from_manure_m3 / total_ch4_production_m3) * emission_rate_manure +
                (ch4_from_biowaste_m3 / total_ch4_production_m3) * emission_rate_biowaste
            )
            
            emission_rate = weighted_emission_rate
        
        # Calculer les émissions CH4 résiduelles
        # Appliquer le taux sur le biométhane injecté (en sortie d'épuration)
        ch4_emitted_m3 = biomethane_injected_m3 * emission_rate
        
        # Convertir en kgCO₂eq
        ch4_kg = DEFAULT_CONSTANTS.convert_ch4_m3_to_kg(ch4_emitted_m3)
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(ch4_kg, gwp_method=gwp_method)
        
        return emission_kgco2eq
    
    def _calculate_digestate_storage_n2o(self, input_data: CalculationInputSchema) -> float:
        """
        Calcule les émissions de N2O liées au stockage du digestat
        
        Méthode de calcul :
        1. Calcul de l'azote total (kgN) dans les intrants : somme(tonnages × teneur en azote)
        2. Application d'une perte de 6% d'azote dans le digesteur (source : JRC 2017)
        3. Séparation en phases liquide/solide si séparé :
           - Si séparé : 70% dans la phase liquide, 30% dans la phase solide
           - Si non séparé : 100% dans la phase liquide
        4. Application de 60% de TAN (Total Ammoniacal Nitrogen) dans chaque phase
           (source : Guidebook EMEP/EEA 2019, Table 3.8)
        5. Application des facteurs d'émission selon le type de stockage :
           - Émissions directes N2O (en %TAN)
           - Émissions indirectes N2O via NH3 (en %N-NH3)
           - Émissions indirectes N2O via lixiviation (en %N)
        
        Sources :
        - Répartition azote : Nutrient Recovery by Biogas Digestate Processing, IEA Bioenergy
        - TAN fraction : Guidebook EMEP/EEA 2019 (chap. 3.B Manure management), Table 3.8
        
        Args:
            input_data: Données d'entrée complètes
            
        Returns:
            Émissions en kgCO₂eq
        """
        from app.utils.calculation_constants import DEFAULT_CONSTANTS
        
        storage_data = input_data.site_data.digestate_storage
        
        # ===== ÉTAPE 1 : CALCUL DE L'AZOTE TOTAL DANS LES INTRANTS =====
        # Formule : N_total = Σ(tonnage_intrant × teneur_azote_intrant)
        # Unités : kg N
        total_nitrogen_kg = 0.0
        for feedstock in input_data.feedstock_data:
            if feedstock.nitrogen_content_kgN_per_tfm is None:
                continue
            # Calcul : quantité (t/an) × teneur en azote (kg N/tFM) = azote (kg N)
            nitrogen_kg = feedstock.quantity_tons * feedstock.nitrogen_content_kgN_per_tfm
            total_nitrogen_kg += nitrogen_kg
        
        if total_nitrogen_kg <= 0:
            return 0.0
        
        # ===== ÉTAPE 2 : APPLICATION DE LA PERTE D'AZOTE DANS LE DIGESTEUR =====
        # Source : JRC 2017 - 6% de l'azote total est perdu dans le digesteur
        # Formule : N_après_digesteur = N_total × (1 - 0.06)
        # Unités : kg N
        n_loss = DEFAULT_CONSTANTS.digestate_n2o_factors.n_loss_in_digester_percent
        nitrogen_after_digester_kg = total_nitrogen_kg * (1.0 - n_loss)
        
        # ===== ÉTAPE 3 : CALCUL DU TAN TOTAL =====
        # Source : Guidebook EMEP/EEA 2019, Table 3.8
        # Le TAN représente l'azote ammoniacal (NH3 + NH4+)
        # Formule : TAN_total = N_après_digesteur × 0.60 (60% de l'azote total est sous forme ammoniacale)
        # Unités : kg TAN
        total_tan_kg = nitrogen_after_digester_kg * DEFAULT_CONSTANTS.digestate_n2o_factors.tan_fraction
        
        # ===== ÉTAPE 4 : SÉPARATION EN PHASES LIQUIDE/SOLIDE =====
        # Source : Nutrient Recovery by Biogas Digestate Processing, IEA Bioenergy
        # 
        # Pour l'azote total :
        #   - Si séparé : 70% dans la phase liquide, 30% dans la phase solide
        #   - Si non séparé : 100% dans la phase liquide
        # 
        # Pour le TAN :
        #   - Si séparé : 75% dans la phase liquide, 25% dans la phase solide
        #   - Si non séparé : 100% dans la phase liquide
        # 
        # Unités : kg N pour l'azote, kg TAN pour le TAN
        if storage_data.digestate_separated:
            # Séparation de l'azote total
            nitrogen_liquid_kg = nitrogen_after_digester_kg * DEFAULT_CONSTANTS.digestate_n2o_factors.nitrogen_liquid_fraction  # 70%
            nitrogen_solid_kg = nitrogen_after_digester_kg * DEFAULT_CONSTANTS.digestate_n2o_factors.nitrogen_solid_fraction    # 30%
            
            # Séparation du TAN
            tan_liquid_kg = total_tan_kg * DEFAULT_CONSTANTS.digestate_n2o_factors.tan_liquid_fraction  # 75%
            tan_solid_kg = total_tan_kg * DEFAULT_CONSTANTS.digestate_n2o_factors.tan_solid_fraction    # 25%
        else:
            # Pas de séparation : tout dans la phase liquide
            nitrogen_liquid_kg = nitrogen_after_digester_kg  # 100%
            nitrogen_solid_kg = 0.0
            tan_liquid_kg = total_tan_kg  # 100%
            tan_solid_kg = 0.0
        
        # ===== ÉTAPE 5 : CALCUL DES ÉMISSIONS N2O POUR CHAQUE PHASE =====
        
        # --- Phase liquide ---
        liquid_storage_type = storage_data.liquid_storage_type_code
        
        # 5.1. Émissions directes N2O (phase liquide)
        # Formule : N2O_direct = TAN × EF_direct × (44/28)
        # Unités : kg N2O
        # EF_direct : facteur d'émission direct (kg N-N2O / kg TAN)
        # Source : Guidebook EMEP/EEA 2019, Table 3.8
        # Facteur de conversion massique N → N2O : 44/28 = 1.5714 (masse molaire N2O = 44, 2N = 28)
        # Facteur de conversion massique N → N2O : 44/28 = 1.5714 (utilisé pour tous les calculs N2O)
        n2o_molar_factor = DEFAULT_CONSTANTS.digestate_n2o_factors.n2o_molar_conversion_factor
        
        ef_direct_liquid = DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_direct_ef(liquid_storage_type, is_solid_with_additives=False)
        n2o_direct_liquid_kg = tan_liquid_kg * ef_direct_liquid * n2o_molar_factor
        
        # 5.2. Émissions indirectes N2O via NH3 (phase liquide)
        # Formule : N2O_indirect_NH3 = N_total × EF_indirect_NH3 × (44/28)
        # Unités : kg N2O
        # EF_indirect_NH3 : facteur d'émission indirect via NH3 (kg N-N2O / kg N)
        # Facteur de conversion massique N → N2O : 44/28 = 1.5714
        # Ce facteur est calculé selon :
        #   EF_indirect_NH3 = (TAN_FRACTION × EF_%TAN) × nh3_abatement_factor × EF4
        #   = (0.60 × 0.25) × nh3_abatement_factor × 0.01
        #   = 0.15 × nh3_abatement_factor × 0.01
        # Exemple pour "Open without natural crust" (nh3_abatement_factor = 1.0) :
        #   EF = 0.15 × 1.0 × 0.01 = 0.0015 (0.15%)
        # Exemple pour "Open with natural crust" (nh3_abatement_factor = 0.55) :
        #   EF = 0.15 × 0.55 × 0.01 = 0.000825 (0.0825%)
        ef_indirect_nh3_liquid = DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_indirect_nh3_ef(liquid_storage_type, is_solid=False)
        n2o_indirect_nh3_liquid_kg = nitrogen_liquid_kg * ef_indirect_nh3_liquid * n2o_molar_factor
        
        # 5.3. Émissions indirectes N2O via lixiviation (phase liquide)
        # Formule : N2O_indirect_leaching = N_total × EF_leaching × (44/28)
        # Unités : kg N2O
        # EF_leaching : facteur d'émission indirect via lixiviation (kg N-N2O / kg N)
        # Facteur de conversion massique N → N2O : 44/28 = 1.5714
        # Note : selon la base de données, EF_leaching = 0 (pas d'émissions par lixiviation)
        ef_indirect_leaching_liquid = DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_indirect_leaching_ef()
        n2o_indirect_leaching_liquid_kg = nitrogen_liquid_kg * ef_indirect_leaching_liquid * n2o_molar_factor
        
        # --- Phase solide (si séparé) ---
        n2o_direct_solid_kg = 0.0
        n2o_indirect_nh3_solid_kg = 0.0
        n2o_indirect_leaching_solid_kg = 0.0
        
        if storage_data.digestate_separated and storage_data.solid_storage_type_code:
            solid_storage_type = storage_data.solid_storage_type_code
            
            # 5.4. Émissions directes N2O (phase solide)
            # Formule : N2O_direct = TAN × EF_direct × (44/28)
            # Unités : kg N2O
            # EF_direct : facteur d'émission direct (kg N-N2O / kg TAN)
            # Source : Guidebook EMEP/EEA 2019, Table 3.8
            # Pour solid_open_with_additives : 0.01 (2% × 50% abattement selon IPCC 2019 Chapter 10, Table 10.21)
            # Facteur de conversion massique N → N2O : 44/28 = 1.5714
            ef_direct_solid = DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_direct_ef(solid_storage_type)
            n2o_direct_solid_kg = tan_solid_kg * ef_direct_solid * n2o_molar_factor
            
            # 5.5. Émissions indirectes N2O via NH3 (phase solide)
            # Formule : N2O_indirect_NH3 = N_total × EF_indirect_NH3 × (44/28)
            # Unités : kg N2O
            # EF_indirect_NH3 pour solide :
            #   EF_indirect_NH3 = (TAN_FRACTION × EF_%TAN) × nh3_abatement_factor × EF4
            #   = (0.60 × 0.32) × 1.0 × 0.01  (pas d'abattement NH3 pour phase solide)
            #   = 0.192 × 1.0 × 0.01 = 0.00192 (0.192%)
            # Facteur de conversion massique N → N2O : 44/28 = 1.5714
            # Note : L'abattement N2O direct (additifs) ne s'applique pas aux émissions indirectes via NH3
            ef_indirect_nh3_solid = DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_indirect_nh3_ef(solid_storage_type, is_solid=True)
            n2o_indirect_nh3_solid_kg = nitrogen_solid_kg * ef_indirect_nh3_solid * n2o_molar_factor
            
            # 5.6. Émissions indirectes N2O via lixiviation (phase solide)
            # Formule : N2O_indirect_leaching = N_total × EF_leaching × (44/28)
            # Unités : kg N2O
            # Facteur de conversion massique N → N2O : 44/28 = 1.5714
            ef_indirect_leaching_solid = DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_indirect_leaching_ef()
            n2o_indirect_leaching_solid_kg = nitrogen_solid_kg * ef_indirect_leaching_solid * n2o_molar_factor
        
        # ===== ÉTAPE 6 : TOTAL DES ÉMISSIONS N2O =====
        # Formule : N2O_total = N2O_direct_liquide + N2O_indirect_NH3_liquide + N2O_indirect_leaching_liquide
        #                  + N2O_direct_solide + N2O_indirect_NH3_solide + N2O_indirect_leaching_solide
        # Unités : kg N-N2O
        total_n2o_kg = (
            n2o_direct_liquid_kg + n2o_indirect_nh3_liquid_kg + n2o_indirect_leaching_liquid_kg +
            n2o_direct_solid_kg + n2o_indirect_nh3_solid_kg + n2o_indirect_leaching_solid_kg
        )
        
        # ===== ÉTAPE 7 : CONVERSION EN kgCO₂eq =====
        # Formule : CO₂eq = N2O_total × GWP_N2O
        # GWP_N2O selon la méthodologie choisie
        # Unités : kg CO₂eq
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = DEFAULT_CONSTANTS.convert_n2o_kg_to_co2eq(total_n2o_kg, gwp_method=gwp_method)
        
        return emission_kgco2eq
    
    def _find_energy_factor(self, energy_factors: list, country_code: str = None, method_code: str = None):
        """
        Trouve le facteur d'émission énergétique correspondant
        
        Args:
            energy_factors: Liste des facteurs d'émission énergétiques
            country_code: Code pays (optionnel)
            method_code: Code de méthode (ex: "electricity_grid", "natural_gas")
            
        Returns:
            Facteur d'émission trouvé ou None
        """
        for factor in energy_factors:
            # Vérifier le method_code
            if method_code and factor.method_code.lower() != method_code.lower():
                continue
            
            # Vérifier le country_code si fourni
            if country_code and factor.country_code.upper() != country_code.upper():
                continue
            
                return factor
        
        return None
    
    def _is_crop_feedstock(self, feedstock) -> bool:
        """
        Détermine si un feedstock est une culture (principale ou CIVE)
        
        Args:
            feedstock: Objet FeedstockData (ou équivalent) contenant au moins category_code et éventuellement is_crop
            
        Returns:
            True si c'est une culture, False sinon
        """
        # La logique de type d'intrant ne dépend plus de la base interne :
        # l'utilisateur doit renseigner explicitement is_crop pour chaque intrant.
        return bool(feedstock.is_crop)
    
    def _is_manure_feedstock(self, feedstock) -> bool:
        """
        Détermine si un feedstock est une manure (effluent d'élevage)
        
        Args:
            feedstock: Objet FeedstockData (ou équivalent) contenant au moins category_code et éventuellement is_manure
            
        Returns:
            True si c'est une manure, False sinon
        """
        # La logique de type d'intrant ne dépend plus de la base interne :
        # l'utilisateur doit renseigner explicitement is_manure pour chaque intrant.
        return bool(feedstock.is_manure)

