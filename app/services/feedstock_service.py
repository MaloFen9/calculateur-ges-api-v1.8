"""
Service pour récupérer les caractéristiques physicochimiques des intrants depuis la base de données
"""
import sqlite3
from typing import Optional, Dict
from pathlib import Path


class FeedstockService:
    """Service pour accéder aux données des intrants"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialise le service avec le chemin de la base de données
        
        Args:
            db_path: Chemin vers la base de données SQLite. Si None, utilise le chemin par défaut.
        """
        if db_path is None:
            # Chemin par défaut : dans le répertoire du projet
            project_root = Path(__file__).parent.parent.parent
            db_path = project_root / "feedstock_database.sqlite"
        
        self.db_path = db_path
    
    def get_feedstock_by_code(self, feedstock_code: str) -> Optional[Dict]:
        """
        Récupère les caractéristiques d'un intrant par son code unique
        
        Args:
            feedstock_code: Code unique de l'intrant (ex: FEEDSTOCK_001)
            
        Returns:
            Dictionnaire avec les caractéristiques ou None si non trouvé
        """
        if not Path(self.db_path).exists():
            return None
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                feedstock_code,
                code_2bs,
                category,
                subcategory_1,
                subcategory_2,
                subcategory_3,
                examples,
                bmp_m3_ch4_per_tom,
                dry_matter_rate,
                organic_matter_rate,
                methane_content_percent,
                nitrogen_content_kg_n_per_tfm
            FROM feedstocks
            WHERE feedstock_code = ?
        ''', (feedstock_code,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row is None:
            return None
        
        return {
            'feedstock_code': row['feedstock_code'],
            'code_2bs': row['code_2bs'],
            'category': row['category'],
            'subcategory_1': row['subcategory_1'],
            'subcategory_2': row['subcategory_2'],
            'subcategory_3': row['subcategory_3'],
            'examples': row['examples'],
            'bmp_m3_ch4_per_tom': row['bmp_m3_ch4_per_tom'],
            'dry_matter_rate': row['dry_matter_rate'],
            'organic_matter_rate': row['organic_matter_rate'],
            'methane_content_percent': row['methane_content_percent'],
            'nitrogen_content_kg_n_per_tfm': row['nitrogen_content_kg_n_per_tfm'],
        }
    
    def list_all_feedstocks(self) -> list:
        """
        Liste tous les intrants disponibles
        
        Returns:
            Liste de dictionnaires avec les caractéristiques de chaque intrant
        """
        if not Path(self.db_path).exists():
            return []
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                feedstock_code,
                code_2bs,
                category,
                subcategory_1,
                subcategory_2,
                subcategory_3,
                examples
            FROM feedstocks
            ORDER BY feedstock_code
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                'feedstock_code': row['feedstock_code'],
                'code_2bs': row['code_2bs'],
                'category': row['category'],
                'subcategory_1': row['subcategory_1'],
                'subcategory_2': row['subcategory_2'],
                'subcategory_3': row['subcategory_3'],
                'examples': row['examples'],
            }
            for row in rows
        ]




