"""
Phase Esca : Émissions évitées par amélioration des pratiques agricoles
(Improved Agricultural Practices)

Se décompose en deux parties :
1. Partie culture : crédits carbone accumulation de carbone dans les sols (soil_carbon_storage)
2. Partie effluents d'élevage : carbone évité par meilleure gestion des effluents

Toutes les émissions sont calculées en brut (kgCO₂eq) et normalisées à la fin par MJ.

SIGN CONVENTION -- CLIENT DECISION D-2, BINDING
================================================
**A NEGATIVE Esca IS A CARBON CREDIT (soil carbon SEQUESTRATION).
A POSITIVE Esca IS A NET EMISSION (soil carbon LOSS.)**

Regulatory reference: Directive (EU) 2018/2001 (RED II) as amended by
Directive (EU) 2023/2413 (RED III), **Annex V, part C, point 1**:

    E = eec + el + ep + etd + eu - esca - eccs - eccr

The three saving terms are SUBTRACTED. This engine instead carries them already
signed and ADDS the nine coefficients, so a saving is a negative number. The
convention is therefore identical for ``e_sca``, ``e_ccs`` and ``e_ccr``, and
the latter two are already produced negative by ``eccr_eccs.py``.

**The value supplied by the caller is transmitted with its sign untouched.**

History, because the correction moved a golden and must stay explainable: this
module used to coerce every positive ``soil_carbon_delta_kgco2eq_per_tfm`` to
its opposite, twice (once in the accumulation loop, once in the per-source
detail block). A user declaring a soil carbon LOSS of +30 kgCO2eq/tFM received
a CREDIT of -30 instead, and the loss case was simply unrepresentable. The two
coercions are removed under D-2. The effluent branch is unaffected: its credit
is a computed quantity, not a user input, and it is negated at the point of
computation on purpose.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


def _resolve_soil_carbon_delta_kgco2eq_per_tfm(feedstock):
    """
    Read the soil carbon variation of a feedstock, whatever carries it.

    Two sources exist and the schema makes them mutually exclusive:
    ``soil_carbon_intensity_kgco2eq_per_tfm`` at feedstock level, available to
    crops and non-crops alike, and
    ``crop_attributes.soil_carbon_delta_kgco2eq_per_tfm``, the developer path's
    crop ITK field. The feedstock-level field wins when both somehow reach
    here.

    The sign is NOT touched (decision D-2): negative is a sequestration credit,
    positive is a soil carbon loss, i.e. a net emission.

    Args:
        feedstock: FeedstockData being evaluated

    Returns:
        Signed intensity in kgCO2eq per tonne of fresh matter, or 0.0 when the
        feedstock declares none
    """
    direct = getattr(feedstock, "soil_carbon_intensity_kgco2eq_per_tfm", None)
    if direct is not None:
        return direct
    crop_attributes = feedstock.crop_attributes
    if crop_attributes is not None:
        delta = crop_attributes.soil_carbon_delta_kgco2eq_per_tfm
        if delta is not None:
            return delta
    return 0.0


class EscaCalculator:
    """Calculateur pour la phase Esca (amélioration des pratiques agricoles)"""

    def calculate(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule les émissions évitées Esca (amélioration des pratiques agricoles) en kgCO₂eq (brut)
        et le coefficient Esca en gCO₂eq/MJ pour chaque feedstock
        
        Returns:
            {
                # Signed, D-2: negative = carbon credit, positive = net emission
                "total_kgco2eq": float,
                "by_feedstock": [...]  # Détails par feedstock avec esca_kgco2eq et esca_coefficient_gco2eq_per_mj
            }
        """
        c = _resolve_constants(constants)
        total_esca_kgco2eq = 0.0
        feedstock_details = []

        # Récupérer le LHV (on assimile biométhane à CH₄)
        lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
        
        # Énergie réelle totale basée sur le biométhane injecté
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        total_real_energy_mj = biomethane_injected_m3 * lhv_mj_per_m3 if biomethane_injected_m3 > 0 else 0.0
        
        # 1) Calculer les énergies théoriques par feedstock (pour les fractions énergétiques Sn)
        theoretical_energies_mj = []
        total_theoretical_energy_mj = 0.0
        for feedstock in input_data.feedstock_data:
            # BMP agrégé en Nm³CH₄/tFM
            bmp_aggregated_nm3ch4_per_tfm = calculate_aggregated_bmp_nm3ch4_per_tfm(
                bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
                organic_matter_rate=feedstock.organic_matter_fraction,
                dry_matter_rate=feedstock.dry_matter_fraction
            )
            # Production théorique de CH₄ (Nm³)
            ch4_production_nm3 = feedstock.quantity_tons * bmp_aggregated_nm3ch4_per_tfm
            # Énergie théorique associée à ce feedstock
            energy_theoretical_mj = ch4_production_nm3 * lhv_mj_per_m3
            theoretical_energies_mj.append(energy_theoretical_mj)
            total_theoretical_energy_mj += energy_theoretical_mj
        
        # 2) Calculer les émissions évitées et les coefficients unitaires par feedstock
        for idx, feedstock in enumerate(input_data.feedstock_data):
            esca_kgco2eq = 0.0

            # PARTIE 1 : variation de stock de carbone du sol
            # Two sources, mutually exclusive at the schema level: the
            # feedstock-level intensity, which any material may carry
            # (including a non-crop, which has no crop_attributes at all), and
            # the crop ITK field of the developer path.
            # D-2: the sign is transmitted as supplied. Negative = credit,
            # positive = net emission.
            delta_value = _resolve_soil_carbon_delta_kgco2eq_per_tfm(feedstock)
            if delta_value:
                crop_carbon_credit = feedstock.quantity_tons * delta_value
                esca_kgco2eq += crop_carbon_credit

            # PARTIE 2 : Crédits carbone pour les effluents d'élevage
            if self._is_effluent_feedstock(feedstock):
                # Calcul : quantité (tFM) × %MS × %MO × 771 kgCO₂eq/tOM
                # La quantité en matière organique = quantité (tFM) × %MS × %MO
                quantity_organic_matter_tons = (
                    feedstock.quantity_tons *
                    feedstock.dry_matter_fraction *
                    feedstock.organic_matter_fraction
                )
                
                # Crédit carbone pour les effluents (négatif car crédit)
                effluent_ef = c.calculation_coefficients.effluent_carbon_credit_kgco2eq_per_ton_om
                effluent_carbon_credit = (
                    quantity_organic_matter_tons *
                    effluent_ef *
                    -1.0  # Rendre négatif dès le calcul
                )
                esca_kgco2eq += effluent_carbon_credit
            
            # Calculer la fraction énergétique Sn de ce feedstock (basée sur l'énergie théorique)
            if total_theoretical_energy_mj > 0:
                sn = theoretical_energies_mj[idx] / total_theoretical_energy_mj
            else:
                sn = 0.0
            
            # Énergie réelle associée à ce feedstock : biométhane injecté × Sn
            if total_real_energy_mj > 0 and sn > 0:
                energy_real_mj_for_feedstock = total_real_energy_mj * sn
            else:
                energy_real_mj_for_feedstock = 0.0
            
            # Coefficient Esca en gCO₂eq/MJ (négatif car crédit) basé sur l'énergie réelle
            if energy_real_mj_for_feedstock > 0:
                esca_coefficient_gco2eq_per_mj = (esca_kgco2eq * 1000.0) / energy_real_mj_for_feedstock
            else:
                esca_coefficient_gco2eq_per_mj = 0.0
            
            total_esca_kgco2eq += esca_kgco2eq
            
            # Détails par source
            crop_credit = 0.0
            effluent_credit = 0.0
            # Same resolution and the same D-2 sign passthrough as above; the
            # second occurrence of the removed flip lived here.
            detail_delta_value = _resolve_soil_carbon_delta_kgco2eq_per_tfm(feedstock)
            if detail_delta_value:
                crop_credit = feedstock.quantity_tons * detail_delta_value


            if self._is_effluent_feedstock(feedstock):
                quantity_organic_matter_tons = (
                    feedstock.quantity_tons *
                    feedstock.dry_matter_fraction *
                    feedstock.organic_matter_fraction
                )
                effluent_ef = c.calculation_coefficients.effluent_carbon_credit_kgco2eq_per_ton_om
                effluent_credit = (
                    quantity_organic_matter_tons *
                    effluent_ef *
                    -1.0  # Rendre négatif dès le calcul
                )
            
            feedstock_details.append({
                "feedstock_index": idx,
                "category_code": feedstock.category_code,
                "esca_kgco2eq": esca_kgco2eq,
                "esca_coefficient_gco2eq_per_mj": esca_coefficient_gco2eq_per_mj,
                # On conserve pour information l'énergie théorique produite par ce feedstock
                "energy_produced_mj": theoretical_energies_mj[idx],
                "crop_carbon_credit_kgco2eq": crop_credit,
                "effluent_carbon_credit_kgco2eq": effluent_credit,
            })
        
        return {
            "total_kgco2eq": total_esca_kgco2eq,
            "by_feedstock": feedstock_details,
        }
    
    def _is_effluent_feedstock(self, feedstock) -> bool:
        """
        Détermine si un feedstock est un effluent d'élevage
        
        Utilise uniquement le booléen is_manure fourni en entrée.
        
        Args:
            feedstock: Objet FeedstockData (ou équivalent) contenant is_manure
            
        Returns:
            True si c'est un effluent d'élevage, False sinon
        """
        # La logique de type d'intrant ne dépend plus de la base interne :
        # l'utilisateur doit renseigner explicitement is_manure pour chaque intrant.
        return bool(feedstock.is_manure)

