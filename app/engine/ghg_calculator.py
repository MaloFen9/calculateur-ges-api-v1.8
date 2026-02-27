"""
Calculateur principal des émissions GES selon la méthode RED-CI
"""
from app.schemas.calculation_input import CalculationInputSchema
from app.schemas.calculation_output import (
    CalculationOutputSchema,
    REDCoefficients,
    FeedstockCoefficients,
    CFPREDCIPostes,
    ProcessDetail,
    CapacityIndicators,
)
from app.engine.phases.eec import EecCalculator
from app.engine.phases.etd import EtdCalculator
from app.engine.phases.ep import EpCalculator
from app.engine.phases.el import ElCalculator
from app.engine.phases.esca import EscaCalculator
from app.engine.phases.etd_downstream import EtdDownstreamCalculator
from app.engine.phases.eu import EuCalculator
from app.engine.phases.eccr_eccs import EccrEccsCalculator
from app.engine.formulas import calculate_capacity_indicators
from app.services.emission_factor_service import EmissionFactorService
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


class _EnrichedCalculationInput:
    """
    Wrapper pour CalculationInputSchema avec emission_factors ajouté
    Permet de passer les facteurs d'émission aux calculateurs sans modifier le schéma original
    """
    def __init__(self, input_data: CalculationInputSchema, emission_factors):
        self._input_data = input_data
        self.emission_factors = emission_factors
    
    def __getattr__(self, name):
        # Déléguer tous les autres attributs à input_data
        return getattr(self._input_data, name)
    
    def __setattr__(self, name, value):
        # Permettre de définir emission_factors et _input_data
        if name in ('_input_data', 'emission_factors'):
            super().__setattr__(name, value)
        else:
            # Déléguer les autres attributs à input_data
            setattr(self._input_data, name, value)


class GHGECalculator:
    """Calculateur principal des émissions GES"""
    
    def __init__(self, db_session=None):
        """
        Initialise le calculateur
        
        Args:
            db_session: Session SQLAlchemy (optionnel, pour charger les facteurs d'émission)
        """
        self.eec_calculator = EecCalculator()
        self.etd_calculator = EtdCalculator()
        self.ep_calculator = EpCalculator()
        self.el_calculator = ElCalculator()
        self.esca_calculator = EscaCalculator()
        self.etd_downstream_calculator = EtdDownstreamCalculator()
        self.eu_calculator = EuCalculator()
        self.eccr_eccs_calculator = EccrEccsCalculator()
        self.emission_factor_service = EmissionFactorService(db_session=db_session)
    
    def calculate(self, input_data: CalculationInputSchema) -> CalculationOutputSchema:
        """
        Calcule le GES total selon la méthode RED-CI
        
        Args:
            input_data: Formulaire complet avec données site, feedstock et méthodologie
            
        Returns:
            CalculationOutputSchema avec tous les résultats
        """
        # Resolve injected constants (or fall back to DEFAULT_CONSTANTS)
        c = _resolve_constants(getattr(input_data, 'constants', None))

        # Charger les facteurs d'émission depuis la base de données selon la méthodologie
        methodology = input_data.methodology
        if methodology is None:
            from app.schemas.calculation_input import CalculationMethodologyReference
            methodology = CalculationMethodologyReference()
        
        emission_factors = self.emission_factor_service.load_emission_factors(
            methodology=methodology.emission_factors_version,
            country_code=methodology.country_code,
            feedstocks=input_data.feedstock_data
        )
        
        # Créer un objet enrichi avec les facteurs d'émission pour compatibilité
        # Note: Les calculateurs attendent encore input_data.emission_factors
        # On utilise une classe wrapper pour éviter deepcopy et setattr
        input_data_with_factors = _EnrichedCalculationInput(input_data, emission_factors)
        
        # Calculer chaque phase (résultats en kgCO₂eq brut)
        eec_result = self.eec_calculator.calculate(input_data_with_factors, constants=c)
        etd_result = self.etd_calculator.calculate(input_data_with_factors, constants=c)
        ep_result = self.ep_calculator.calculate(input_data_with_factors, constants=c)
        el_result = self.el_calculator.calculate(input_data_with_factors, constants=c)
        esca_result = self.esca_calculator.calculate(input_data_with_factors, constants=c)

        # Calculer les nouvelles phases
        etd_downstream_result = self.etd_downstream_calculator.calculate(input_data_with_factors)
        eu_result = self.eu_calculator.calculate(input_data_with_factors)
        eccr_result = self.eccr_eccs_calculator.calculate_eccr(input_data_with_factors, constants=c)
        eccs_result = self.eccr_eccs_calculator.calculate_eccs(input_data_with_factors, constants=c)
        
        # Normaliser en gCO₂eq/MJ à la fin
        from app.engine.formulas import convert_to_gco2eq_per_mj
        
        # Calculer l'énergie totale produite pour calculer Sn (fraction énergétique)
        total_energy_mj = 0.0
        feedstock_energies = []
        for i, feedstock in enumerate(input_data.feedstock_data):
            # Trouver l'énergie produite par ce feedstock
            feedstock_eec_detail = next(
                (detail for detail in eec_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            if feedstock_eec_detail and feedstock_eec_detail.get("energy_produced_mj", 0) > 0:
                energy_mj = feedstock_eec_detail["energy_produced_mj"]
            else:
                # Calculer l'énergie si pas dans les détails
                from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm

                bmp_aggregated = calculate_aggregated_bmp_nm3ch4_per_tfm(
                    bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
                    organic_matter_rate=feedstock.organic_matter_fraction,
                    dry_matter_rate=feedstock.dry_matter_fraction
                )
                ch4_production_nm3 = feedstock.quantity_tons * bmp_aggregated
                lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
                energy_mj = ch4_production_nm3 * lhv_mj_per_m3
            
            feedstock_energies.append(energy_mj)
            total_energy_mj += energy_mj
        
        # Calculer les coefficients globaux comme somme pondérée des coefficients unitaires
        eec_gco2eq_per_mj = 0.0
        etd_gco2eq_per_mj = 0.0
        el_gco2eq_per_mj = 0.0
        esca_gco2eq_per_mj = 0.0
        
        for i, feedstock in enumerate(input_data.feedstock_data):
            if total_energy_mj > 0:
                sn = feedstock_energies[i] / total_energy_mj
            else:
                sn = 0.0
            
            # Récupérer les coefficients unitaires de chaque intrant
            feedstock_eec_detail = next(
                (detail for detail in eec_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            feedstock_etd_detail = next(
                (detail for detail in etd_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            feedstock_el_detail = next(
                (detail for detail in el_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            feedstock_esca_detail = next(
                (detail for detail in esca_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            
            eec_n = feedstock_eec_detail["eec_coefficient_gco2eq_per_mj"] if feedstock_eec_detail else 0.0
            etd_n = feedstock_etd_detail["etd_coefficient_gco2eq_per_mj"] if feedstock_etd_detail else 0.0
            el_n = feedstock_el_detail["el_coefficient_gco2eq_per_mj"] if feedstock_el_detail else 0.0
            esca_n = feedstock_esca_detail["esca_coefficient_gco2eq_per_mj"] if feedstock_esca_detail else 0.0
            
            # Somme pondérée pour obtenir les coefficients globaux
            eec_gco2eq_per_mj += eec_n * sn
            etd_gco2eq_per_mj += etd_n * sn
            el_gco2eq_per_mj += el_n * sn
            esca_gco2eq_per_mj += esca_n * sn
        
        # Ep reste normalisé par le biométhane total injecté
        ep_gco2eq_per_mj = convert_to_gco2eq_per_mj(
            ep_result["total_kgco2eq"],
            input_data.site_data.biomethane_injected_volume_m3,
            constants=c
        )
        
        # Calculer les coefficients des nouvelles phases (déjà normalisés en gCO₂eq/MJ)
        etd_downstream_gco2eq_per_mj = etd_downstream_result["coefficient_gco2eq_per_mj"]
        eu_gco2eq_per_mj = eu_result["coefficient_gco2eq_per_mj"]
        eccr_gco2eq_per_mj = eccr_result["coefficient_gco2eq_per_mj"]
        eccs_gco2eq_per_mj = eccs_result["coefficient_gco2eq_per_mj"]
        
        # Total normalisé (Esca, ECCR, ECCS sont négatifs donc soustraits)
        total_gco2eq_per_mj = (
            eec_gco2eq_per_mj + 
            etd_gco2eq_per_mj + 
            ep_gco2eq_per_mj + 
            el_gco2eq_per_mj + 
            esca_gco2eq_per_mj +  # Négatif, donc soustrait
            etd_downstream_gco2eq_per_mj +
            eu_gco2eq_per_mj +
            eccr_gco2eq_per_mj +  # Négatif, donc soustrait
            eccs_gco2eq_per_mj    # Négatif, donc soustrait
        )
        
        # Calculer les indicateurs de capacité
        capacity_indicators_data = calculate_capacity_indicators(
            input_data.site_data.biomethane_injected_volume_m3,
            input_data.site_data.production_period_hours,
            input_data.feedstock_data,
            input_data.site_data.biogas_self_consumption_boiler_m3,
            input_data.site_data.biogas_self_consumption_chp_m3,
            input_data.site_data.biogas_flared_volume_m3,
            constants=c,
        )
        
        # Construire les coefficients réglementaires RED
        # Utiliser les coefficients unitaires par intrant (déjà calculés ci-dessus)
        feedstock_coefficients = []
        for i, feedstock in enumerate(input_data.feedstock_data):
            # Calculer Sn (fraction énergétique) pour chaque feedstock
            # Sn = énergie_intrant / énergie_totale
            if total_energy_mj > 0:
                sn = feedstock_energies[i] / total_energy_mj
            else:
                sn = 0.0
            
            # Récupérer les coefficients unitaires de chaque intrant
            feedstock_eec_detail = next(
                (detail for detail in eec_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            feedstock_etd_detail = next(
                (detail for detail in etd_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            feedstock_el_detail = next(
                (detail for detail in el_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            feedstock_esca_detail = next(
                (detail for detail in esca_result["by_feedstock"] if detail["feedstock_index"] == i),
                None
            )
            
            # Coefficients unitaires par intrant (pas de distribution globale)
            eec_n = feedstock_eec_detail["eec_coefficient_gco2eq_per_mj"] if feedstock_eec_detail else 0.0
            etd_n = feedstock_etd_detail["etd_coefficient_gco2eq_per_mj"] if feedstock_etd_detail else 0.0
            el_n = feedstock_el_detail["el_coefficient_gco2eq_per_mj"] if feedstock_el_detail else 0.0
            esca_n = feedstock_esca_detail["esca_coefficient_gco2eq_per_mj"] if feedstock_esca_detail else 0.0
            
            feedstock_coefficients.append(
                FeedstockCoefficients(
                    feedstock_index=i,
                    category_code=feedstock.category_code,
                    sn=sn,
                    e_ec_n=eec_n,  # Coefficient unitaire de l'intrant
                    e_td_feedstock_n=etd_n,  # Coefficient unitaire de l'intrant
                    e_l_n=el_n,  # Coefficient unitaire de l'intrant
                    e_sca_n=esca_n,  # Coefficient unitaire de l'intrant (négatif si crédit)
                )
            )
        
        red_coefficients = REDCoefficients(
            e_ec=eec_gco2eq_per_mj,
            e_sca=esca_gco2eq_per_mj,  # Utiliser le coefficient Esca total
            e_l=el_gco2eq_per_mj,  # Utiliser le coefficient El total
            e_td_feedstock=etd_gco2eq_per_mj,
            e_p=ep_gco2eq_per_mj,
            e_td_prod=etd_downstream_gco2eq_per_mj,
            e_u=eu_gco2eq_per_mj,
            e_ccr=eccr_gco2eq_per_mj,
            e_ccs=eccs_gco2eq_per_mj,
            feedstock_coefficients=feedstock_coefficients,
        )
        
        # Construire les postes (pour illustration)
        process_detail = ProcessDetail(
            electricity_consumption_from_grid=ep_result["details"]["electricity_consumption_from_grid"],
            heat_consumption_from_external_sources=ep_result["details"]["heat_consumption_from_external_sources"],
            biogas_processing=ep_result["details"]["biogas_processing"],
            biogas_selfconsumption=ep_result["details"]["biogas_selfconsumption"],
            digestate_storage_methane=ep_result["details"]["digestate_storage_methane"],
            digestate_storage_n2o=ep_result["details"]["digestate_storage_n2o"],
            biogas_upgrading=ep_result["details"]["biogas_upgrading"],
            total=ep_result["total"],
        )
        
        postes = CFPREDCIPostes(
            substrates=eec_gco2eq_per_mj,
            improved_agricultural_practices=esca_gco2eq_per_mj,  # Utiliser le coefficient Esca
            land_use_change=el_gco2eq_per_mj,  # Utiliser le coefficient El
            transport_and_distribution_upstream=etd_gco2eq_per_mj,
            process_detail=process_detail,
            transport_and_distribution_downstream=etd_downstream_gco2eq_per_mj,
            fuel_in_use_non_co2=eu_gco2eq_per_mj,
            co2_capture_and_replacement=eccr_gco2eq_per_mj,
            co2_capture_and_storage=eccs_gco2eq_per_mj,
        )
        
        # Indicateurs de capacité
        capacity_indicators = CapacityIndicators(**capacity_indicators_data)
        
        # GHG Reduction (heating)
        # E_fossil = fossil fuel comparator from RED II (configurable via DB)
        e_fossil = c.calculation_coefficients.fossil_fuel_reference_gco2eq_per_mj
        ghg_reduction_heating_percent = (
            (1 - total_gco2eq_per_mj / e_fossil) * 100
            if e_fossil > 0 else 0.0
        )
        
        # Calculer les émissions totales en kgCO₂eq
        # Total énergie = biométhane injecté × LHV
        lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
        total_energy_mj = input_data.site_data.biomethane_injected_volume_m3 * lhv_mj_per_m3
        total_emissions_kgco2eq = (total_gco2eq_per_mj / 1000.0) * total_energy_mj
        
        # Construire le résultat complet
        return CalculationOutputSchema(
            result_gco2eq_per_mj=total_gco2eq_per_mj,
            total_emissions_kgco2eq=total_emissions_kgco2eq,
            ghg_reduction_heating_percent=ghg_reduction_heating_percent,
            red_coefficients=red_coefficients,
            postes=postes,
            capacity_indicators=capacity_indicators,
            phases={
                "eec": eec_gco2eq_per_mj,
                "etd": etd_gco2eq_per_mj,
                "ep": ep_gco2eq_per_mj,
                "el": el_gco2eq_per_mj,
                "esca": esca_gco2eq_per_mj,
                "etd_downstream": etd_downstream_gco2eq_per_mj,
                "eu": eu_gco2eq_per_mj,
                "eccr": eccr_gco2eq_per_mj,
                "eccs": eccs_gco2eq_per_mj,
            },
            emission_factor_versions_used={},  # À remplir si versioning
            metadata={
                "calculation_rules_version": "1.0.0",
            },
        )

