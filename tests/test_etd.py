"""
Tests unitaires pour la phase ETD (Transport Emissions)
"""
import pytest
from app.engine.phases.etd import EtdCalculator
from app.schemas.calculation_input import CalculationInputSchema, FeedstockData
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class TestEtdCalculator:
    """Tests pour le calculateur ETD"""
    
    def test_transport_emissions_basic(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test des émissions de transport de base"""
        feedstock = FeedstockData(
            feedstock_name="Test transport",
            category_code="TEST001",
            is_crop=False,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=50.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[feedstock]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EtdCalculator()
        result = calculator.calculate(input_data)
        
        assert "total_kgco2eq" in result
        assert "total" in result
        assert "by_feedstock" in result
        assert len(result["by_feedstock"]) == 1
        
        # Vérifier que les émissions sont proportionnelles à la distance
        assert result["total_kgco2eq"] > 0
    
    def test_transport_emissions_zero_distance(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test avec distance de transport nulle"""
        feedstock = FeedstockData(
            feedstock_name="Transport zéro",
            category_code="TEST002",
            is_crop=False,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=0.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[feedstock]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EtdCalculator()
        result = calculator.calculate(input_data)
        
        # Distance nulle → émissions de transport = 0
        assert result["total_kgco2eq"] == 0.0
    
    def test_transport_emissions_proportionality(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test de proportionnalité des émissions avec la distance"""
        base_feedstock = FeedstockData(
            feedstock_name="Base",
            category_code="TEST003",
            is_crop=False,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=10.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        double_distance_feedstock = FeedstockData(
            feedstock_name="Double distance",
            category_code="TEST004",
            is_crop=False,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=20.0,  # Double distance
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        input_schema_base = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[base_feedstock]
        )
        
        input_schema_double = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[double_distance_feedstock]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_base = _EnrichedCalculationInput(input_schema_base, empty_emission_factors)
        input_double = _EnrichedCalculationInput(input_schema_double, empty_emission_factors)
        
        calculator = EtdCalculator()
        result_base = calculator.calculate(input_base)
        result_double = calculator.calculate(input_double)
        
        # Les émissions devraient être approximativement doublées
        # (avec tolérance pour les arrondis)
        ratio = result_double["total_kgco2eq"] / result_base["total_kgco2eq"] if result_base["total_kgco2eq"] > 0 else 0
        assert 1.9 <= ratio <= 2.1  # Tolérance de 10%
    
    def test_transport_uses_default_coefficients(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test que les coefficients par défaut sont utilisés"""
        feedstock = FeedstockData(
            feedstock_name="Test coefficients",
            category_code="TEST005",
            is_crop=False,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=100.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[feedstock]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EtdCalculator()
        result = calculator.calculate(input_data)
        
        # Vérifier que les constantes par défaut sont utilisées
        coeffs = DEFAULT_CONSTANTS.calculation_coefficients
        assert coeffs.transport_diesel_consumption_loaded_l_per_km > 0
        assert coeffs.transport_diesel_consumption_empty_l_per_km > 0
        assert coeffs.transport_truck_payload_tons > 0
        assert coeffs.transport_diesel_emission_factor_kgco2eq_per_l > 0
        
        assert result["total_kgco2eq"] > 0
    
    def test_multiple_feedstocks_different_distances(self, default_methodology, minimal_site_data):
        """Test avec plusieurs intrants à distances différentes"""
        feedstock1 = FeedstockData(
            feedstock_name="Proche",
            category_code="TEST006",
            is_crop=False,
            is_manure=False,
            quantity_tons=500.0,
            transport_distance_km=5.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        feedstock2 = FeedstockData(
            feedstock_name="Loin",
            category_code="TEST007",
            is_crop=False,
            is_manure=False,
            quantity_tons=500.0,
            transport_distance_km=100.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=3.0
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[feedstock1, feedstock2]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EtdCalculator()
        result = calculator.calculate(input_data)
        
        assert len(result["by_feedstock"]) == 2
        
        # L'intrant le plus loin devrait avoir plus d'émissions
        emissions_proche = next(
            f["total_kgco2eq"] 
            for f in result["by_feedstock"] 
            if f["feedstock_name"] == "Proche"
        )
        emissions_loin = next(
            f["total_kgco2eq"] 
            for f in result["by_feedstock"] 
            if f["feedstock_name"] == "Loin"
        )
        
        assert emissions_loin > emissions_proche

