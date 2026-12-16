"""
Phase Ep: Site emissions (process).

Decomposition of emissions by category:
1. Electricity consumption (from grid)
2. Heat consumption (from external sources)
3. Biogas processing
4. Biogas selfconsumption
5. Biogas upgrading
6. Digestate storage

All emissions are calculated in raw (kgCO2eq) and normalized at the end per MJ.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


class EpCalculator:
    """Calculator for the Ep phase (site emissions - process)."""

    def calculate(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calculate Ep emissions (process) in kgCO2eq (raw) with category breakdown.

        Args:
            input_data: Complete input data
            constants: Injected CalculationConstants (falls back to DEFAULT_CONSTANTS)

        Returns:
            Dict with total_kgco2eq, total (gCO2eq/MJ), and details per category
        """
        c = _resolve_constants(constants)

        electricity_kgco2eq = self._calculate_electricity_consumption(input_data, c)
        heat_kgco2eq = self._calculate_heat_consumption(input_data, c)
        biogas_processing_kgco2eq = self._calculate_biogas_processing(input_data, c)
        biogas_selfconsumption_kgco2eq = self._calculate_biogas_selfconsumption(input_data, c)
        biogas_upgrading_kgco2eq = self._calculate_biogas_upgrading(input_data, c)
        digestate_storage_methane_kgco2eq = self._calculate_digestate_storage_methane(input_data, c)
        digestate_storage_n2o_kgco2eq = self._calculate_digestate_storage_n2o(input_data, c)

        total_kgco2eq = (
            electricity_kgco2eq +
            heat_kgco2eq +
            biogas_processing_kgco2eq +
            biogas_selfconsumption_kgco2eq +
            biogas_upgrading_kgco2eq +
            digestate_storage_methane_kgco2eq +
            digestate_storage_n2o_kgco2eq
        )

        # Normalize to gCO2eq/MJ
        lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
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

    def _calculate_electricity_consumption(self, input_data, c) -> float:
        """Calculate emissions from grid electricity consumption in kgCO2eq."""
        electricity_consumption_kwh = input_data.site_data.electricity_consumption_kwh

        if electricity_consumption_kwh <= 0:
            return 0.0

        ef_electricity = self._find_energy_factor(
            input_data.emission_factors.energy,
            country_code=None,
            method_code="electricity_grid"
        )

        if ef_electricity:
            ef_gco2eq_per_kwh = ef_electricity.value
            if ef_electricity.unit.startswith("kg"):
                ef_gco2eq_per_kwh = ef_gco2eq_per_kwh * 1000.0
        else:
            ef_gco2eq_per_kwh = c.calculation_coefficients.electricity_emission_factor_default_gco2eq_per_kwh

        emission_kgco2eq = (electricity_consumption_kwh * ef_gco2eq_per_kwh) / 1000.0
        return emission_kgco2eq

    def _calculate_heat_consumption(self, input_data, c) -> float:
        """Calculate emissions from external heat sources (natural gas, wood chips) in kgCO2eq."""
        total_emission_kgco2eq = 0.0

        # Natural gas
        if input_data.site_data.natural_gas_consumption_mj is not None:
            natural_gas_mj = input_data.site_data.natural_gas_consumption_mj
            if natural_gas_mj > 0:
                ef_natural_gas = self._find_energy_factor(
                    input_data.emission_factors.energy,
                    country_code=None,
                    method_code="natural_gas"
                )
                if ef_natural_gas:
                    ef_gco2eq_per_mj = ef_natural_gas.value
                    if ef_natural_gas.unit.startswith("kg"):
                        ef_gco2eq_per_mj = ef_gco2eq_per_mj * 1000.0
                else:
                    ef_gco2eq_per_mj = c.calculation_coefficients.natural_gas_emission_factor_default_gco2eq_per_mj
                emission_kgco2eq = (natural_gas_mj * ef_gco2eq_per_mj) / 1000.0
                total_emission_kgco2eq += emission_kgco2eq

        # Wood chips
        if input_data.site_data.wood_chips_consumption_mj is not None:
            wood_chips_mj = input_data.site_data.wood_chips_consumption_mj
            if wood_chips_mj > 0:
                ef_wood = self._find_energy_factor(
                    input_data.emission_factors.energy,
                    country_code=None,
                    method_code="wood_chips"
                )
                if ef_wood:
                    ef_gco2eq_per_mj = ef_wood.value
                    if ef_wood.unit.startswith("kg"):
                        ef_gco2eq_per_mj = ef_gco2eq_per_mj * 1000.0
                else:
                    ef_gco2eq_per_mj = c.calculation_coefficients.wood_chips_emission_factor_default_gco2eq_per_mj
                emission_kgco2eq = (wood_chips_mj * ef_gco2eq_per_mj) / 1000.0
                total_emission_kgco2eq += emission_kgco2eq

        return total_emission_kgco2eq

    def _calculate_biogas_processing(self, input_data, c) -> float:
        """Calculate emissions from biogas leaks (CH4) in kgCO2eq."""
        processing_data = input_data.site_data.biogas_processing

        if processing_data.biogas_leaks_method == "measured":
            biogas_leaks_percent = processing_data.biogas_leaks_percent or 0.0
        elif processing_data.biogas_leaks_method == "default":
            if processing_data.biogas_leaks_scenario_code:
                biogas_leaks_percent = c.default_values.get_biogas_leaks_percent(
                    processing_data.biogas_leaks_scenario_code
                )
            else:
                biogas_leaks_percent = 0.0
        else:
            biogas_leaks_percent = 0.0

        if biogas_leaks_percent <= 0:
            return 0.0

        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        if biomethane_injected_m3 <= 0:
            return 0.0

        ch4_lost_m3 = biomethane_injected_m3 * (biogas_leaks_percent / 100.0)
        ch4_lost_kg = c.convert_ch4_m3_to_kg(ch4_lost_m3)
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = c.convert_ch4_kg_to_co2eq(ch4_lost_kg, gwp_method=gwp_method)

        return emission_kgco2eq

    def _calculate_average_ch4_content(self, input_data, c=None) -> float:
        """
        Calculate the weighted average CH4 content in biogas (%).

        Accepts optional constants parameter for injection; falls back to DEFAULT_CONSTANTS.
        """
        if c is None:
            c = _resolve_constants(None)
        from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm

        if not input_data.feedstock_data:
            return c.default_values.biogas_default_ch4_content_percent

        total_ch4_production = 0.0
        total_weighted_ch4_content = 0.0

        for feedstock in input_data.feedstock_data:
            bmp_aggregated = calculate_aggregated_bmp_nm3ch4_per_tfm(
                bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom or 0.0,
                dry_matter_rate=feedstock.dry_matter_fraction or 0.0,
                organic_matter_rate=feedstock.organic_matter_fraction or 0.0
            )
            ch4_production_m3 = feedstock.quantity_tons * bmp_aggregated
            ch4_content = feedstock.biogas_methane_content_percent or c.default_values.biogas_default_ch4_content_percent

            total_ch4_production += ch4_production_m3
            total_weighted_ch4_content += ch4_content * ch4_production_m3

        if total_ch4_production > 0:
            return total_weighted_ch4_content / total_ch4_production
        return c.default_values.biogas_default_ch4_content_percent

    def _calculate_biogas_selfconsumption(self, input_data, c) -> float:
        """Calculate emissions from biogas self-consumption (boiler + CHP) in kgCO2eq."""
        total_emission_kgco2eq = 0.0

        avg_ch4_content_percent = self._calculate_average_ch4_content(input_data, c)
        lhv_biogas_mj_per_m3 = c.physical.ch4_lhv_mj_per_m3 * (avg_ch4_content_percent / 100.0)

        # ===== BOILER =====
        biogas_self_consumption_boiler_m3 = input_data.site_data.biogas_self_consumption_boiler_m3 or 0.0

        if biogas_self_consumption_boiler_m3 > 0:
            biogas_mj = biogas_self_consumption_boiler_m3 * lhv_biogas_mj_per_m3
            heat_produced_mj = biogas_mj * c.default_values.boiler_thermal_efficiency

            ch4_unburned_g = heat_produced_mj * c.default_values.boiler_unburned_ch4_g_per_mjheat
            ch4_unburned_kg = ch4_unburned_g / 1000.0
            gwp_method = input_data.methodology.gwp_method
            ch4_emission_kgco2eq = c.convert_ch4_kg_to_co2eq(ch4_unburned_kg, gwp_method=gwp_method)

            n2o_unburned_g = heat_produced_mj * c.default_values.boiler_unburned_n2o_g_per_mjheat
            n2o_unburned_kg = n2o_unburned_g / 1000.0
            n2o_emission_kgco2eq = c.convert_n2o_kg_to_co2eq(n2o_unburned_kg, gwp_method=gwp_method)

            total_emission_kgco2eq += ch4_emission_kgco2eq + n2o_emission_kgco2eq

        # ===== CHP =====
        biogas_self_consumption_chp_m3 = input_data.site_data.biogas_self_consumption_chp_m3 or 0.0

        if biogas_self_consumption_chp_m3 > 0:
            biogas_mj = biogas_self_consumption_chp_m3 * lhv_biogas_mj_per_m3

            ch4_volume_m3 = biogas_self_consumption_chp_m3 * (avg_ch4_content_percent / 100.0)
            ch4_unburned_m3 = ch4_volume_m3 * c.default_values.chp_unburned_ch4_percent
            ch4_unburned_kg = c.convert_ch4_m3_to_kg(ch4_unburned_m3)
            gwp_method = input_data.methodology.gwp_method
            ch4_emission_kgco2eq = c.convert_ch4_kg_to_co2eq(ch4_unburned_kg, gwp_method=gwp_method)

            n2o_unburned_g = biogas_mj * c.default_values.chp_unburned_n2o_g_per_mjbiogas
            n2o_unburned_kg = n2o_unburned_g / 1000.0
            n2o_emission_kgco2eq = c.convert_n2o_kg_to_co2eq(n2o_unburned_kg, gwp_method=gwp_method)

            total_emission_kgco2eq += ch4_emission_kgco2eq + n2o_emission_kgco2eq

        return total_emission_kgco2eq

    def _calculate_biogas_upgrading(self, input_data, c) -> float:
        """Calculate emissions from biogas upgrading (CH4 slip in offgas) in kgCO2eq."""
        upgrading_data = input_data.site_data.biogas_upgrading

        if upgrading_data.off_gas_abatement:
            # Oxidised offgas carry no methane, whatever the CO2 unit does
            ch4_slip_percent = 0.0
        else:
            if upgrading_data.ch4_slip_method == "measured":
                ch4_slip_percent = upgrading_data.ch4_slip_measured_percent or 0.0
            elif upgrading_data.ch4_slip_method == "default":
                ch4_slip_percent = c.default_values.get_ch4_slip_percent(upgrading_data.upgrading_technology_code)
            else:
                ch4_slip_percent = 0.0
            ch4_slip_percent *= 1.0 - self._offgas_ch4_recovery_fraction(input_data)

        if ch4_slip_percent <= 0:
            return 0.0

        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        if biomethane_injected_m3 <= 0:
            return 0.0

        ch4_lost_m3 = biomethane_injected_m3 * (ch4_slip_percent / 100.0)
        ch4_lost_kg = c.convert_ch4_m3_to_kg(ch4_lost_m3)
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = c.convert_ch4_kg_to_co2eq(ch4_lost_kg, gwp_method=gwp_method)

        return emission_kgco2eq

    @staticmethod
    def _offgas_ch4_recovery_fraction(input_data) -> float:
        """
        Share of the offgas CH4 the CO2 unit recovers, between 0 and 1.

        NEO-DEM-107: owning a CO2 unit proves nothing about a month it was
        stopped, so only the declared share is deducted from the slip.
        """
        site_data = input_data.site_data
        if not site_data.co2_capture_enabled or site_data.co2_capture_data is None:
            return 0.0
        return site_data.co2_capture_data.offgas_ch4_recovery_percent / 100.0

    @staticmethod
    def _is_phase_separated(storage_data) -> bool:
        """
        Tell whether the solid phase is computed apart from the liquid one.

        NEO-DEM-102: the default CH4 method has no figure for a solid phase, so
        a separation recorded beside it is ignored, N2O included.
        """
        return bool(storage_data.digestate_separated) and storage_data.ch4_emission_method == "measured"

    @staticmethod
    def _liquid_rmp_emission_fraction(storage_data, c) -> float:
        """
        Share of the liquid RMP the storage emits, by RMP measurement method.

        A RMP measured at 20 °C over 60 days already describes the storage: its
        own coefficient applies and the temperature is not read (NEO-DEM-102).
        """
        coefficients = c.calculation_coefficients
        if storage_data.liquid_rmp_method == "20c_60d":
            return coefficients.digestate_liquid_rmp_20c_60d_emission_fraction
        if storage_data.liquid_storage_below_20c is True:
            return coefficients.rmp_temperature_factor_below_20c
        return coefficients.rmp_temperature_factor_above_20c

    def _calculate_digestate_storage_methane(self, input_data, c) -> float:
        """Calculate CH4 emissions from digestate storage in kgCO2eq."""
        storage_data = input_data.site_data.digestate_storage
        method_code = storage_data.ch4_emission_method

        if method_code == "measured":
            # Measured method: each phase has its own RMP, check per-phase
            if not storage_data.digestate_separated:
                if storage_data.liquid_storage_type_code == "closed_gas_tight":
                    return 0.0
            else:
                liquid_gas_tight = storage_data.liquid_storage_type_code == "closed_gas_tight"
                solid_gas_tight = storage_data.solid_storage_type_code == "closed_gas_tight"
                if liquid_gas_tight and solid_gas_tight:
                    return 0.0
            return self._calculate_digestate_storage_methane_measured(input_data, c)
        elif method_code == "default":
            # Default method: residual CH4 is ~100% in liquid phase,
            # so only liquid storage type matters for CH4 emissions
            if storage_data.liquid_storage_type_code == "closed_gas_tight":
                return 0.0
            return self._calculate_digestate_storage_methane_default(input_data, c)
        else:
            return 0.0

    def _calculate_digestate_storage_methane_measured(self, input_data, c) -> float:
        """Calculate CH4 emissions using measured RMP (Remaining Methane Potential)."""
        storage_data = input_data.site_data.digestate_storage

        # Determine digestate quantity
        if storage_data.digestate_quantity_method == "provided":
            if storage_data.raw_digestate_production_tons is None:
                return 0.0
            total_digestate_tons = storage_data.raw_digestate_production_tons
        elif storage_data.digestate_quantity_method == "estimated":
            total_feedstock_tons = sum(
                feedstock.quantity_tons
                for feedstock in input_data.feedstock_data
            )
            total_digestate_tons = total_feedstock_tons * c.calculation_coefficients.digestate_quantity_estimation_factor
        else:
            return 0.0

        if total_digestate_tons <= 0:
            return 0.0

        total_ch4_m3 = 0.0

        if storage_data.liquid_remaining_methane_potential_nm3_per_ton is None:
            return 0.0

        rmp_liquid = storage_data.liquid_remaining_methane_potential_nm3_per_ton

        if storage_data.digestate_separated:
            liquid_digestate_tons = total_digestate_tons * c.calculation_coefficients.digestate_liquid_fraction
            solid_digestate_tons = total_digestate_tons * c.calculation_coefficients.digestate_solid_fraction

            ch4_liquid_m3 = liquid_digestate_tons * rmp_liquid * self._liquid_rmp_emission_fraction(storage_data, c)
            if storage_data.liquid_storage_type_code == "closed_gas_tight":
                ch4_liquid_m3 = 0.0

            if storage_data.solid_remaining_methane_potential_nm3_per_ton is None:
                return 0.0

            rmp_solid = storage_data.solid_remaining_methane_potential_nm3_per_ton

            # The temperature factors are the liquid storage's: a solid pile
            # emits its MCF, whatever its temperature (NEO-DEM-100).
            ch4_solid_m3 = (
                solid_digestate_tons * rmp_solid * c.calculation_coefficients.digestate_solid_rmp_emission_fraction
            )
            if storage_data.solid_storage_type_code == "closed_gas_tight":
                ch4_solid_m3 = 0.0

            total_ch4_m3 = ch4_liquid_m3 + ch4_solid_m3
        else:
            total_ch4_m3 = total_digestate_tons * rmp_liquid * self._liquid_rmp_emission_fraction(storage_data, c)

        if total_ch4_m3 <= 0:
            return 0.0

        ch4_kg = c.convert_ch4_m3_to_kg(total_ch4_m3)
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = c.convert_ch4_kg_to_co2eq(ch4_kg, gwp_method=gwp_method)

        return emission_kgco2eq

    def _calculate_digestate_storage_methane_default(self, input_data, c) -> float:
        """Calculate CH4 emissions using default rates based on site conditions."""
        from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm

        storage_data = input_data.site_data.digestate_storage
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3

        if biomethane_injected_m3 <= 0:
            return 0.0

        hrt_above_100 = storage_data.hydraulic_retention_time_days is not None and storage_data.hydraulic_retention_time_days > 100.0
        has_post_digester = storage_data.post_digester_present is True

        if hrt_above_100 or has_post_digester:
            emission_rate = c.calculation_coefficients.digestate_ch4_emission_rate_hrt_above_100
        else:
            total_ch4_production_m3 = 0.0
            ch4_from_crops_m3 = 0.0
            ch4_from_manure_m3 = 0.0
            ch4_from_biowaste_m3 = 0.0

            for feedstock in input_data.feedstock_data:
                bmp_aggregated_nm3ch4_per_tfm = calculate_aggregated_bmp_nm3ch4_per_tfm(
                    bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
                    dry_matter_rate=feedstock.dry_matter_fraction,
                    organic_matter_rate=feedstock.organic_matter_fraction
                )
                ch4_production_nm3 = feedstock.quantity_tons * bmp_aggregated_nm3ch4_per_tfm
                total_ch4_production_m3 += ch4_production_nm3

                if self._is_crop_feedstock(feedstock):
                    ch4_from_crops_m3 += ch4_production_nm3
                elif self._is_manure_feedstock(feedstock):
                    ch4_from_manure_m3 += ch4_production_nm3
                else:
                    ch4_from_biowaste_m3 += ch4_production_nm3

            if total_ch4_production_m3 <= 0:
                return 0.0

            emission_rate_crops = c.calculation_coefficients.digestate_ch4_emission_rate_crops
            emission_rate_manure = c.calculation_coefficients.digestate_ch4_emission_rate_manure
            emission_rate_biowaste = c.calculation_coefficients.digestate_ch4_emission_rate_biowaste

            emission_rate = (
                (ch4_from_crops_m3 / total_ch4_production_m3) * emission_rate_crops +
                (ch4_from_manure_m3 / total_ch4_production_m3) * emission_rate_manure +
                (ch4_from_biowaste_m3 / total_ch4_production_m3) * emission_rate_biowaste
            )

        ch4_emitted_m3 = biomethane_injected_m3 * emission_rate
        ch4_kg = c.convert_ch4_m3_to_kg(ch4_emitted_m3)
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = c.convert_ch4_kg_to_co2eq(ch4_kg, gwp_method=gwp_method)

        return emission_kgco2eq

    def _calculate_digestate_storage_n2o(self, input_data, c) -> float:
        """Calculate N2O emissions from digestate storage in kgCO2eq."""
        storage_data = input_data.site_data.digestate_storage

        # Step 1: Total nitrogen in feedstocks (kgN)
        total_nitrogen_kg = 0.0
        for feedstock in input_data.feedstock_data:
            if feedstock.nitrogen_content_kgN_per_tfm is None:
                continue
            nitrogen_kg = feedstock.quantity_tons * feedstock.nitrogen_content_kgN_per_tfm
            total_nitrogen_kg += nitrogen_kg

        if total_nitrogen_kg <= 0:
            return 0.0

        # Step 2: Nitrogen loss in digester (6%)
        n_loss = c.digestate_n2o_factors.n_loss_in_digester_percent
        nitrogen_after_digester_kg = total_nitrogen_kg * (1.0 - n_loss)

        # Step 3: Total TAN (60% of nitrogen)
        total_tan_kg = nitrogen_after_digester_kg * c.digestate_n2o_factors.tan_fraction

        # Step 4: Liquid/solid phase separation
        is_separated = self._is_phase_separated(storage_data)
        if is_separated:
            nitrogen_liquid_kg = nitrogen_after_digester_kg * c.digestate_n2o_factors.nitrogen_liquid_fraction
            nitrogen_solid_kg = nitrogen_after_digester_kg * c.digestate_n2o_factors.nitrogen_solid_fraction
            tan_liquid_kg = total_tan_kg * c.digestate_n2o_factors.tan_liquid_fraction
            tan_solid_kg = total_tan_kg * c.digestate_n2o_factors.tan_solid_fraction
        else:
            nitrogen_liquid_kg = nitrogen_after_digester_kg
            nitrogen_solid_kg = 0.0
            tan_liquid_kg = total_tan_kg
            tan_solid_kg = 0.0

        # Step 5: N2O emissions per phase
        liquid_storage_type = storage_data.liquid_storage_type_code
        n2o_molar_factor = c.digestate_n2o_factors.n2o_molar_conversion_factor

        # Liquid phase - direct
        ef_direct_liquid = c.digestate_n2o_factors.get_n2o_direct_ef(liquid_storage_type, is_solid_with_additives=False)
        n2o_direct_liquid_kg = tan_liquid_kg * ef_direct_liquid * n2o_molar_factor

        # Liquid phase - indirect NH3
        ef_indirect_nh3_liquid = c.digestate_n2o_factors.get_n2o_indirect_nh3_ef(liquid_storage_type, is_solid=False)
        n2o_indirect_nh3_liquid_kg = nitrogen_liquid_kg * ef_indirect_nh3_liquid * n2o_molar_factor

        # Liquid phase - indirect leaching
        ef_indirect_leaching_liquid = c.digestate_n2o_factors.get_n2o_indirect_leaching_ef()
        n2o_indirect_leaching_liquid_kg = nitrogen_liquid_kg * ef_indirect_leaching_liquid * n2o_molar_factor

        # Solid phase
        n2o_direct_solid_kg = 0.0
        n2o_indirect_nh3_solid_kg = 0.0
        n2o_indirect_leaching_solid_kg = 0.0

        if is_separated and storage_data.solid_storage_type_code:
            solid_storage_type = storage_data.solid_storage_type_code

            ef_direct_solid = c.digestate_n2o_factors.get_n2o_direct_ef(solid_storage_type)
            n2o_direct_solid_kg = tan_solid_kg * ef_direct_solid * n2o_molar_factor

            ef_indirect_nh3_solid = c.digestate_n2o_factors.get_n2o_indirect_nh3_ef(solid_storage_type, is_solid=True)
            n2o_indirect_nh3_solid_kg = nitrogen_solid_kg * ef_indirect_nh3_solid * n2o_molar_factor

            ef_indirect_leaching_solid = c.digestate_n2o_factors.get_n2o_indirect_leaching_ef()
            n2o_indirect_leaching_solid_kg = nitrogen_solid_kg * ef_indirect_leaching_solid * n2o_molar_factor

        # Step 6: Total N2O
        total_n2o_kg = (
            n2o_direct_liquid_kg + n2o_indirect_nh3_liquid_kg + n2o_indirect_leaching_liquid_kg +
            n2o_direct_solid_kg + n2o_indirect_nh3_solid_kg + n2o_indirect_leaching_solid_kg
        )

        # Step 7: Convert to kgCO2eq
        gwp_method = input_data.methodology.gwp_method
        emission_kgco2eq = c.convert_n2o_kg_to_co2eq(total_n2o_kg, gwp_method=gwp_method)

        return emission_kgco2eq

    def _find_energy_factor(self, energy_factors: list, country_code: str = None, method_code: str = None):
        """Find the matching energy emission factor."""
        for factor in energy_factors:
            if method_code and factor.method_code.lower() != method_code.lower():
                continue
            if country_code and factor.country_code.upper() != country_code.upper():
                continue
            return factor
        return None

    def _is_crop_feedstock(self, feedstock) -> bool:
        """Determine if a feedstock is a crop."""
        return bool(feedstock.is_crop)

    def _is_manure_feedstock(self, feedstock) -> bool:
        """Determine if a feedstock is manure."""
        return bool(feedstock.is_manure)
