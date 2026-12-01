"""
Ontologie pour la classification des documents.

Ce module contient :
- La définition de l'ontologie Dewey-like
- Le chargeur YAML
- Les interfaces pour la classification
"""

from memory_hub.ontology.base import (
    IOntology,
    OntologyNode,
    ClassificationResult,
)

__all__ = [
    "IOntology",
    "OntologyNode",
    "ClassificationResult",
]
