# Bilan des constantes centralisées dans DEFAULT_CONSTANTS

## Vue d'ensemble

Toutes les constantes utilisées dans le calculateur GES sont maintenant centralisées dans `app/utils/calculation_constants.py` via l'instance `DEFAULT_CONSTANTS`. Cette centralisation permet :
- **Traçabilité** : Chaque constante a une source et une version documentées
- **Maintenabilité** : Un seul endroit pour modifier les valeurs
- **Versioning** : Possibilité de gérer différentes versions de constantes
- **Testabilité** : Facilite les tests et la validation

---

## Structure de DEFAULT_CONSTANTS

`DEFAULT_CONSTANTS` est une instance de `CalculationConstants` qui contient 5 catégories principales :

1. **`physical`** : `PhysicalConstants` - Propriétés physiques des gaz
2. **`gwp`** : `GWPConstants` - Potentiels de réchauffement global
3. **`default_values`** : `DefaultValuesConstants` - Valeurs par défaut (technologies, scénarios)
4. **`calculation_coefficients`** : `CalculationCoefficientsConstants` - Coefficients de calcul
5. **`digestate_n2o_factors`** : `DigestateN2OFactorsConstants` - Facteurs N2O pour le digestat

---

## 1. CONSTANTES PHYSIQUES (`DEFAULT_CONSTANTS.physical`)

### Conversions
- **`mj_to_kwh`** : `0.277778` - Conversion MJ → kWh
  - Source : Standards physiques
  - Utilisé dans : Conversions énergétiques

### Propriétés CH4
- **`ch4_lhv_mj_per_kg`** : `50.0` MJ/kg - Pouvoir calorifique inférieur CH4 (masse)
- **`ch4_lhv_mj_per_m3`** : `35.8` MJ/m³ - Pouvoir calorifique inférieur CH4 (volume)
- **`ch4_volumic_mass_kg_per_m3`** : `0.717` kg/m³ - Masse volumique CH4
- **`ch4_lhv_kwh_per_kg`** : Propriété calculée (50.0 × 0.277778 = 13.8889 kWh/kg)
- **`ch4_lhv_kwh_per_m3`** : Propriété calculée (35.8 × 0.277778 = 9.9444 kWh/m³)
  - Source : IPCC, standards physiques
  - Utilisé dans : `ep.py` (calculs d'autoconsommation, épuration)

### Propriétés CO2
- **`co2_volumic_mass_kg_per_m3`** : `1.977` kg/m³ - Masse volumique CO2
  - Source : Standards physiques
  - Utilisé dans : Conversions volume/masse CO2

### Propriétés N2O
- **`n2o_volumic_mass_kg_per_m3`** : `1.978` kg/m³ - Masse volumique N2O
  - Source : Standards physiques
  - Utilisé dans : Conversions volume/masse N2O

---

## 2. VALEURS GWP (`DEFAULT_CONSTANTS.gwp`)

### RED-CI
- **`red_ci_ch4`** : `25.0` - GWP CH4 selon RED-CI
- **`red_ci_n2o`** : `298.0` - GWP N2O selon RED-CI
  - Source : RED II
  - Utilisé dans : Calculs RED-CI

### AR5 (100 ans)
- **`ar5_100_ch4`** : `27.0` - GWP CH4 selon AR5 (100 ans)
- **`ar5_100_n2o`** : `273.0` - GWP N2O selon AR5 (100 ans)
  - Source : IPCC AR5
  - Utilisé dans : Calculs par défaut (méthode AR5_100)

### AR6 (100 ans)
- **`ar6_100_ch4`** : `27.9` - GWP CH4 selon AR6 (100 ans)
- **`ar6_100_n2o`** : `273.0` - GWP N2O selon AR6 (100 ans)
  - Source : IPCC AR6
  - Utilisé dans : Calculs AR6

### Méthode `get_gwp(method)`
Retourne un dictionnaire `{"ch4": float, "n2o": float, "co2": 1.0}` selon la méthode :
- `"RED_CI"` → RED-CI values
- `"AR5_100"` → AR5 100 ans (défaut)
- `"AR6_100"` → AR6 100 ans

**Utilisé dans** : Tous les calculateurs de phases (conversions CH4/N2O → CO₂eq)

---

## 3. VALEURS PAR DÉFAUT (`DEFAULT_CONSTANTS.default_values`)

### CH4 slip par technologie d'épuration
**Architecture** : Constantes individuelles (source de vérité) + dictionnaire construit dynamiquement

**Constantes individuelles** (accessibles directement) :
- **`CH4_SLIP_PSA`** : `3.0%` - Pressure Swing Adsorption
- **`CH4_SLIP_WATER_SCRUBBING`** : `1.5%` - Water scrubbing
- **`CH4_SLIP_ORGANIC_SOLVENTS`** : `0.1%` - Absorption with organic solvents
- **`CH4_SLIP_AMINE_SCRUBBING`** : `0.1%` - Amine scrubbing
- **`CH4_SLIP_MEMBRANE`** : `0.75%` - Membrane separation
  - Source : JRC 2024
  - Utilisé dans : `ep.py` (`_calculate_biogas_upgrading`)

**Dictionnaire** (`@property ch4_slip_by_technology`) :
- Construit dynamiquement depuis les constantes individuelles
- Inclut les alias (`"psa"` → `CH4_SLIP_PSA`, `"membrane"` → `CH4_SLIP_MEMBRANE`)
- Utilisé par `get_ch4_slip_percent()` pour la recherche par code technologie

**Avantages** :
- ✅ Type safety : constantes individuelles avec auto-complétion IDE
- ✅ Pas de duplication : dictionnaire construit depuis les constantes
- ✅ Référence directe possible : `DEFAULT_CONSTANTS.default_values.CH4_SLIP_PSA`
- ✅ Compatibilité : méthodes `get_ch4_slip_percent()` fonctionnent toujours

### Scénarios de fuites biogaz
**Architecture** : Constantes individuelles (source de vérité) + dictionnaire construit dynamiquement

**Constantes individuelles** (accessibles directement) :
- **`BIOGAS_LEAKS_BEST_PRACTICE_ADEME_FR`** : `0.3%` - Best practice ADEME (France)
- **`BIOGAS_LEAKS_BEST_PRACTICE_JRC`** : `0.5%` - Best practice JRC
- **`BIOGAS_LEAKS_STANDARD_ISCC`** : `1.0%` - Standard ISCC
  - Source : ADEME (France), JRC, ISCC
  - Utilisé dans : `ep.py` (`_calculate_biogas_leaks`)

**Dictionnaire** (`@property biogas_leaks_scenarios`) :
- Construit dynamiquement depuis les constantes individuelles
- Utilisé par `get_biogas_leaks_percent()` pour la recherche par code scénario

**Avantages** :
- ✅ Type safety : constantes individuelles avec auto-complétion IDE
- ✅ Pas de duplication : dictionnaire construit depuis les constantes
- ✅ Référence directe possible : `DEFAULT_CONSTANTS.default_values.BIOGAS_LEAKS_BEST_PRACTICE_ADEME_FR`
- ✅ Compatibilité : méthodes `get_biogas_leaks_percent()` fonctionnent toujours

### Facteurs d'autoconsommation biogaz - Chaudière (BOILER)
- **`boiler_thermal_efficiency`** : `0.90` (90%) - Efficacité thermique MJheat/MJgas
- **`boiler_unburned_ch4_g_per_mjheat`** : `0.0028` g CH4/MJheat - CH4 imbrûlé
- **`boiler_unburned_n2o_g_per_mjheat`** : `0.00112` g N2O/MJheat - N2O imbrûlé
  - Source : JRC 2017 - "Solid and gaseous bioenergy pathways: input values and GHG emissions"
  - Utilisé dans : `ep.py` (`_calculate_biogas_self_consumption`)

### Facteurs d'autoconsommation biogaz - Cogénération (CHP)
- **`chp_unburned_ch4_percent`** : `0.017` (1.7%) - % CH4 imbrûlé dans le biogaz consommé
- **`chp_unburned_n2o_g_per_mjbiogas`** : `0.00141` g N2O/MJbiogas - N2O imbrûlé
  - Source : JRC 2017
  - Utilisé dans : `ep.py` (`_calculate_biogas_self_consumption`)

### Méthodes utilitaires
- **`get_ch4_slip_percent(technology_code)`** : Retourne le % CH4 slip selon la technologie
- **`get_biogas_leaks_percent(scenario_code)`** : Retourne le % de fuites selon le scénario

---

## 4. COEFFICIENTS DE CALCUL (`DEFAULT_CONSTANTS.calculation_coefficients`)

### Facteurs N2O (IPCC Guidelines)
- **`n2o_direct_emission_factor`** : `0.01` kg N2O-N / kg N appliqué
- **`n2o_indirect_nh3_factor`** : `0.01` kg N2O-N / kg NH3 volatilisé
- **`n2o_indirect_no3_factor`** : `0.0075` kg N2O-N / kg NO3 lixivié
  - Source : IPCC Guidelines
  - Utilisé dans : Calculs N2O (EEC, EP)

### Facteur d'émission pour le retournement de prairies permanentes (El)
- **`grassland_destruction_ef_kgco2eq_per_ha`** : `4150.0` kgCO₂eq/ha (4.15 tCO₂eq/ha)
  - Source : RED II
  - Utilisé dans : `el.py` (`calculate_land_use_change_emissions`)

### Facteur de crédit carbone pour les effluents d'élevage (Esca)
- **`effluent_carbon_credit_kgco2eq_per_ton_om`** : `771.0` kgCO₂eq/tonne de matière organique
  - Source : RED II
  - Utilisé dans : `esca.py` (`calculate_soil_carbon_storage_credits`)

---

## 5. FACTEURS N2O DIGESTAT (`DEFAULT_CONSTANTS.digestate_n2o_factors`)

### Facteur de conversion massique
- **`n2o_molar_conversion_factor`** : `44.0 / 28.0 = 1.5714` - Conversion N → N2O (masse molaire)
  - Source : Masse molaire N2O = 44, 2N = 28
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Facteurs d'émission N2O directs par type de stockage
- **`n2o_direct_ef_by_storage_type`** : Dictionnaire (kg N-N2O / kg TAN)
  - Phase liquide :
    - `"open_without_crust"` : `0.0`
    - `"open_with_crust"` : `0.01` (1%)
    - `"open_with_straw"` : `0.0`
    - `"open_with_pellets"` : `0.0`
    - `"covered_floating_plastic"` : `0.0`
    - `"covered_tent_no_crust"` : `0.0`
    - `"covered_tent_with_crust"` : `0.01` (1%)
    - `"covered_concrete_no_crust"` : `0.0`
    - `"covered_concrete_with_crust"` : `0.01` (1%)
  - Phase solide :
    - `"solid_open_standard"` : `0.02` (2%)
    - `"solid_open_with_additives"` : `0.02` (2%, abattement appliqué séparément)
  - Stockage fermé :
    - `"closed_gas_tight"` : `0.0`
  - Source : Guidebook EMEP/EEA 2019 (chap. 3.B Manure management), Table 3.8
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Facteurs d'émission N2O indirects via NH3 par type de stockage
- **`n2o_indirect_nh3_ef_by_storage_type`** : Dictionnaire (kg N-N2O / kg N)
  - Phase liquide :
    - `"open_without_crust"` : `0.0015` (0.15%)
    - `"open_with_crust"` : `0.000825` (0.0825%)
    - `"open_with_straw"` : `0.0003` (0.03%)
    - `"open_with_pellets"` : `0.000225` (0.0225%)
    - `"covered_floating_plastic"` : `0.000225` (0.0225%)
    - `"covered_tent_no_crust"` : `0.00015` (0.015%)
    - `"covered_tent_with_crust"` : `0.00015` (0.015%)
    - `"covered_concrete_no_crust"` : `0.00015` (0.015%)
    - `"covered_concrete_with_crust"` : `0.00015` (0.015%)
  - Phase solide :
    - `"solid_open_standard"` : `0.00192` (0.192%)
    - `"solid_open_with_additives"` : `0.00192` (0.192%)
  - Stockage fermé :
    - `"closed_gas_tight"` : `0.0`
  - Source : Calculé à partir des valeurs de la base de données Neometh
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Facteurs d'émission N2O indirects via lixiviation
- **`n2o_indirect_leaching_ef`** : `0.0` kg N-N2O / kg N
  - Source : Justification technique (stockages étanches au sol)
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Constantes de calcul
- **`n_loss_in_digester_percent`** : `0.06` (6%) - Perte d'azote dans le digesteur
  - Source : JRC 2017
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Répartition azote après séparation
- **`nitrogen_liquid_fraction`** : `0.70` (70%) - Azote total dans la phase liquide
- **`nitrogen_solid_fraction`** : `0.30` (30%) - Azote total dans la phase solide
- **`tan_liquid_fraction`** : `0.75` (75%) - TAN dans la phase liquide
- **`tan_solid_fraction`** : `0.25` (25%) - TAN dans la phase solide
  - Source : Nutrient Recovery by Biogas Digestate Processing, IEA Bioenergy
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Proportion TAN dans l'azote total
- **`tan_fraction`** : `0.60` (60%) - TAN dans l'azote total
  - Source : Guidebook EMEP/EEA 2019, Table 3.8
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Facteurs de volatilisation NH3
- **`ef_nh3_volatilization_liquid`** : `0.25` (25%) - % TAN volatilisé en NH3 (phase liquide)
- **`ef_nh3_volatilization_solid`** : `0.32` (32%) - % TAN volatilisé en NH3 (phase solide)
  - Source : EMEP/EEA Guidebook 2019, Table 3.9 "Dairy cattle"
  - Utilisé dans : Calculs indirects N2O via NH3

### Facteur de conversion NH3 → N2O (EF4)
- **`ef4_nh3_to_n2o`** : `0.01` (1%) - % N-NH3 converti en N-N2O
  - Source : IPCC 2019, Chapter 11
  - Utilisé dans : Calculs indirects N2O via NH3

### Facteurs d'abattement NH3 par type de stockage
- **`nh3_abatement_factor_by_storage_type`** : Dictionnaire (facteur multiplicatif 0-1)
  - `"open_without_crust"` : `1.0` (pas de réduction)
  - `"open_with_crust"` : `0.55` (réduction 45%)
  - `"open_with_straw"` : `0.20` (réduction 80%)
  - `"open_with_pellets"` : `0.15` (réduction 85%)
  - `"covered_floating_plastic"` : `0.15` (réduction 85%)
  - `"covered_tent_no_crust"` : `0.10` (réduction 90%)
  - `"covered_tent_with_crust"` : `0.10` (réduction 90%)
  - `"covered_concrete_no_crust"` : `0.10` (réduction 90%)
  - `"covered_concrete_with_crust"` : `0.10` (réduction 90%)
  - `"closed_gas_tight"` : `0.0` (réduction 100%)
  - Source : Guide sur le biogaz, FNR 2010, Tableau 10.5
  - Utilisé dans : Calculs indirects N2O via NH3 (phase liquide uniquement)

### Facteur d'abattement N2O direct pour phase solide avec additifs
- **`n2o_direct_abatement_factor_solid_with_additives`** : `0.5` (réduction 50%)
  - Source : Table 10.21 - IPCC 2019 Chapter 10
  - Utilisé dans : `ep.py` (`_calculate_digestate_storage_n2o_emissions`)

### Méthodes utilitaires
- **`get_n2o_direct_ef(storage_type_code, is_solid_with_additives)`** : Retourne le facteur d'émission N2O direct
- **`get_n2o_indirect_nh3_ef(storage_type_code, is_solid)`** : Retourne le facteur d'émission N2O indirect via NH3
- **`get_n2o_indirect_leaching_ef(storage_type_code)`** : Retourne le facteur d'émission N2O indirect via lixiviation

---

## Méthodes utilitaires de DEFAULT_CONSTANTS

### Conversions
- **`convert_ch4_m3_to_kg(ch4_volume_m3)`** : Convertit m³ CH4 → kg CH4
- **`convert_ch4_kg_to_co2eq(ch4_mass_kg, gwp_method)`** : Convertit kg CH4 → kg CO₂eq
- **`convert_n2o_kg_to_co2eq(n2o_mass_kg, gwp_method)`** : Convertit kg N2O → kg CO₂eq
- **`get_gwp(method)`** : Retourne les valeurs GWP selon la méthode

---

## Utilisation dans les calculateurs

### `ep.py` (Émissions du site - Process)
- **`DEFAULT_CONSTANTS.physical.ch4_lhv_mj_per_m3`** : Calcul LHV biogaz
- **`DEFAULT_CONSTANTS.default_values.get_ch4_slip_percent()`** : CH4 slip épuration
- **`DEFAULT_CONSTANTS.default_values.get_biogas_leaks_percent()`** : Fuites biogaz
- **`DEFAULT_CONSTANTS.default_values.boiler_thermal_efficiency`** : Efficacité chaudière
- **`DEFAULT_CONSTANTS.default_values.boiler_unburned_ch4_g_per_mjheat`** : CH4 imbrûlé chaudière
- **`DEFAULT_CONSTANTS.default_values.boiler_unburned_n2o_g_per_mjheat`** : N2O imbrûlé chaudière
- **`DEFAULT_CONSTANTS.default_values.chp_unburned_ch4_percent`** : CH4 imbrûlé CHP
- **`DEFAULT_CONSTANTS.default_values.chp_unburned_n2o_g_per_mjbiogas`** : N2O imbrûlé CHP
- **`DEFAULT_CONSTANTS.convert_ch4_m3_to_kg()`** : Conversions CH4
- **`DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq()`** : Conversions CH4 → CO₂eq
- **`DEFAULT_CONSTANTS.convert_n2o_kg_to_co2eq()`** : Conversions N2O → CO₂eq
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.n_loss_in_digester_percent`** : Perte azote digesteur
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.tan_fraction`** : Proportion TAN
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.nitrogen_liquid_fraction`** : Répartition azote liquide
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.nitrogen_solid_fraction`** : Répartition azote solide
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.tan_liquid_fraction`** : Répartition TAN liquide
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.tan_solid_fraction`** : Répartition TAN solide
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.n2o_molar_conversion_factor`** : Conversion N → N2O
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_direct_ef()`** : Facteurs N2O directs
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_indirect_nh3_ef()`** : Facteurs N2O indirects NH3
- **`DEFAULT_CONSTANTS.digestate_n2o_factors.get_n2o_indirect_leaching_ef()`** : Facteurs N2O indirects lixiviation

### `el.py` (Changement d'affectation des terres)
- **`DEFAULT_CONSTANTS.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha`** : Facteur destruction prairies

### `esca.py` (Crédits carbone sol)
- **`DEFAULT_CONSTANTS.calculation_coefficients.effluent_carbon_credit_kgco2eq_per_ton_om`** : Crédit carbone effluents

### Autres phases (EEC, ETD, EP, EU, ECCR, ECCS)
- **`DEFAULT_CONSTANTS.get_gwp()`** : Valeurs GWP pour conversions
- **`DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq()`** : Conversions CH4 → CO₂eq
- **`DEFAULT_CONSTANTS.convert_n2o_kg_to_co2eq()`** : Conversions N2O → CO₂eq

---

## Fichiers supprimés (migration complète)

Les fichiers suivants ont été supprimés car leurs constantes sont maintenant dans `DEFAULT_CONSTANTS` :
- ❌ `app/utils/biogas_upgrading_ch4_slip_defaults.py` (dupliqué dans `default_values.ch4_slip_by_technology`)
- ❌ `app/utils/biogas_leaks_scenarios.py` (dupliqué dans `default_values.biogas_leaks_scenarios`)

**Note** : Les fichiers suivants sont conservés pour référence mais ne sont plus utilisés :
- ⚠️ `app/utils/biogas_selfconsumption_factors.py` (migré vers `default_values`)
- ⚠️ `app/utils/digestate_n2o_factors.py` (migré vers `digestate_n2o_factors`)

---

## Tests mis à jour

- ✅ `test_biogas_selfconsumption.py` : Utilise maintenant `DEFAULT_CONSTANTS.default_values`
- ✅ `test_n2o_detailed.py` : Utilise maintenant `DEFAULT_CONSTANTS.digestate_n2o_factors`

---

## Résumé

**Total de constantes centralisées** : ~50+ constantes organisées en 5 catégories

**Avantages de la centralisation** :
1. ✅ **Traçabilité** : Chaque constante a une source documentée
2. ✅ **Maintenabilité** : Un seul endroit pour modifier les valeurs
3. ✅ **Versioning** : Structure prête pour gérer différentes versions
4. ✅ **Testabilité** : Facilite les tests unitaires et de régression
5. ✅ **Cohérence** : Évite les duplications et incohérences

**Prochaines étapes possibles** :
- Externaliser certaines constantes vers une base de données
- Ajouter un système de versioning pour les constantes
- Créer des tests de validation pour chaque constante
- Documenter les sources avec URLs complètes

