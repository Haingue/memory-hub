"""
Memory Hub - Système de mémoire externe modulaire pour agents OpenClaw/Hermes

Ce package fournit une architecture modulaire pour interagir avec des bases de
connaissances externes (Docmost, TriliumNext) via une indexation vectorielle
(Qdrant) et une classification ontologique (Dewey-like).
"""

__version__ = "0.1.0"
__author__ = "Lineyo, Coddy"
__license__ = "MIT"

# Imports publics
from memory_hub.connectors.base import Document, DocumentMetadata, IKnowledgeSource
from memory_hub.indexers.base import IIndexer, IndexedDocument, VectorSearchResult
from memory_hub.ontology.base import IOntology, OntologyNode
from memory_hub.core.orchestrator import IOrchestrator

__all__ = [
    # Connecteurs
    "Document",
    "DocumentMetadata", 
    "IKnowledgeSource",
    # Indexeurs
    "IIndexer",
    "IndexedDocument",
    "VectorSearchResult",
    # Ontologie
    "IOntology",
    "OntologyNode",
    # Orchestrateur
    "IOrchestrator",
]
