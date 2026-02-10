# Bilan des constantes par phase de calcul

## Vue d'ensemble

Ce document récapitule toutes les constantes utilisées dans chaque phase de calcul, leur source de vérité, et leur localisation dans `DEFAULT_CONSTANTS`.

---

## Phase EL (Land Use Change - Changement d'affectation des terres)

**Fichier** : `app/engine/phases/el.py`

### Fonction principale : `ElCalculator.calculate()`

**Poste de calcul** : Émissions liées au retournement de prairies permanentes

**Formule** :
```
Émissions = surface (ha) × facteur d'émission (kgCO₂eq/ha)
```

**Sources de données** :

| Donnée | Source | Localisation | Valeur |
|--------|--------|--------------|--------|
| **Surface prairie retournée** | FORMULAIRE | `feedstock.crop_attributes.converted_grassland_area_ha` | - |
| **Facteur d'émission destruction prairies** | CONSTANTES | `DEFAULT_CONSTANTS.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha` | `4150.0 kgCO₂eq/ha` |
| **BMP feedstocks** | FORMULAIRE | `feedstock.methane_potential_m3_per_tom` | - |
| **Fraction MO/MS** | FORMULAIRE | `feedstock.organic_matter_fraction`, `dry_matter_fraction` | - |
| **LHV biométhane** | FORMULAIRE | `site_data.biomethane_lower_heating_value_mj_per_m3` | - |

**Code** :
```python
grassland_area_ha = feedstock.crop_attributes.converted_grassland_area_ha  # FORMULAIRE
grassland_ef = DEFAULT_CONSTANTS.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha  # CONSTANTES
el_kgco2eq = grassland_area_ha * grassland_ef
```

**Statut** : ✅ Toutes les constantes sont dans `DEFAULT_CONSTANTS`

---

## Phase ESCA (Soil Carbon Storage Credits - Crédits carbone sol)

**Fichier** : `app/engine/phases/esca.py`

### Fonction principale : `EscaCalculator.calculate()`

**Postes de calcul** :
1. Crédits carbone pour les cultures (soil_carbon_storage)
2. Crédits carbone pour les effluents d'élevage

**Formule** :
```
Cultures : quantité (tFM) × soil_carbon_delta (kgCO₂eq/tFM)
Effluents : quantité (tOM) × facteur crédit (kgCO₂eq/tOM)
```

**Sources de données** :

| Donnée | Source | Localisation | Valeur |
|--------|--------|--------------|--------|
| **Delta carbone sol cultures** | FORMULAIRE | `feedstock.crop_attributes.soil_carbon_delta_kgco2eq_per_tfm` | - |
| **Quantité matière organique effluents** | CALCULÉ | `quantité × %MS × %MO` | - |
| **Facteur crédit carbone effluents** | CONSTANTES | `DEFAULT_CONSTANTS.calculation_coefficients.effluent_carbon_credit_kgco2eq_per_ton_om` | `771.0 kgCO₂eq/tOM` |
| **BMP feedstocks** | FORMULAIRE | `feedstock.methane_potential_m3_per_tom` | - |
| **Fraction MO/MS** | FORMULAIRE | `feedstock.organic_matter_fraction`, `dry_matter_fraction` | - |
| **LHV biométhane** | FORMULAIRE | `site_data.biomethane_lower_heating_value_mj_per_m3` | - |

**Code** :
```python
# Cultures
crop_carbon_credit = (
    feedstock.annual_input_mass_tonnes *  # FORMULAIRE
    feedstock.crop_attributes.soil_carbon_delta_kgco2eq_per_tfm  # FORMULAIRE
)

# Effluents
quantity_organic_matter_tons = (
    feedstock.annual_input_mass_tonnes *  # FORMULAIRE
    feedstock.dry_matter_fraction *  # FORMULAIRE
    feedstock.organic_matter_fraction  # FORMULAIRE
)
effluent_ef = DEFAULT_CONSTANTS.calculation_coefficients.effluent_carbon_credit_kgco2eq_per_ton_om  # CONSTANTES
effluent_carbon_credit = quantity_organic_matter_tons * effluent_ef
```

**Statut** : ✅ Toutes les constantes sont dans `DEFAULT_CONSTANTS`

---

## Phase ECCR (CO2 Capture and Replacement)

**Fichier** : `app/engine/phases/eccr_eccs.py`

### Fonction principale : `EccrEccsCalculator.calculate_eccr()`

**Poste de calcul** : Crédit carbone pour CO2 capturé et remplacé

**Formule** :
```
1. Calculer CO2 capturé (tonnes)
2. Appliquer taux de remplacement (%)
3. Coefficient = -(CO2_remplacé × 1000) / énergie_totale_MJ
```

**Sources de données** :

| Donnée | Source | Localisation | Valeur |
|--------|--------|--------------|--------|
| **Capture CO2 activée** | FORMULAIRE | `site_data.co2_capture_enabled` | - |
| **Méthode volume** | FORMULAIRE | `site_data.co2_capture_data.volume_method` | - |
| **Volume capturé mesuré** | FORMULAIRE | `site_data.co2_capture_data.volume_captured_tonnes_per_year` | - |
| **Taux de capture** | FORMULAIRE | `site_data.co2_capture_data.capture_rate_percent` | - |
| **Taux de remplacement** | FORMULAIRE | `site_data.co2_capture_data.replacement_rate_percent` | - |
| **Biométhane injecté** | FORMULAIRE | `site_data.biomethane_injected_volume_m3` | - |
| **% CH4 moyen biogaz** | CALCULÉ | `EpCalculator._calculate_average_ch4_content()` | - |
| **Densité CO2** | CONSTANTES | `DEFAULT_CONSTANTS.physical.co2_volumic_mass_kg_per_m3` | `1.977 kg/m³` |
| **LHV biométhane** | FORMULAIRE | `site_data.biomethane_lower_heating_value_mj_per_m3` | - |

**Code** :
```python
# Calcul CO2 capturé
if co2_capture_data.volume_method == "measured":
    co2_captured_tons = co2_capture_data.volume_captured_tonnes_per_year  # FORMULAIRE
elif co2_capture_data.volume_method == "calculated":
    biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3  # FORMULAIRE
    avg_ch4_content_percent = self.ep_calculator._calculate_average_ch4_content(input_data)  # CALCULÉ
    biogas_total_m3 = biomethane_injected_m3 / (avg_ch4_content_percent / 100.0)
    co2_content_percent = 1.0 - (avg_ch4_content_percent / 100.0)
    co2_available_m3 = biogas_total_m3 * co2_content_percent
    co2_density_kg_per_m3 = DEFAULT_CONSTANTS.physical.co2_volumic_mass_kg_per_m3  # CONSTANTES
    co2_available_tons = (co2_available_m3 * co2_density_kg_per_m3) / 1000.0
    capture_rate = (co2_capture_data.capture_rate_percent or 0.0) / 100.0  # FORMULAIRE
    co2_captured_tons = co2_available_tons * capture_rate

# Appliquer taux de remplacement
replacement_rate = (co2_capture_data.replacement_rate_percent or 0.0) / 100.0  # FORMULAIRE
co2_replaced_tons = co2_captured_tons * replacement_rate

# Coefficient
coefficient_gco2eq_per_mj = -(co2_replaced_kg * 1000.0) / total_energy_mj
```

**Statut** : ✅ Toutes les constantes sont dans `DEFAULT_CONSTANTS`

---

## Phase ECCS (CO2 Capture and Storage)

**Fichier** : `app/engine/phases/eccr_eccs.py`

### Fonction principale : `EccrEccsCalculator.calculate_eccs()`

**Poste de calcul** : Crédit carbone pour CO2 capturé et stocké

**Formule** :
```
1. Calculer CO2 capturé (tonnes) - même méthode que ECCR
2. Appliquer taux de stockage (%)
3. Coefficient = -(CO2_stocké × 1000) / énergie_totale_MJ
```

**Sources de données** :

| Donnée | Source | Localisation | Valeur |
|--------|--------|--------------|--------|
| **CO2 capturé** | CALCULÉ | `_calculate_co2_captured_tons()` | - |
| **Taux de stockage** | FORMULAIRE | `site_data.co2_capture_data.storage_rate_percent` | - |
| **Densité CO2** | CONSTANTES | `DEFAULT_CONSTANTS.physical.co2_volumic_mass_kg_per_m3` | `1.977 kg/m³` |

**Code** :
```python
co2_captured_tons = self._calculate_co2_captured_tons(input_data)  # CALCULÉ
storage_rate = (co2_capture_data.storage_rate_percent or 0.0) / 100.0  # FORMULAIRE
co2_stored_tons = co2_captured_tons * storage_rate
coefficient_gco2eq_per_mj = -(co2_stored_kg * 1000.0) / total_energy_mj
```

**Statut** : ✅ Toutes les constantes sont dans `DEFAULT_CONSTANTS`

---

## Phase EU (Fuel in Use - Utilisation du carburant)

**Fichier** : `app/engine/phases/eu.py`

### Fonction principale : `EuCalculator.calculate()`

**Poste de calcul** : Coefficient toujours nul (0)

**Justification** : On ne sait pas quel sera l'usage du biométhane en aval (chaudière, transport, feedstock). En sortie de méthaniseur, ce coefficient est à 0.

**Code** :
```python
return {
    "coefficient_gco2eq_per_mj": 0.0
}
```

**Statut** : ✅ Aucune constante nécessaire (valeur fixe à 0)

---

## Phase ETD Downstream (Transport et distribution en aval)

**Fichier** : `app/engine/phases/etd_downstream.py`

### Fonction principale : `EtdDownstreamCalculator.calculate()`

**Poste de calcul** : Coefficient toujours nul (0)

**Justification** : Source JRC 2017 - "The grid is considered to be neutral to the GHG emissions. Therefore, no emissions are accounted for the biomethane value chain when injected into the network."

**Code** :
```python
return {
    "coefficient_gco2eq_per_mj": 0.0
}
```

**Statut** : ✅ Aucune constante nécessaire (valeur fixe à 0)

---

## Phase ETD (Transport des matières premières)

**Fichier** : `app/engine/phases/etd.py`

### Fonction principale : `EtdCalculator.calculate()`

**Poste de calcul** : Émissions de transport des feedstocks vers le site

**Formule** :
```
1. Nombre de trajets = quantité (t) / payload (t)
2. Consommation par trajet = distance × (conso_chargé + conso_vide)
3. Consommation totale = nombre_trajets × consommation_par_trajet
4. Émissions = consommation_totale × facteur_émission_diesel
```

**Sources de données** :

| Donnée | Source | Localisation | Valeur par défaut |
|--------|--------|--------------|-------------------|
| **Quantité feedstock** | FORMULAIRE | `feedstock.annual_input_mass_tonnes` | - |
| **Distance transport** | FORMULAIRE | `feedstock.average_transport_distance_km` | - |
| **Consommation diesel chargé** | FACTEURS D'ÉMISSION (DB) ou CONSTANTES | `emission_factors.transport` ou `DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_consumption_loaded_l_per_km` | `0.49 l/km` |
| **Consommation diesel vide** | FACTEURS D'ÉMISSION (DB) ou CONSTANTES | `emission_factors.transport` ou `DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_consumption_empty_l_per_km` | `0.25 l/km` |
| **Payload camion** | FACTEURS D'ÉMISSION (DB) ou CONSTANTES | `emission_factors.transport` ou `DEFAULT_CONSTANTS.calculation_coefficients.transport_truck_payload_tons` | `27.0 t` |
| **Facteur émission diesel** | FACTEURS D'ÉMISSION (DB) ou CONSTANTES | `emission_factors.transport` ou `DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l` | `3.14 kgCO₂eq/l` |
| **BMP feedstocks** | FORMULAIRE | `feedstock.methane_potential_m3_per_tom` | - |
| **Fraction MO/MS** | FORMULAIRE | `feedstock.organic_matter_fraction`, `dry_matter_fraction` | - |
| **LHV biométhane** | FORMULAIRE | `site_data.biomethane_lower_heating_value_mj_per_m3` | - |

**Code** :
```python
# Récupérer facteurs de transport
transport_factors = self._get_transport_factors(input_data.emission_factors.transport)

# Calcul émissions
etd_kgco2eq = calculate_feedstock_transport_emission_kgco2eq(
    quantity_tons=feedstock.annual_input_mass_tonnes,  # FORMULAIRE
    distance_km=feedstock.average_transport_distance_km,  # FORMULAIRE
    diesel_consumption_loaded_l_per_km=transport_factors["diesel_consumption_loaded_l_per_km"],  # FACTEURS D'ÉMISSION ou CONSTANTES
    diesel_consumption_empty_l_per_km=transport_factors["diesel_consumption_empty_l_per_km"],  # FACTEURS D'ÉMISSION ou CONSTANTES
    truck_payload_tons=transport_factors["truck_payload_tons"],  # FACTEURS D'ÉMISSION ou CONSTANTES
    diesel_emission_factor_kgco2eq_per_l=transport_factors["diesel_emission_factor_kgco2eq_per_l"]  # FACTEURS D'ÉMISSION ou CONSTANTES
)
```

**Fonction d'extraction** : `_get_transport_factors()`

**Code** :
```python
factors = {
    "diesel_consumption_loaded_l_per_km": DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_consumption_loaded_l_per_km,  # CONSTANTES
    "diesel_consumption_empty_l_per_km": DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_consumption_empty_l_per_km,  # CONSTANTES
    "truck_payload_tons": DEFAULT_CONSTANTS.calculation_coefficients.transport_truck_payload_tons,  # CONSTANTES
    "diesel_emission_factor_kgco2eq_per_l": DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l,  # CONSTANTES
}

# Chercher dans les facteurs fournis (DB)
for factor in transport_factors:
    # Mise à jour depuis DB si disponible
    ...
```

**Statut** : ✅ Toutes les constantes sont dans `DEFAULT_CONSTANTS`

---

## Phase EEC (Cultivation - Émissions de cultivation)

**Fichier** : `app/engine/phases/eec.py`

### Fonction principale : `EecCalculator.calculate()`

**Postes de calcul** :
1. Semences
2. Fertilisation (N chimique, N organique, autres)
3. Produits phytosanitaires
4. Consommation diesel agricole
5. Consommation électricité agricole
6. Émissions N2O cultivation

**Sources de données** :

| Donnée | Source | Localisation | Valeur par défaut |
|--------|--------|--------------|-------------------|
| **Quantité semences** | FORMULAIRE | `feedstock.crop_attributes.seeds_rate_kg_per_ha` | - |
| **Facteurs émission semences** | FACTEURS D'ÉMISSION (DB) | `emission_factors.cultivation` (method_code="seeds") | - |
| **Quantité fertilisants** | FORMULAIRE | `feedstock.crop_attributes.chemical_n_fertilizers`, etc. | - |
| **Facteurs émission fertilisants** | FACTEURS D'ÉMISSION (DB) | `emission_factors.cultivation` | - |
| **Quantité produits phytosanitaires** | FORMULAIRE | `feedstock.crop_attributes.plant_protection_products` | - |
| **Facteurs émission produits phytosanitaires** | FACTEURS D'ÉMISSION (DB) | `emission_factors.cultivation` | - |
| **Consommation diesel agricole** | FORMULAIRE | `feedstock.crop_attributes.diesel_use_l_per_ha` | - |
| **Facteur émission diesel agricole** | FACTEURS D'ÉMISSION (DB) ou CONSTANTES | `emission_factors.energy` (method_code="diesel_agriculture") ou `DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l` | `3.14 kgCO₂eq/l` |
| **Consommation électricité agricole** | FORMULAIRE | `feedstock.crop_attributes.electricity_use_kwh_per_ha` | - |
| **Facteur émission électricité agricole** | FACTEURS D'ÉMISSION (DB) | `emission_factors.energy` (method_code="electricity_agriculture") | `0.074 kgCO₂eq/kWh` (hardcodé) |
| **Facteurs N2O cultivation** | FACTEURS D'ÉMISSION (DB) | `emission_factors.cultivation` (N2O) | - |
| **Facteurs N2O indirects** | CONSTANTES | `DEFAULT_CONSTANTS.calculation_coefficients.n2o_indirect_nh3_factor`, `n2o_indirect_no3_factor` | `0.01`, `0.0075` |

**Code** :
```python
# Diesel agricole
ef_diesel_factor = _find_energy_factor("diesel_agriculture", energy_factors)
if ef_diesel_factor:
    ef_diesel_kgco2eq_per_l = ef_diesel_factor.value  # FACTEURS D'ÉMISSION (DB)
else:
    ef_diesel_kgco2eq_per_l = DEFAULT_CONSTANTS.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l  # CONSTANTES

# Électricité agricole
ef_electricity_factor = _find_energy_factor("electricity_agriculture", energy_factors)
if ef_electricity_factor:
    ef_electricity_kgco2eq_per_kwh = ef_electricity_factor.value  # FACTEURS D'ÉMISSION (DB)
else:
    ef_electricity_kgco2eq_per_kwh = 0.074  # DÉFAUT (hardcodé - À MIGRER)
```

**Code** :
```python
ef_electricity_factor = _find_energy_factor("electricity_agriculture", energy_factors)
if ef_electricity_factor:
    ef_electricity_kgco2eq_per_kwh = ef_electricity_factor.value  # FACTEURS D'ÉMISSION (DB)
else:
    ef_electricity_kgco2eq_per_kwh = DEFAULT_CONSTANTS.calculation_coefficients.agriculture_electricity_emission_factor_default_kgco2eq_per_kwh  # CONSTANTES
```

**Statut** : ✅ Toutes les constantes sont dans `DEFAULT_CONSTANTS`

---

## Résumé par phase

| Phase | Constantes utilisées | Statut |
|-------|---------------------|--------|
| **EL** | `grassland_destruction_ef_kgco2eq_per_ha` | ✅ OK |
| **ESCA** | `effluent_carbon_credit_kgco2eq_per_ton_om` | ✅ OK |
| **ECCR** | `co2_volumic_mass_kg_per_m3` | ✅ OK |
| **ECCS** | `co2_volumic_mass_kg_per_m3` | ✅ OK |
| **EU** | Aucune (valeur fixe 0) | ✅ OK |
| **ETD downstream** | Aucune (valeur fixe 0) | ✅ OK |
| **ETD** | `transport_diesel_consumption_loaded_l_per_km`, `transport_diesel_consumption_empty_l_per_km`, `transport_truck_payload_tons`, `transport_diesel_emission_factor_kgco2eq_per_l` | ✅ OK |
| **EEC** | `transport_diesel_emission_factor_kgco2eq_per_l`, `agriculture_electricity_emission_factor_default_kgco2eq_per_kwh`, `n2o_indirect_nh3_factor`, `n2o_indirect_no3_factor` | ✅ OK |
| **EP** | Voir bilan EP détaillé | ✅ OK |

---

---

## Constantes ajoutées dans cette migration

### Dans `CalculationCoefficientsConstants` :

1. **Facteurs d'émission énergétiques par défaut** :
   - `electricity_emission_factor_default_gco2eq_per_kwh`: `74.0` gCO₂eq/kWh
   - `natural_gas_emission_factor_default_gco2eq_per_mj`: `80.0` gCO₂eq/MJ
   - `wood_chips_emission_factor_default_gco2eq_per_mj`: `0.43` gCO₂eq/MJ

2. **Facteurs de calcul digestat CH4** :
   - `digestate_quantity_estimation_factor`: `0.85`
   - `digestate_liquid_fraction`: `0.85`
   - `digestate_solid_fraction`: `0.15`
   - `rmp_temperature_factor_below_20c`: `0.25`
   - `rmp_temperature_factor_above_20c`: `0.75`
   - `digestate_ch4_emission_rate_hrt_above_100`: `0.014`
   - `digestate_ch4_emission_rate_crops`: `0.022`
   - `digestate_ch4_emission_rate_manure`: `0.10`
   - `digestate_ch4_emission_rate_biowaste`: `0.025`

3. **Facteurs de transport par défaut** :
   - `transport_diesel_consumption_loaded_l_per_km`: `0.49` l/km
   - `transport_diesel_consumption_empty_l_per_km`: `0.25` l/km
   - `transport_truck_payload_tons`: `27.0` t
   - `transport_diesel_emission_factor_kgco2eq_per_l`: `3.14` kgCO₂eq/l

4. **Facteur d'émission électricité agricole** :
   - `agriculture_electricity_emission_factor_default_kgco2eq_per_kwh`: `0.074` kgCO₂eq/kWh

### Dans `DefaultValuesConstants` :

- `biogas_default_ch4_content_percent`: `60.0` %

---

## Conclusion

✅ **Toutes les phases (9/9)** sont complètement migrées vers `DEFAULT_CONSTANTS`

Toutes les constantes hardcodées ont été identifiées et migrées vers `DEFAULT_CONSTANTS` avec leurs sources documentées. Aucune valeur magique ne reste dans le code de calcul.

