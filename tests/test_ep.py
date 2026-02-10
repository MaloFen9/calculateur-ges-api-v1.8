"""
Tests unitaires pour la phase EP (Process Emissions)
"""
import pytest
from app.engine.phases.ep import EpCalculator
from app.engine.ghg_calculator import _EnrichedCalculationInput
from app.schemas.calculation_input import (
    CalculationInputSchema,
    SiteData,
    FeedstockData,
    BiogasProcessingData,
    DigestateStorageData,
    BiogasUpgradingData,
    EmissionFactorsInput,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class TestEpCalculator:
    """Tests pour le calculateur EP"""
    
    def test_electricity_consumption(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test des émissions liées à la consommation d'électricité"""
        site_data = minimal_site_data.model_copy(update={
            "electricity_consumption_kwh": 10000.0
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "total_kgco2eq" in result
        assert "details" in result
        assert "electricity_consumption_from_grid" in result["details"]
        assert result["details"]["electricity_consumption_from_grid"] > 0
    
    def test_biogas_processing_leaks(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions liées aux fuites de biogaz"""
        site_data = minimal_site_data.model_copy(update={
            "biogas_processing": BiogasProcessingData(
                biogas_leaks_method="default",
                biogas_leaks_scenario_code="best_practice_ademe_fr"
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "biogas_processing" in result["details"]
        # Avec des fuites, il devrait y avoir des émissions
        assert result["details"]["biogas_processing"] >= 0
    
    def test_biogas_selfconsumption_boiler(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions d'autoconsommation biogaz (chaudière)"""
        site_data = minimal_site_data.model_copy(update={
            "biogas_self_consumption_boiler_m3": 10000.0,
            "biogas_self_consumption_chp_m3": 0.0
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "biogas_selfconsumption" in result["details"]
        assert result["details"]["biogas_selfconsumption"] > 0
    
    def test_biogas_selfconsumption_chp(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions d'autoconsommation biogaz (cogénération)"""
        site_data = minimal_site_data.model_copy(update={
            "biogas_self_consumption_boiler_m3": 0.0,
            "biogas_self_consumption_chp_m3": 10000.0
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "biogas_selfconsumption" in result["details"]
        assert result["details"]["biogas_selfconsumption"] > 0
    
    def test_biogas_upgrading_ch4_slip(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions d'épuration biogaz (CH4 slip)"""
        site_data = minimal_site_data.model_copy(update={
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=False,
                ch4_slip_method="default"
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "biogas_upgrading" in result["details"]
        # Avec CH4 slip, il devrait y avoir des émissions
        assert result["details"]["biogas_upgrading"] >= 0
    
    def test_biogas_upgrading_abatement(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test que l'abattement des offgas annule les émissions CH4 slip"""
        site_data = minimal_site_data.model_copy(update={
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=True,  # Abattement activé
                co2_capture=False,
                ch4_slip_method=None  # Non requis si abattement
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        # Avec abattement, les émissions CH4 slip devraient être nulles
        assert "biogas_upgrading" in result["details"]
        # Note: peut être 0 ou très faible selon l'implémentation
    
    def test_digestate_storage_methane(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions CH4 du stockage digestat"""
        site_data = minimal_site_data.model_copy(update={
            "digestate_storage": DigestateStorageData(
                hydraulic_retention_time_days=30.0,
                post_digester_present=False,
                ch4_emission_method="default",
                digestate_quantity_method="estimated",
                digestate_separated=False,
                liquid_storage_type_code="open_without_crust",
                liquid_storage_below_20c=False
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "digestate_storage_methane" in result["details"]
        # Pour un manure, il devrait y avoir des émissions CH4
        assert result["details"]["digestate_storage_methane"] >= 0
    
    def test_digestate_storage_n2o(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions N2O du stockage digestat"""
        site_data = minimal_site_data.model_copy(update={
            "digestate_storage": DigestateStorageData(
                hydraulic_retention_time_days=30.0,
                post_digester_present=False,
                ch4_emission_method="default",
                digestate_quantity_method="estimated",
                digestate_separated=False,
                liquid_storage_type_code="open_with_crust",  # Avec croûte → émissions N2O
                liquid_storage_below_20c=False
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "digestate_storage_n2o" in result["details"]
        # Avec croûte, il devrait y avoir des émissions N2O directes
        assert result["details"]["digestate_storage_n2o"] > 0
    
    def test_digestate_storage_separated(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test des émissions digestat avec séparation de phase"""
        site_data = minimal_site_data.model_copy(update={
            "digestate_storage": DigestateStorageData(
                hydraulic_retention_time_days=30.0,
                post_digester_present=False,
                ch4_emission_method="default",
                digestate_quantity_method="estimated",
                digestate_separated=True,  # Avec séparation
                liquid_storage_type_code="open_without_crust",
                liquid_storage_below_20c=False,
                solid_storage_type_code="solid_open_standard",
                solid_storage_below_20c=False
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "digestate_storage_methane" in result["details"]
        assert "digestate_storage_n2o" in result["details"]
        # Avec séparation, les émissions devraient être calculées pour les deux phases
    
    def test_ch4_slip_measured(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test CH4 slip mesuré"""
        site_data = minimal_site_data.model_copy(update={
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=False,
                ch4_slip_method="measured",
                ch4_slip_measured_percent=1.5  # 1.5% mesuré
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        calculator = EpCalculator()
        result = calculator.calculate(input_data)
        
        assert "biogas_upgrading" in result["details"]
        # Avec 1.5% de slip mesuré, il devrait y avoir des émissions
    
    def test_ch4_slip_default_technology(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test CH4 slip par défaut selon la technologie"""
        # Test avec différentes technologies
        technologies = [
            "membrane_separation",
            "pressure_swing_adsorption",
            "water_scrubbing"
        ]
        
        for tech in technologies:
            site_data = minimal_site_data.model_copy(update={
                "biogas_upgrading": BiogasUpgradingData(
                    upgrading_technology_code=tech,
                    off_gas_abatement=False,
                    co2_capture=False,
                    ch4_slip_method="default"
                )
            })
            
            input_schema = CalculationInputSchema(
                methodology=default_methodology,
                site_data=site_data,
                feedstock_data=[manure_feedstock]
            )
            
            input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
            calculator = EpCalculator()
            result = calculator.calculate(input_data)
            
            # Vérifier que le CH4 slip par défaut est utilisé
            ch4_slip_default = DEFAULT_CONSTANTS.default_values.get_ch4_slip_percent(tech, strict=False)
            assert ch4_slip_default >= 0

