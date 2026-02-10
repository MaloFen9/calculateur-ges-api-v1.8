# 📋 TLDR - Schémas JSON Entrée/Sortie API

## 📥 Entrée : POST /api/calculate

### Structure Complète

```json
{
  "site_data": {
    "name": "Site de méthanisation XYZ",
    "country": "FR",
    "biomethane_injected_m3": 3598975,
    "lower_heating_value_mj_per_m3": 35.784,
    "electricity_consumption_kwh": 2500000,
    "digestate_storage_type": "covered",
    "period_hours": 8760,
    "biogas_self_consumption_boiler_m3": 84852,
    "biogas_self_consumption_chp_m3": 422537,
    "biogas_flaring_m3": 150290
  },
  "feedstock_data": [
    {
      "name": "PULPE TEREOS",
      "category_code": "URWP014",
      "quantity_tons_per_year": 7192.26,
      "distance_km": 81.9,
      "dry_matter_rate": 0.226061,
      "organic_matter_rate": 0.912022,
      "methane_potential_m3_ch4_per_tom": 316.685965,
      "methane_content_in_biogas_percent": 0.51,
      "nitrogen_content_kg_n_per_tfm": 5.41625,
      "itk_details": {
        "yield_tdm_per_ha": 12.0,
        "n_fertilizer_digestate": 220.0,
        "energy_consumption_diesel": 25.0
      }
    }
  ]
}
```

### Champs Principaux

**site_data** :
- `name` : string - Nom du site
- `country` : string (2 lettres ISO) - Code pays (ex: "FR", "DE")
- `biomethane_injected_m3` : float - Volume de biométhane injecté (m³/an)
- `lower_heating_value_mj_per_m3` : float - Pouvoir calorifique inférieur (MJ/m³)
- `electricity_consumption_kwh` : float - Consommation électrique (kWh/an)
- `digestate_storage_type` : string - Type de stockage digestat (ex: "covered", "uncovered")
- `period_hours` : float - Période de production en heures (ex: 8760 pour 1 an, 2190 pour un trimestre)
- `biogas_self_consumption_boiler_m3` : float - Autoconsommation biogaz - boiler (m³ biogaz/an)
- `biogas_self_consumption_chp_m3` : float - Autoconsommation biogaz - CHP (m³ biogaz/an)
- `biogas_flaring_m3` : float - Brûlage biogaz (m³ biogaz/an)

**feedstock_data** (array) :
- `name` : string - Nom de la matière première
- `category_code` : string - Code 2BS (ex: "URWP014")
- `quantity_tons_per_year` : float - Quantité (t/an)
- `distance_km` : float - Distance de transport (km)
- `dry_matter_rate` : float - Taux de matière sèche (0-1)
- `organic_matter_rate` : float - Taux de matière organique (0-1)
- `methane_potential_m3_ch4_per_tom` : float - Potentiel méthane (m³ CH₄/tOM)
- `methane_content_in_biogas_percent` : float - Teneur en méthane dans le biogaz (%)
- `nitrogen_content_kg_n_per_tfm` : float - Teneur en azote (kg N/tFM)
- `itk_details` : object (optionnel) - **Détails ITK (Itinéraire Technique Cultural) pour les cultures**
  - `yield_tdm_per_ha` : float (optionnel) - Rendement (tDM/ha)
  - `n_fertilizer_an` : float (optionnel) - Engrais N - Ammonium nitrate (kg N/ha)
  - `n_fertilizer_as` : float (optionnel) - Engrais N - Ammonium sulphate (kg N/ha)
  - `n_fertilizer_ans` : float (optionnel) - Engrais N - Ammonium nitrate sulphate (kg N/ha)
  - `n_fertilizer_anhydrous_ammonia` : float (optionnel) - Engrais N - Anhydrous ammonia (kg N/ha)
  - `n_fertilizer_can` : float (optionnel) - Engrais N - Calcium ammonium nitrate (kg N/ha)
  - `n_fertilizer_cn` : float (optionnel) - Engrais N - Calcium nitrate (kg N/ha)
  - `n_fertilizer_urea` : float (optionnel) - Engrais N - Urea (kg N/ha)
  - `n_fertilizer_uan` : float (optionnel) - Engrais N - Urea ammonium nitrate (kg N/ha)
  - `n_fertilizer_digestate` : float (optionnel) - Engrais N - Digestate or composting (kg N/ha)
  - `p_fertilizer_tsp` : float (optionnel) - Engrais P - Triple superphosphate (kg P₂O₅/ha)
  - `p_fertilizer_rock_phosphate` : float (optionnel) - Engrais P - Rock phosphate (kg P₂O₅/ha)
  - `p_fertilizer_map` : float (optionnel) - Engrais P - Mono ammonium phosphate (kg P₂O₅/ha)
  - `p_fertilizer_dap` : float (optionnel) - Engrais P - Di ammonium phosphate (kg P₂O₅/ha)
  - `k_fertilizer_mop` : float (optionnel) - Engrais K - Muriate of potash (kg K₂O/ha)
  - `other_fertilizer_npk` : float (optionnel) - Autre engrais - NPK 15-15-15 (kg NPK/ha)
  - `other_fertilizer_mgo` : float (optionnel) - Autre engrais - MgO (kg MgO/ha)
  - `other_fertilizer_na` : float (optionnel) - Autre engrais - Sodium (kg Na/ha)
  - `ppp_glyphosate` : float (optionnel) - Produit phytosanitaire - Glyphosate (kg/ha)
  - `energy_consumption_diesel` : float (optionnel) - Consommation énergétique - Diesel (l/ha)
  - `energy_consumption_electricity` : float (optionnel) - Consommation énergétique - Électricité (kWh/ha)
  - `carbon_credits_soil_carbon` : float (optionnel) - Crédits carbone - Augmentation carbone sol (kgCO₂eq/tFM)
  - `grassland_destruction` : float (optionnel) - Destruction de prairie (ha)

---

## 📤 Sortie : Réponse du Calcul

### Structure Complète (avec coefficients réglementaires et postes)

```json
{
  "result_gco2eq_per_mj": 14.239,
  "ghg_reduction_heating_percent": 82.20,
  "red_coefficients": {
    "e_ec": 2.058,
    "e_sca": -1.853,
    "e_l": 0.0,
    "e_td_feedstock": 1.128,
    "e_p": 12.906,
    "e_td_prod": 0.0,
    "e_u": 0.0,
    "e_ccr": 0.0,
    "e_ccs": 0.0,
    "feedstock_coefficients": [
      {
        "feedstock_name": "PULPE TEREOS",
        "sn": 0.0945,
        "e_ec_n": 8.204,
        "e_td_feedstock_n": 4.167,
        "e_l_n": 0.0,
        "e_sca_n": 0.0
      },
      {
        "feedstock_name": "CIVE SEIGLE",
        "sn": 0.0833,
        "e_ec_n": 15.405,
        "e_td_feedstock_n": 1.209,
        "e_l_n": 0.0,
        "e_sca_n": 0.0
      }
    ]
  },
  "postes": {
    "substrates": 2.058,
    "improved_agricultural_practices": -1.853,
    "land_use_change": 0.0,
    "transport_and_distribution_upstream": 1.128,
    "process_detail": {
      "electricity_consumption_from_grid": 1.15,
      "heat_consumption_from_external_sources": 0.0,
      "biogas_processing": 1.62,
      "digestate_storage_methane": 7.58,
      "digestate_storage_n2o": 0.13,
      "biogas_upgrading": 4.06,
      "total": 14.54
    },
    "transport_and_distribution_downstream": 0.0,
    "fuel_in_use_non_co2": 0.0,
    "co2_capture_and_replacement": 0.0,
    "co2_capture_and_storage": 0.0
  },
  "capacity_indicators": {
    "estimated_injection_capacity_nm3_per_h": 524.34,
    "theoretical_capacity_nm3": 4500000,
    "self_consumption_biogas_boiler_m3": 84852,
    "self_consumption_biogas_chp_m3": 422537,
    "biogas_flaring_m3": 150290,
    "total_self_consumption_biogas_m3": 657679,
    "efficiency_ratio": 0.799,
    "self_consumption_ratio_biogas": 0.15,
    "injection_ratio": 0.85
  },
  "phases": {
    "eec": 2.058,
    "etd": 1.128,
    "ep": 12.906
  },
  "emission_factor_versions_used": {
    "cultivation_factors": [
      {
        "id": 123,
        "feedstock_category_id": 45,
        "version": 2
      }
    ],
    "energy_factors": [
      {
        "id": 56,
        "country_code": "FR",
        "version": 1
      }
    ]
  },
  "metadata": {
    "calculation_rules_version": "1.0.0",
    "calculation_date": "2025-01-27T10:30:00Z"
  }
}
```

### Champs Principaux

**Résultat** :
- `result_gco2eq_per_mj` : float - **Résultat final E** en gCO₂eq/MJ
- `ghg_reduction_heating_percent` : float - **GHG Reduction (heating)** en %

**Coefficients Réglementaires RED** (valeurs officielles de la formule RED) :
- `red_coefficients.e_ec` : float - Coefficient e_ec - Substrates (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_sca` : float - Coefficient e_sca - Improved agricultural practices (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_l` : float - Coefficient e_l - Land-use change (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_td_feedstock` : float - Coefficient e_td,feedstock - Transport upstream (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_p` : float - Coefficient e_p - Process (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_td_prod` : float - Coefficient e_td,prod - Transport downstream (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_u` : float - Coefficient e_u - Fuel in use - non CO2 (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_ccr` : float - Coefficient e_ccr - CO2 capture and replacement (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.e_ccs` : float - Coefficient e_ccs - CO2 capture and storage (g CO₂eq/MJ biomethane) - **Valeur réglementaire RED**
- `red_coefficients.feedstock_coefficients[]` : Liste des coefficients réglementaires par feedstock
  - `sn` : float - **Coefficient Sn** - Fraction énergétique (%MJ) - **Valeur réglementaire RED**
  - `e_ec_n` : float - **Coefficient e_ec,n** - Émissions cultivation (gCO₂eq/MJ) - **Valeur réglementaire RED**
  - `e_td_feedstock_n` : float - **Coefficient e_td,feedstock,n** - Émissions transport feedstock (gCO₂eq/MJ) - **Valeur réglementaire RED**
  - `e_l_n` : float - **Coefficient e_l,n** - Émissions land-use change (gCO₂eq/MJ) - **Valeur réglementaire RED**
  - `e_sca_n` : float - **Coefficient e_sca,n** - Émissions improved agricultural practices (gCO₂eq/MJ) - **Valeur réglementaire RED**

**Postes CFP_RED-CI** (pour représentation physique, illustration et compréhension) :
- `postes.substrates` : float - Substrates (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.improved_agricultural_practices` : float - Improved agricultural practices (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.land_use_change` : float - Land-use change (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.transport_and_distribution_upstream` : float - Transport and distribution - upstream (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.process_detail` : object - Détail de la phase Process (Ep) - **Pour illustration** (sans autoconsommation)
  - `electricity_consumption_from_grid` : float - Electricity consumption (from grid) - g CO₂eq/MJ biomethane
  - `heat_consumption_from_external_sources` : float - Heat consumption (from external sources) - g CO₂eq/MJ biomethane
  - `biogas_processing` : float - Biogas processing - g CO₂eq/MJ biomethane
  - `digestate_storage_methane` : float - Digestate storage (methane) - g CO₂eq/MJ biomethane
  - `digestate_storage_n2o` : float - Digestate storage (N2O) - g CO₂eq/MJ biomethane
  - `biogas_upgrading` : float - Biogas upgrading - g CO₂eq/MJ biomethane
  - `total` : float - Total Process (e_p) - g CO₂eq/MJ biomethane
- `postes.transport_and_distribution_downstream` : float - Transport and distribution - downstream (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.fuel_in_use_non_co2` : float - Fuel in use - non CO2 (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.co2_capture_and_replacement` : float - CO2 capture and replacement (g CO₂eq/MJ biomethane) - **Pour illustration**
- `postes.co2_capture_and_storage` : float - CO2 capture and storage (g CO₂eq/MJ biomethane) - **Pour illustration**

**Indicateurs de Capacité et Rendements** :
- `capacity_indicators.estimated_injection_capacity_nm3_per_h` : float - Capacité estimée d'injection (Nm³/h) - basée sur production m³ et période
- `capacity_indicators.theoretical_capacity_nm3` : float - Capacité théorique en Nm³ (somme des BMP * tonnages)
- `capacity_indicators.self_consumption_biogas_boiler_m3` : float - Autoconsommation biogaz - boiler (m³ biogaz/an)
- `capacity_indicators.self_consumption_biogas_chp_m3` : float - Autoconsommation biogaz - CHP (m³ biogaz/an)
- `capacity_indicators.biogas_flaring_m3` : float - Brûlage biogaz (m³ biogaz/an)
- `capacity_indicators.total_self_consumption_biogas_m3` : float - Total autoconsommation biogaz (m³ biogaz/an)
- `capacity_indicators.efficiency_ratio` : float - Ratio de rendement : biométhane injecté / capacité théorique (0-1)
- `capacity_indicators.self_consumption_ratio_biogas` : float - Ratio autoconsommation biogaz : autoconsommation / production biogaz totale (%)
- `capacity_indicators.injection_ratio` : float - Ratio d'injection : biométhane injecté / production biométhane totale (%)

**Phases** (pour compatibilité) :
- `phases.eec` : float - Émissions phase cultivation (gCO₂eq/MJ)
- `phases.etd` : float - Émissions phase transport (gCO₂eq/MJ)
- `phases.ep` : float - Émissions phase processing (gCO₂eq/MJ)

**Traçabilité** :
- `emission_factor_versions_used` : Versions des facteurs utilisés
- `metadata` : Métadonnées (version règles, date, etc.)

---

## 🎯 Formule de Calcul RED-CI

### Formule Réglementaire RED (coefficients officiels)

```
E (total) = e_ec + e_sca + e_l + e_td,feedstock + e_p + e_td,prod + e_u + e_ccr + e_ccs

Où les coefficients e_* sont les valeurs réglementaires officielles :
- e_ec = Coefficient e_ec - Substrates (émissions cultivation)
- e_sca = Coefficient e_sca - Improved agricultural practices
- e_l = Coefficient e_l - Land-use change
- e_td,feedstock = Coefficient e_td,feedstock - Transport and distribution - upstream
- e_p = Coefficient e_p - Process
- e_td,prod = Coefficient e_td,prod - Transport and distribution - downstream
- e_u = Coefficient e_u - Fuel in use - non CO2
- e_ccr = Coefficient e_ccr - CO2 capture and replacement
- e_ccs = Coefficient e_ccs - CO2 capture and storage

Résultat final = E en gCO₂eq/MJ

GHG Reduction (heating) = (1 - E / E_fossil) * 100
```

### Coefficients par Feedstock

Pour chaque feedstock n :
- **Sn** : Fraction énergétique (%MJ) - Coefficient réglementaire
- **e_ec,n** : Émissions cultivation - Coefficient réglementaire
- **e_td,feedstock,n** : Émissions transport feedstock - Coefficient réglementaire
- **e_l,n** : Émissions land-use change - Coefficient réglementaire
- **e_sca,n** : Émissions improved agricultural practices - Coefficient réglementaire

Les coefficients totaux sont la somme pondérée des coefficients par feedstock.

---

## ⚠️ Points Importants

1. **Formulaire COMPLET requis** : Tous les champs sont obligatoires
2. **Validation stricte** : L'API rejette les formulaires incomplets
3. **Enrichissement** : Géré par les API applicatives (pas cette API)
4. **Versioning** : Les facteurs d'émission sont versionnés

## 📊 Séparation Coefficients / Postes

### Coefficients Réglementaires RED (`red_coefficients`)
- **Valeurs officielles** de la formule RED
- **Utilisés pour les calculs réglementaires**
- **Nomenclature officielle** : e_ec, e_sca, e_l, e_td,feedstock, e_p, etc.
- **Coefficients par feedstock** : Sn, e_ec,n, e_td,feedstock,n, e_l,n, e_sca,n

### Postes CFP_RED-CI (`postes`)
- **Pour représentation physique, illustration et compréhension**
- **Noms explicites** : "Substrates", "Improved agricultural practices", etc.
- **Utilisés pour l'affichage** dans les interfaces utilisateur
- **Même valeurs que les coefficients** mais avec des noms compréhensibles

---

## 📝 Exemple Minimal

### Entrée Minimale (tous les champs requis)

```json
{
  "site_data": {
    "name": "Site test",
    "country": "FR",
    "biomethane_injected_m3": 1000000,
    "lower_heating_value_mj_per_m3": 35.0,
    "electricity_consumption_kwh": 1000000,
    "digestate_storage_type": "covered",
    "period_hours": 8760,
    "biogas_self_consumption_boiler_m3": 84852,
    "biogas_self_consumption_chp_m3": 422537,
    "biogas_flaring_m3": 150290
  },
  "feedstock_data": [
    {
      "name": "Feedstock test",
      "category_code": "URWP014",
      "quantity_tons_per_year": 1000,
      "distance_km": 50,
      "dry_matter_rate": 0.2,
      "organic_matter_rate": 0.9,
      "methane_potential_m3_ch4_per_tom": 300,
      "methane_content_in_biogas_percent": 0.5,
      "nitrogen_content_kg_n_per_tfm": 5.0,
      "itk_details": {
        "yield_tdm_per_ha": 10.0,
        "n_fertilizer_urea": 100.0,
        "energy_consumption_diesel": 20.0
      }
    }
  ]
}
```

### Sortie Minimale

```json
{
  "result_gco2eq_per_mj": 14.239,
  "ghg_reduction_heating_percent": 82.20,
  "red_coefficients": {
    "e_ec": 2.058,
    "e_sca": -1.853,
    "e_l": 0.0,
    "e_td_feedstock": 1.128,
    "e_p": 12.906,
    "e_td_prod": 0.0,
    "e_u": 0.0,
    "e_ccr": 0.0,
    "e_ccs": 0.0,
    "feedstock_coefficients": []
  },
  "postes": {
    "substrates": 2.058,
    "improved_agricultural_practices": -1.853,
    "land_use_change": 0.0,
    "transport_and_distribution_upstream": 1.128,
    "process_detail": {
      "electricity_consumption_from_grid": 1.15,
      "heat_consumption_from_external_sources": 0.0,
      "biogas_processing": 1.62,
      "digestate_storage_methane": 7.58,
      "digestate_storage_n2o": 0.13,
      "biogas_upgrading": 4.06,
      "total": 14.54
    },
    "transport_and_distribution_downstream": 0.0,
    "fuel_in_use_non_co2": 0.0,
    "co2_capture_and_replacement": 0.0,
    "co2_capture_and_storage": 0.0
  },
  "emission_factor_versions_used": {},
  "metadata": {}
}
```

---

## 🔗 Endpoint

```
POST /api/calculate
Content-Type: application/json
```

**Réponses** :
- `200 OK` : Calcul réussi → Retourne le schéma de sortie
- `400 Bad Request` : Formulaire incomplet/invalide → `{"detail": ["erreur1", "erreur2"]}`
- `500 Internal Server Error` : Erreur serveur → `{"detail": "message d'erreur"}`

