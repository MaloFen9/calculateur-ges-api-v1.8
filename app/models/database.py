"""
Modèles SQLAlchemy pour la base de données
"""
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


# ===== TABLES DE RÉFÉRENCE =====

class Feedstock(Base):
    """Base de données des intrants avec caractéristiques physicochimiques"""
    __tablename__ = "feedstocks"
    
    id = Column(Integer, primary_key=True, index=True)
    feedstock_code = Column(String(20), unique=True, nullable=False, index=True)  # Code unique (ex: FEEDSTOCK_001)
    code_2bs = Column(String(20), index=True)  # Code 2BS original (pour référence)
    category = Column(String(200))
    subcategory_1 = Column(String(200))
    subcategory_2 = Column(String(200))
    subcategory_3 = Column(String(200))
    examples = Column(Text)
    
    # Caractéristiques physicochimiques
    bmp_m3_ch4_per_tom = Column(Float, nullable=False)  # Potentiel méthanogène (m³ CH₄/tOM)
    dry_matter_rate = Column(Float, nullable=False)  # Taux de matière sèche (0-1)
    organic_matter_rate = Column(Float, nullable=False)  # Taux de matière organique (0-1)
    methane_content_percent = Column(Float, nullable=False)  # Teneur en CH₄ dans le biogaz (%)
    nitrogen_content_kg_n_per_tfm = Column(Float)  # Teneur en azote (kg N/tFM)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class Country(Base):
    """Liste des pays (pour validation et facteurs énergétiques)"""
    __tablename__ = "countries"
    
    code = Column(String(2), primary_key=True, index=True)  # ISO 3166-1 alpha-2
    name = Column(String(100), nullable=False)
    
    # Relations
    energy_factors = relationship("EmissionFactorEnergy", back_populates="country")


# ===== TABLES DE FACTEURS D'ÉMISSION (COMPOSANT CENTRAL) =====

class EmissionFactorCultivation(Base):
    """Facteurs d'émission pour la phase de culture (Eec)"""
    __tablename__ = "emission_factors_cultivation"
    
    id = Column(Integer, primary_key=True, index=True)
    category_code = Column(String(20), nullable=False, index=True)  # Code de catégorie (ex: URWP014, URWO009)
    seeding_category = Column(String(100))
    factor_value = Column(Float, nullable=False)
    unit = Column(String(50))
    source = Column(Text)
    valid_from = Column(DateTime, nullable=False, index=True)  # Date de début de validité
    valid_to = Column(DateTime, index=True)  # Date de fin de validité (NULL = toujours valide)
    version = Column(Integer, default=1)  # Numéro de version
    created_at = Column(DateTime, default=datetime.utcnow)


class EmissionFactorEnergy(Base):
    """Facteurs d'émission énergétiques par pays"""
    __tablename__ = "emission_factors_energy"
    
    id = Column(Integer, primary_key=True, index=True)
    country_code = Column(String(2), ForeignKey("countries.code"), nullable=False, index=True)
    method = Column(Enum('RED', 'ISO', name='method_type'), nullable=False)  # RED ou ISO
    value_gco2eq_per_kwh = Column(Float, nullable=False)
    value_gco2eq_per_mj = Column(Float, nullable=False)
    source = Column(Text)
    valid_from = Column(DateTime, nullable=False, index=True)
    valid_to = Column(DateTime, index=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    country = relationship("Country", back_populates="energy_factors")


class EmissionFactorTransport(Base):
    """Facteurs d'émission pour le transport (Etd)"""
    __tablename__ = "emission_factors_transport"
    
    id = Column(Integer, primary_key=True, index=True)
    transport_type = Column(String(100))
    factor_name = Column(String(200), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(50))
    source = Column(Text)
    valid_from = Column(DateTime, nullable=False, index=True)
    valid_to = Column(DateTime, index=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class EmissionFactorSite(Base):
    """Facteurs d'émission spécifiques au site (stockage digestat, etc.)"""
    __tablename__ = "emission_factors_site"
    
    id = Column(Integer, primary_key=True, index=True)
    factor_type = Column(String(100), nullable=False, index=True)  # digestate_storage, etc.
    factor_name = Column(String(200), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(50))
    source = Column(Text)
    valid_from = Column(DateTime, nullable=False, index=True)
    valid_to = Column(DateTime, index=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


# ===== TABLE DE VERSIONING DES RÈGLES DE CALCUL =====

class CalculationRulesVersion(Base):
    """Versioning des règles de calcul (formules)"""
    __tablename__ = "calculation_rules_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    version = Column(String(20), unique=True, nullable=False, index=True)  # Ex: "1.0.0", "2025-01"
    description = Column(Text)  # Description des changements
    valid_from = Column(DateTime, nullable=False, index=True)
    valid_to = Column(DateTime, index=True)  # NULL = version actuelle
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ===== TABLE DE CALCUL (pour historique et rejouabilité) =====

class Calculation(Base):
    """Historique des calculs avec traçabilité complète pour rejouabilité"""
    __tablename__ = "calculations"
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Données d'entrée (snapshot complet)
    input_data = Column(JSON, nullable=False)  # Formulaire complet (site + feedstock)
    
    # Résultat
    result_gco2eq_per_mj = Column(Float, nullable=False)
    result_details = Column(JSON)  # Détails par phase : {eec: ..., etd: ..., ep: ...}
    
    # Traçabilité pour rejouabilité
    calculation_rules_version = Column(String(20), ForeignKey("calculation_rules_versions.version"), nullable=False)
    emission_factor_snapshot = Column(JSON, nullable=False)  # Snapshot des facteurs utilisés (valeurs + IDs)
    metadata = Column(JSON)  # Informations supplémentaires

