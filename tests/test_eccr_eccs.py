"""
Tests unitaires pour les phases ECCR et ECCS (CO2 Capture and Replacement/Storage)
"""
import pytest
from app.engine.phases.eccr_eccs import EccrEccsCalculator
from app.engine.ghg_calculator import _EnrichedCalculationInput
from app.schemas.calculation_input import (
    CalculationInputSchema,
    SiteData,
    FeedstockData,
    CO2CaptureData,
    BiogasUpgradingData,
    EmissionFactorsInput,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class TestEccrEccsCalculator:
    """Tests pour le calculateur ECCR/ECCS"""
    
    def test_no_co2_capture(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test sans capture CO2"""
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure_feedstock]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EccrEccsCalculator()
        eccr_result = calculator.calculate_eccr(input_data)
        eccs_result = calculator.calculate_eccs(input_data)
        
        # Sans capture, les crédits devraient être 0
        assert "coefficient_gco2eq_per_mj" in eccr_result
        assert "coefficient_gco2eq_per_mj" in eccs_result
        assert eccr_result["coefficient_gco2eq_per_mj"] == 0.0
        assert eccs_result["coefficient_gco2eq_per_mj"] == 0.0
    
    def test_co2_capture_measured(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test capture CO2 avec volume mesuré"""
        site_data = minimal_site_data.model_copy(update={
            "co2_capture_enabled": True,
            "co2_capture_data": CO2CaptureData(
                volume_method="measured",
                volume_captured_tonnes_per_year=1000.0,  # 1000 tCO₂/an
                capture_rate_percent=None,
                replacement_rate_percent=50.0,  # 50% remplacement
                storage_rate_percent=50.0  # 50% stockage
            ),
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=True,
                ch4_slip_method="default"
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EccrEccsCalculator()
        eccr_result = calculator.calculate_eccr(input_data)
        eccs_result = calculator.calculate_eccs(input_data)
        
        # Avec 1000 tCO₂ capturé, 50% remplacement, 50% stockage
        # ECCR et ECCS devraient être négatifs (crédit)
        assert eccr_result["coefficient_gco2eq_per_mj"] < 0  # Crédit (négatif)
        assert eccs_result["coefficient_gco2eq_per_mj"] < 0  # Crédit (négatif)
    
    def test_co2_capture_calculated(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test capture CO2 avec taux de capture calculé"""
        # Calculer le volume de CO2 théorique
        # Pour simplifier, on utilise un taux de capture de 10%
        site_data = minimal_site_data.model_copy(update={
            "co2_capture_enabled": True,
            "co2_capture_data": CO2CaptureData(
                volume_method="calculated",
                volume_captured_tonnes_per_year=None,
                capture_rate_percent=10.0,  # 10% de capture
                replacement_rate_percent=60.0,  # 60% remplacement
                storage_rate_percent=40.0  # 40% stockage
            ),
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=True,
                ch4_slip_method="default"
            )
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EccrEccsCalculator()
        eccr_result = calculator.calculate_eccr(input_data)
        eccs_result = calculator.calculate_eccs(input_data)
        
        # Avec capture calculée, les crédits devraient être calculés
        assert eccr_result["coefficient_gco2eq_per_mj"] <= 0  # Crédit ou 0
        assert eccs_result["coefficient_gco2eq_per_mj"] <= 0  # Crédit ou 0
    
    def test_replacement_and_storage_rates(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test des taux de remplacement et stockage"""
        # Test avec 100% remplacement, 0% stockage
        site_data_100_0 = minimal_site_data.model_copy(update={
            "co2_capture_enabled": True,
            "co2_capture_data": CO2CaptureData(
                volume_method="measured",
                volume_captured_tonnes_per_year=1000.0,
                capture_rate_percent=None,
                replacement_rate_percent=100.0,
                storage_rate_percent=0.0
            ),
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=True,
                ch4_slip_method="default"
            )
        })
        
        input_schema_100_0 = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data_100_0,
            feedstock_data=[manure_feedstock]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_100_0 = _EnrichedCalculationInput(input_schema_100_0, empty_emission_factors)
        
        calculator = EccrEccsCalculator()
        eccr_result_100_0 = calculator.calculate_eccr(input_100_0)
        eccs_result_100_0 = calculator.calculate_eccs(input_100_0)
        
        # 100% remplacement → tout en ECCR
        assert eccr_result_100_0["coefficient_gco2eq_per_mj"] < 0  # Crédit
        assert eccs_result_100_0["coefficient_gco2eq_per_mj"] == 0.0
        
        # Test avec 0% remplacement, 100% stockage
        site_data_0_100 = minimal_site_data.model_copy(update={
            "co2_capture_enabled": True,
            "co2_capture_data": CO2CaptureData(
                volume_method="measured",
                volume_captured_tonnes_per_year=1000.0,
                capture_rate_percent=None,
                replacement_rate_percent=0.0,
                storage_rate_percent=100.0
            ),
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=True,
                ch4_slip_method="default"
            )
        })
        
        input_schema_0_100 = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data_0_100,
            feedstock_data=[manure_feedstock]
        )
        
        input_0_100 = _EnrichedCalculationInput(input_schema_0_100, empty_emission_factors)
        eccr_result_0_100 = calculator.calculate_eccr(input_0_100)
        eccs_result_0_100 = calculator.calculate_eccs(input_0_100)
        
        # 100% stockage → tout en ECCS
        assert eccr_result_0_100["coefficient_gco2eq_per_mj"] == 0.0
        assert eccs_result_0_100["coefficient_gco2eq_per_mj"] < 0  # Crédit

