"""
Tests d'intégration end-to-end pour le calculateur GES complet
"""
import pytest
from app.engine.ghg_calculator import GHGECalculator
from app.schemas.calculation_input import CalculationInputSchema


class TestGHGCalculatorIntegration:
    """Tests d'intégration pour le calculateur principal"""
    
    def test_full_calculation_with_crop_manure_waste(self, default_methodology, minimal_site_data,
                                                      crop_feedstock, manure_feedstock, waste_feedstock):
        """Test d'un calcul complet avec culture, manure et déchet"""
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_feedstock, manure_feedstock, waste_feedstock]
        )
        
        calculator = GHGECalculator(db_session=None)
        result = calculator.calculate(input_data)
        
        # Vérifier la structure de sortie
        assert result.red_coefficients is not None
        assert result.red_coefficients.feedstock_coefficients is not None
        assert len(result.red_coefficients.feedstock_coefficients) == 3
        
        # Vérifier que tous les coefficients RED sont calculés
        assert result.red_coefficients.eec_gco2eq_per_mj is not None
        assert result.red_coefficients.etd_gco2eq_per_mj is not None
        assert result.red_coefficients.ep_gco2eq_per_mj is not None
        assert result.red_coefficients.el_gco2eq_per_mj is not None
        assert result.red_coefficients.esca_gco2eq_per_mj is not None
        assert result.red_coefficients.etd_downstream_gco2eq_per_mj is not None
        assert result.red_coefficients.eu_gco2eq_per_mj is not None
        assert result.red_coefficients.eccr_gco2eq_per_mj is not None
        assert result.red_coefficients.eccs_gco2eq_per_mj is not None
        
        # Vérifier le total
        assert result.red_coefficients.total_gco2eq_per_mj is not None
        assert result.total_emissions_kgco2eq is not None
        
        # Vérifier que chaque intrant a ses coefficients
        for feedstock_coef in result.red_coefficients.feedstock_coefficients:
            assert feedstock_coef.category_code is not None
            assert feedstock_coef.eec_gco2eq_per_mj is not None
            assert feedstock_coef.etd_gco2eq_per_mj is not None
    
    def test_calculation_with_gwp_ar5(self, minimal_site_data, crop_feedstock):
        """Test avec GWP AR5_100"""
        from app.schemas.calculation_input import CalculationMethodologyReference
        
        methodology = CalculationMethodologyReference(
            gwp_method="AR5_100",
            emission_factors_version="neometh_1.8",
            regulatory_framework="RED_III",
            country_code="FR"
        )
        
        input_data = CalculationInputSchema(
            methodology=methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_feedstock]
        )
        
        calculator = GHGECalculator(db_session=None)
        result = calculator.calculate(input_data)
        
        # Vérifier que le calcul fonctionne avec AR5_100
        assert result.red_coefficients.total_gco2eq_per_mj is not None
    
    def test_calculation_with_gwp_ar4(self, minimal_site_data, crop_feedstock):
        """Test avec GWP AR4_100"""
        from app.schemas.calculation_input import CalculationMethodologyReference
        
        methodology = CalculationMethodologyReference(
            gwp_method="AR4_100",
            emission_factors_version="neometh_1.8",
            regulatory_framework="RED_III",
            country_code="FR"
        )
        
        input_data = CalculationInputSchema(
            methodology=methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_feedstock]
        )
        
        calculator = GHGECalculator(db_session=None)
        result = calculator.calculate(input_data)
        
        # Vérifier que le calcul fonctionne avec AR4_100
        assert result.red_coefficients.total_gco2eq_per_mj is not None
    
    def test_calculation_with_co2_capture(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test avec capture CO2 activée"""
        from app.schemas.calculation_input import CO2CaptureData, BiogasUpgradingData
        
        site_data = minimal_site_data.model_copy(update={
            "co2_capture_enabled": True,
            "co2_capture_data": CO2CaptureData(
                volume_method="measured",
                volume_captured_tonnes_per_year=500.0,
                capture_rate_percent=None,
                replacement_rate_percent=50.0,
                storage_rate_percent=50.0
            ),
            "biogas_upgrading": BiogasUpgradingData(
                upgrading_technology_code="membrane_separation",
                off_gas_abatement=False,
                co2_capture=True,
                ch4_slip_method="default"
            )
        })
        
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=site_data,
            feedstock_data=[manure_feedstock]
        )
        
        calculator = GHGECalculator(db_session=None)
        result = calculator.calculate(input_data)
        
        # Vérifier que ECCR et ECCS sont calculés
        assert result.red_coefficients.eccr_gco2eq_per_mj < 0  # Crédit
        assert result.red_coefficients.eccs_gco2eq_per_mj < 0  # Crédit
    
    def test_calculation_with_grassland_conversion(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test avec conversion de prairie"""
        from app.schemas.calculation_input import CropAttributes
        
        crop = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "converted_grassland_area_ha": 20.0
            })
        })
        
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        calculator = GHGECalculator(db_session=None)
        result = calculator.calculate(input_data)
        
        # Vérifier que EL est calculé
        assert result.red_coefficients.el_gco2eq_per_mj > 0
    
    def test_calculation_output_structure(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test de la structure complète de la sortie"""
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_feedstock]
        )
        
        calculator = GHGECalculator(db_session=None)
        result = calculator.calculate(input_data)
        
        # Vérifier tous les champs de sortie
        assert hasattr(result, 'red_coefficients')
        assert hasattr(result.red_coefficients, 'feedstock_coefficients')
        assert hasattr(result, 'total_emissions_kgco2eq')
        assert hasattr(result, 'postes')
        assert hasattr(result, 'capacity_indicators')

        # Vérifier les détails du processus
        assert result.postes is not None
        assert hasattr(result.postes, 'process_detail')
        assert hasattr(result.postes.process_detail, 'total')

        # Vérifier les indicateurs de capacité
        assert result.capacity_indicators is not None
        assert hasattr(result.capacity_indicators, 'total_biomethane_capacity_m3')

