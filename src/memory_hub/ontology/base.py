"""
Interfaces de base pour l'ontologie.

Ce module définit les interfaces que le système d'ontologie doit implémenter,
ainsi que les modèles de données pour les nœuds et la classification.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class OntologyNode(BaseModel):
    """
    Représente un nœud dans l'ontologie.
    
    Attributes:
        id: ID unique du nœud (ex: '100').
        name: Nom du nœud.
        description: Description du nœud.
        parent_id: ID du nœud parent (None pour la racine).
        children: Sous-nœuds (clé = ID, valeur = OntologyNode).
    """
    
    id: str = Field(..., description="ID unique du nœud (ex: '100')")
    name: str = Field(..., description="Nom du nœud")
    description: Optional[str] = Field(None, description="Description du nœud")
    parent_id: Optional[str] = Field(None, description="ID du nœud parent")
    children: Dict[str, "OntologyNode"] = Field(
        default_factory=dict,
        description="Sous-nœuds (clé = ID, valeur = OntologyNode)"
    )
    
    @property
    def path(self) -> str:
        """
        Chemin complet du nœud (ex: '100.101.1011').
        
        Returns:
            str: Chemin complet depuis la racine.
        """
        if self.parent_id is None:
            return self.id
        # Pour l'instant, on retourne juste l'ID (à améliorer avec la hiérarchie)
        return self.id
    
    def get_child(self, child_id: str) -> Optional["OntologyNode"]:
        """
        Récupérer un enfant par son ID.
        
        Args:
            child_id: ID de l'enfant.
        
        Returns:
            OntologyNode: Enfant trouvé, ou None.
        """
        return self.children.get(child_id)


class ClassificationResult(BaseModel):
    """
    Résultat d'une classification.
    
    Attributes:
        node: Nœud suggéré.
        confidence: Score de confiance (0-1).
        alternatives: Autres nœuds possibles.
    """
    
    node: OntologyNode = Field(..., description="Nœud suggéré")
    confidence: float = Field(..., ge=0, le=1, description="Score de confiance (0-1)")
    alternatives: List[OntologyNode] = Field(
        default_factory=list,
        description="Autres nœuds possibles"
    )


class IOntology(ABC):
    """
    Interface pour le système d'ontologie.
    
    Chaque implémentation doit :
    1. Charger la structure de l'ontologie
    2. Permettre la navigation dans l'ontologie
    3. Classifier automatiquement les documents
    
    Example:
        ```python
        class YamlOntology(IOntology):
            def __init__(self, yaml_path: str):
                self.yaml_path = yaml_path
                self.root = self._load_yaml()
            
            def get_root(self) -> OntologyNode:
                return self.root
        ```
    """
    
    @abstractmethod
    def get_root(self) -> OntologyNode:
        """
        Récupérer le nœud racine de l'ontologie.
        
        Returns:
            OntologyNode: Nœud racine.
        """
        pass
    
    @abstractmethod
    def get_node(self, node_id: str) -> Optional[OntologyNode]:
        """
        Récupérer un nœud par son ID.
        
        Args:
            node_id: ID du nœud (ex: '100.101').
        
        Returns:
            OntologyNode: Nœud trouvé, ou None.
        """
        pass
    
    @abstractmethod
    def get_node_by_path(self, path: str) -> Optional[OntologyNode]:
        """
        Récupérer un nœud par son chemin complet.
        
        Args:
            path: Chemin du nœud (ex: '100.101.1011').
        
        Returns:
            OntologyNode: Nœud trouvé, ou None.
        """
        pass
    
    @abstractmethod
    def get_children(self, node_id: str) -> List[OntologyNode]:
        """
        Récupérer les enfants d'un nœud.
        
        Args:
            node_id: ID du nœud parent.
        
        Returns:
            List[OntologyNode]: Liste des enfants.
        """
        pass
    
    @abstractmethod
    def get_ancestors(self, node_id: str) -> List[OntologyNode]:
        """
        Récupérer tous les ancêtres d'un nœud (du parent à la racine).
        
        Args:
            node_id: ID du nœud.
        
        Returns:
            List[OntologyNode]: Liste des ancêtres (ordre: parent -> racine).
        """
        pass
    
    @abstractmethod
    def search_nodes(self, query: str) -> List[OntologyNode]:
        """
        Rechercher des nœuds par nom ou description.
        
        Args:
            query: Terme de recherche.
        
        Returns:
            List[OntologyNode]: Nœuds correspondants.
        """
        pass
    
    @abstractmethod
    def classify(self, text: str) -> ClassificationResult:
        """
        Classer un texte dans l'ontologie.
        
        Args:
            text: Texte à classer.
        
        Returns:
            ClassificationResult: Résultat de la classification.
        
        Raises:
            ValueError: Si le texte est vide.
        """
        pass
    
    @abstractmethod
    def get_all_nodes(self) -> Dict[str, OntologyNode]:
        """
        Récupérer tous les nœuds de l'ontologie.
        
        Returns:
            Dict[str, OntologyNode]: Tous les nœuds (clé = ID).
        """
        pass
    
    @abstractmethod
    def validate_node(self, node_id: str) -> bool:
        """
        Vérifier qu'un nœud existe.
        
        Args:
            node_id: ID du nœud à valider.
        
        Returns:
            bool: True si le nœud existe, False sinon.
        """
        pass
