"""
Chargeur d'ontologie YAML.

Ce module permet de charger une ontologie définie dans un fichier YAML
et de la convertir en une structure utilisable par Memory Hub.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from memory_hub.ontology.base import ClassificationResult, IOntology, OntologyNode

logger = logging.getLogger(__name__)


class YamlOntology(IOntology):
    """
    Implémentation de IOntology qui charge l'ontologie depuis un fichier YAML.
    
    Attributes:
        yaml_path: Chemin vers le fichier YAML.
        root: Nœud racine de l'ontologie.
        _nodes: Cache de tous les nœuds (ID -> OntologyNode).
    """
    
    def __init__(self, yaml_path: Path):
        """
        Initialiser le chargeur d'ontologie.
        
        Args:
            yaml_path: Chemin vers le fichier YAML contenant l'ontologie.
        
        Raises:
            FileNotFoundError: Si le fichier YAML n'existe pas.
            yaml.YAMLError: Si le fichier YAML est mal formé.
        """
        self.yaml_path = yaml_path
        self._nodes: Dict[str, OntologyNode] = {}
        
        if not yaml_path.exists():
            raise FileNotFoundError(f"Fichier d'ontologie introuvable: {yaml_path}")
        
        self.root = self._load()
        self._build_node_cache(self.root, None)
        
        logger.info(f"Ontologie chargée depuis {yaml_path} avec {len(self._nodes)} nœuds")
    
    def _load(self) -> OntologyNode:
        """
        Charger le fichier YAML et construire l'arbre d'ontologie.
        
        Returns:
            OntologyNode: Nœud racine de l'ontologie.
        """
        with open(self.yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        
        if not data:
            raise ValueError(f"Fichier YAML vide: {self.yaml_path}")
        
        # Le fichier YAML doit avoir une seule racine (un dictionnaire)
        if not isinstance(data, dict) or len(data) != 1:
            raise ValueError(
                f"Fichier YAML doit avoir une seule racine: {self.yaml_path}"
            )
        
        # Récupérer la clé racine (ex: '000')
        root_id = next(iter(data.keys()))
        root_data = data[root_id]
        
        # Construire le nœud racine
        return self._build_node(root_id, root_data, None)
    
    def _build_node(
        self,
        node_id: str,
        node_data: Dict[str, Any],
        parent_id: Optional[str]
    ) -> OntologyNode:
        """
        Construire un nœud OntologyNode à partir des données YAML.
        
        Args:
            node_id: ID du nœud.
            node_data: Données du nœud depuis le YAML.
            parent_id: ID du nœud parent (None pour la racine).
        
        Returns:
            OntologyNode: Nœud construit.
        """
        children = {}
        if "children" in node_data and node_data["children"]:
            for child_id, child_data in node_data["children"].items():
                children[child_id] = self._build_node(child_id, child_data, node_id)
        
        return OntologyNode(
            id=node_id,
            name=node_data.get("name", node_id),
            description=node_data.get("description"),
            parent_id=parent_id,
            children=children
        )
    
    def _build_node_cache(
        self,
        node: OntologyNode,
        parent_id: Optional[str]
    ) -> None:
        """
        Construire un cache de tous les nœuds pour un accès rapide.
        
        Args:
            node: Nœud à ajouter au cache.
            parent_id: ID du nœud parent.
        """
        # Ajouter le nœud au cache
        self._nodes[node.id] = node
        
        # Ajouter les enfants
        for child in node.children.values():
            self._build_node_cache(child, node.id)
    
    def get_root(self) -> OntologyNode:
        """
        Récupérer le nœud racine de l'ontologie.
        
        Returns:
            OntologyNode: Nœud racine.
        """
        return self.root
    
    def get_node(self, node_id: str) -> Optional[OntologyNode]:
        """
        Récupérer un nœud par son ID.
        
        Args:
            node_id: ID du nœud (ex: '100.101').
        
        Returns:
            OntologyNode: Nœud trouvé, ou None.
        """
        return self._nodes.get(node_id)
    
    def get_node_by_path(self, path: str) -> Optional[OntologyNode]:
        """
        Récupérer un nœud par son chemin complet.
        
        Args:
            path: Chemin du nœud (ex: '100.101.1011').
        
        Returns:
            OntologyNode: Nœud trouvé, ou None.
        """
        # Pour l'instant, on utilise l'ID directement
        # À améliorer: parser le chemin et naviguer dans l'arbre
        return self._nodes.get(path)
    
    def get_children(self, node_id: str) -> list[OntologyNode]:
        """
        Récupérer les enfants d'un nœud.
        
        Args:
            node_id: ID du nœud parent.
        
        Returns:
            List[OntologyNode]: Liste des enfants.
        """
        node = self.get_node(node_id)
        if node is None:
            return []
        return list(node.children.values())
    
    def get_ancestors(self, node_id: str) -> list[OntologyNode]:
        """
        Récupérer tous les ancêtres d'un nœud (du parent à la racine).
        
        Args:
            node_id: ID du nœud.
        
        Returns:
            List[OntologyNode]: Liste des ancêtres (ordre: parent -> racine).
        """
        ancestors = []
        current_id = node_id
        
        while True:
            node = self.get_node(current_id)
            if node is None or node.parent_id is None:
                break
            parent = self.get_node(node.parent_id)
            if parent is None:
                break
            ancestors.append(parent)
            current_id = parent.id
        
        return ancestors
    
    def search_nodes(self, query: str) -> list[OntologyNode]:
        """
        Rechercher des nœuds par nom ou description.
        
        Args:
            query: Terme de recherche (insensible à la casse).
        
        Returns:
            List[OntologyNode]: Nœuds correspondants.
        """
        query_lower = query.lower()
        results = []
        
        for node in self._nodes.values():
            if (
                query_lower in node.name.lower() or
                (node.description and query_lower in node.description.lower())
            ):
                results.append(node)
        
        return results
    
    def classify(self, text: str) -> ClassificationResult:
        """
        Classer un texte dans l'ontologie.
        
        Pour l'instant, cette implémentation est basique et retourne
        toujours le nœud racine. À améliorer avec du NLP.
        
        Args:
            text: Texte à classer.
        
        Returns:
            ClassificationResult: Résultat de la classification.
        
        Raises:
            ValueError: Si le texte est vide.
        """
        if not text or not text.strip():
            raise ValueError("Le texte à classer ne peut pas être vide")
        
        # TODO: Implémenter une classification intelligente
        # Pour l'instant, on retourne le nœud racine avec une confiance faible
        return ClassificationResult(
            node=self.root,
            confidence=0.1,
            alternatives=[]
        )
    
    def get_all_nodes(self) -> Dict[str, OntologyNode]:
        """
        Récupérer tous les nœuds de l'ontologie.
        
        Returns:
            Dict[str, OntologyNode]: Tous les nœuds (clé = ID).
        """
        return self._nodes.copy()
    
    def validate_node(self, node_id: str) -> bool:
        """
        Vérifier qu'un nœud existe.
        
        Args:
            node_id: ID du nœud à valider.
        
        Returns:
            bool: True si le nœud existe, False sinon.
        """
        return node_id in self._nodes
    
    def get_path(self, node_id: str) -> Optional[str]:
        """
        Récupérer le chemin complet d'un nœud (ex: '100.101.1011').
        
        Args:
            node_id: ID du nœud.
        
        Returns:
            str: Chemin complet, ou None si le nœud n'existe pas.
        """
        node = self.get_node(node_id)
        if node is None:
            return None
        
        # Construire le chemin depuis la racine
        path_parts = []
        current_id = node_id
        
        while True:
            node = self.get_node(current_id)
            if node is None:
                break
            path_parts.append(node.id)
            if node.parent_id is None:
                break
            current_id = node.parent_id
        
        # Inverser pour avoir racine -> nœud
        path_parts.reverse()
        return ".".join(path_parts)
