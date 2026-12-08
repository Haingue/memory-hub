"""
Indexeur Qdrant pour Memory Hub.

Ce module implémente l'interface IIndexer pour interagir avec
Qdrant, une base de données vectorielle open-source.
Il permet d'indexer des documents et d'effectuer des recherches
sémantiques via des embeddings.

Dépendances:
    - qdrant-client: Client Python pour Qdrant.
    - sentence-transformers (optionnel): Pour générer des embeddings.
"""

import logging
import time
from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient, models
import requests

from memory_hub.connectors.base import Document
from memory_hub.indexers.base import (
    IIndexer,
    IndexedDocument,
    SearchRequest,
    VectorSearchResult,
)

logger = logging.getLogger(__name__)


class QdrantIndexer(IIndexer):
    """
    Indexeur vectoriel utilisant Qdrant.
    
    Ce connecteur implémente l'interface IIndexer pour permettre
    à Memory Hub d'indexer des documents et d'effectuer des recherches
    vectorielles.
    
    Attributes:
        host: Hôte Qdrant (ex: "localhost" ou "qdrant.k3s.home.haingue.fr").
        port: Port Qdrant (défaut: 6333).
        collection_name: Nom de la collection Qdrant (défaut: "memory_hub").
        vector_size: Taille des vecteurs (défaut: 384, compatible avec all-MiniLM-L6-v2).
        client: Client Qdrant.
    
    Example:
        ```python
        indexer = QdrantIndexer(
            host="localhost",
            port=6333,
            collection_name="memory_hub"
        )
        indexer.initialize()
        
        # Indexer un document
        doc = Document(id="1", title="Test", content="Ceci est un test")
        indexed = indexer.index_document(doc)
        
        # Rechercher
        results = indexer.search(SearchRequest(query="test", limit=5))
        ```
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6333,
        collection_name: str = "memory_hub",
        vector_size: int = 384,
        use_https: bool = False
    ):
        """
        Initialiser l'indexeur Qdrant.
        
        Args:
            host: Hôte Qdrant.
            port: Port Qdrant.
            collection_name: Nom de la collection.
            vector_size: Taille des vecteurs (défaut: 384).
            use_https: Utiliser HTTPS (défaut: False).
        """
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.vector_size = vector_size
        self.use_https = use_https
        self._client: Optional[QdrantClient] = None
        self._base_url = f"{'https' if use_https else 'http'}://{host}:{port}"
        
        logger.info(
            f"Indexeur Qdrant initialisé: {host}:{port} "
            f"(collection: {collection_name}, vector_size: {vector_size})"
        )
    
    @property
    def client(self) -> QdrantClient:
        """
        Récupérer ou créer le client Qdrant.
        
        Returns:
            QdrantClient: Client Qdrant configuré.
        """
        if self._client is None:
            self._client = QdrantClient(
                host=self.host,
                port=self.port,
                https=self.use_https
            )
        return self._client
    
    def initialize(self) -> None:
        """
        Initialiser la collection Qdrant.
        
        Crée la collection si elle n'existe pas, avec la configuration
        adaptée aux embeddings.
        
        Raises:
            ConnectionError: Si la connexion à Qdrant échoue.
        """
        try:
            # Vérifier si la collection existe
            collections = self.client.get_collections()
            collection_names = [c.name for c in collections.collections]
            
            if self.collection_name not in collection_names:
                # Créer la collection
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=models.VectorParams(
                        size=self.vector_size,
                        distance=models.Distance.COSINE
                    )
                )
                logger.info(f"Collection {self.collection_name} créée")
            else:
                logger.info(f"Collection {self.collection_name} existe déjà")
                
            # Vérifier la configuration de la collection
            collection_info = self.client.get_collection(self.collection_name)
            actual_vector_size = collection_info.config.params.vectors.size
            if actual_vector_size != self.vector_size:
                logger.warning(
                    f"La taille des vecteurs de la collection ({actual_vector_size}) "
                    f"ne correspond pas à la taille attendue ({self.vector_size})"
                )
                
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation de Qdrant: {e}")
            raise ConnectionError(f"Impossible de se connecter à Qdrant: {e}")
    
    def _generate_embedding(self, text: str) -> List[float]:
        """
        Générer un embedding pour un texte avec all-MiniLM-L6-v2.
        
        Cette méthode utilise le modèle SentenceTransformer 'all-MiniLM-L6-v2'
        pour générer des embeddings de 384 dimensions.
        
        Args:
            text: Texte à vectoriser.
        
        Returns:
            List[float]: Vecteur d'embedding (384 dimensions).
        
        Note:
            Le modèle est chargé à la première utilisation et mis en cache.
            Dépendances: sentence-transformers, torch.
        """
        try:
            # Charger le modèle (lazy loading pour éviter de le charger inutilement)
            if not hasattr(self, '_embedding_model'):
                from sentence_transformers import SentenceTransformer
                logger.info("Chargement du modèle d'embedding all-MiniLM-L6-v2...")
                self._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                logger.info("Modèle d'embedding chargé")
            
            # Générer l'embedding
            embedding = self._embedding_model.encode(text, convert_to_tensor=True)
            vector = embedding.cpu().numpy().tolist()
            
            # Vérifier que le vecteur a la bonne taille
            if len(vector) != self.vector_size:
                raise ValueError(
                    f"Vecteur de taille incorrecte: {len(vector)} (attendu: {self.vector_size}). "
                    f"Le modèle 'all-MiniLM-L6-v2' doit générer des vecteurs de 384 dimensions."
                )
            
            return vector
            
        except ImportError:
            logger.warning(
                "sentence-transformers non disponible. Utilisation d'un vecteur factice. "
                "Installez-le avec: pip install sentence-transformers"
            )
            # Fallback: vecteur factice basé sur le hash du texte
            import hashlib
            import numpy as np
            hash_obj = hashlib.sha256(text.encode()).hexdigest()
            seed = int(hash_obj, 16) % (2**32)
            np.random.seed(seed)
            return np.random.rand(self.vector_size).tolist()
    
    def _document_to_point(self, document: Document) -> Dict[str, Any]:
        """
        Convertir un Document en un dictionnaire pour Qdrant.
        
        Args:
            document: Document à indexer.
        
        Returns:
            Dict[str, Any]: Point Qdrant avec vecteur et payload.
        """
        # Générer l'embedding
        vector = self._generate_embedding(document.content)
        
        # Créer le payload avec les métadonnées (filtrer les valeurs None)
        payload = {
            "document_id": document.id,
            "title": document.title,
            "content": document.content,
            "source": document.source,
        }
        
        # Ajouter les métadonnées si elles existent
        if document.metadata.source_id:
            payload["source_id"] = document.metadata.source_id
        if document.metadata.ontology_class:
            payload["ontology_class"] = document.metadata.ontology_class
        if document.metadata.created_at:
            payload["created_at"] = document.metadata.created_at.isoformat()
        if document.metadata.updated_at:
            payload["updated_at"] = document.metadata.updated_at.isoformat()
        if document.metadata.author:
            payload["author"] = document.metadata.author
        if document.metadata.tags:
            payload["tags"] = document.metadata.tags
        if document.metadata.extra:
            payload["extra"] = document.metadata.extra
        
        # Convertir l'ID en entier (Qdrant v1.7.0 n'accepte que les entiers ou UUID)
        # On utilise un hash de l'ID pour générer un entier unique
        import hashlib
        point_id = int(hashlib.sha256(document.id.encode()).hexdigest(), 16) % (2**63)
        
        return {
            "id": point_id,
            "vector": vector,
            "payload": payload
        }
    
    def index_document(self, document: Document) -> IndexedDocument:
        """
        Indexer un seul document dans Qdrant.
        
        Args:
            document: Document à indexer.
        
        Returns:
            IndexedDocument: Document indexé avec son ID et vecteur.
        
        Raises:
            ValueError: Si le document est invalide.
            ConnectionError: Si la connexion à Qdrant échoue.
        """
        import datetime
        
        if not document.id:
            raise ValueError("Le document doit avoir un ID")
        
        try:
            point = self._document_to_point(document)
            
            # Indexer le point dans Qdrant via l'API REST (format pour v1.7.0)
            # Qdrant v1.7.0 attend: {"points": [{"id": ..., "vector": [...], "payload": {...}}]}
            url = f"{self._base_url}/collections/{self.collection_name}/points"
            
            # Convertir le point en format Qdrant v1.7.0
            qdrant_points = {
                "points": [point]
            }
            
            response = requests.put(url, json=qdrant_points)
            
            if response.status_code != 200:
                logger.error(f"Response status: {response.status_code}, body: {response.text}")
                raise ConnectionError(f"Erreur Qdrant: {response.text}")
            
            logger.debug(f"Document {document.id} indexé dans Qdrant")
            
            return IndexedDocument(
                id=document.id,
                document_id=document.id,
                vector=point["vector"],
                metadata=document.metadata,
                indexed_at=datetime.datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Erreur lors de l'indexation du document {document.id}: {e}")
            raise ConnectionError(f"Impossible d'indexer le document: {e}")
    
    def index_documents(self, documents: List[Document]) -> List[IndexedDocument]:
        """
        Indexer plusieurs documents dans Qdrant (optimisé pour les batches).
        
        Args:
            documents: Liste de documents à indexer.
        
        Returns:
            List[IndexedDocument]: Liste des documents indexés.
        
        Raises:
            ValueError: Si un document est invalide.
            ConnectionError: Si la connexion à Qdrant échoue.
        """
        import datetime
        
        if not documents:
            return []
        
        try:
            # Convertir tous les documents en points
            points = [self._document_to_point(doc) for doc in documents]
            
            # Indexer en batch via l'API REST
            url = f"{self._base_url}/collections/{self.collection_name}/points?wait=true"
            response = requests.put(url, json={"points": points})
            
            if response.status_code != 200:
                raise ConnectionError(f"Erreur Qdrant: {response.text}")
            
            logger.debug(f"{len(documents)} documents indexés dans Qdrant")
            
            # Retourner les IndexedDocument
            return [
                IndexedDocument(
                    id=doc.id,
                    document_id=doc.id,
                    vector=point["vector"],
                    metadata=doc.metadata,
                    indexed_at=datetime.datetime.utcnow()
                )
                for doc, point in zip(documents, points)
            ]
            
        except Exception as e:
            logger.error(f"Erreur lors de l'indexation des documents: {e}")
            raise ConnectionError(f"Impossible d'indexer les documents: {e}")
    
    def search(self, request: SearchRequest) -> VectorSearchResult:
        """
        Effectuer une recherche vectorielle dans Qdrant.
        
        Args:
            request: Requête de recherche.
        
        Returns:
            VectorSearchResult: Résultat de la recherche.
        
        Raises:
            ConnectionError: Si la connexion à Qdrant échoue.
        """
        import datetime
        
        start_time = time.time()
        
        try:
            # Générer l'embedding de la requête
            query_vector = self._generate_embedding(request.query)
            
            # Construire le payload de la requête pour l'API REST
            search_payload = {
                "vector": query_vector,
                "limit": request.limit,
                "with_payload": True,
                "with_vectors": request.include_metadata
            }
            
            # Ajouter le filtre si présent (Qdrant v1.7.0 utilise 'filter' directement)
            if request.filters:
                # Convertir les filtres en format Qdrant v1.7.0
                conditions = []
                for key, value in request.filters.items():
                    if isinstance(value, str):
                        conditions.append({
                            "key": key,
                            "match": {"value": value}
                        })
                    elif isinstance(value, (int, float)):
                        conditions.append({
                            "key": key,
                            "match": {"value": value}
                        })
                    elif isinstance(value, list):
                        conditions.append({
                            "key": key,
                            "match": {"any": value}
                        })
                
                if conditions:
                    search_payload["filter"] = {"must": conditions}
            
            # Effectuer la recherche via l'API REST
            url = f"{self._base_url}/collections/{self.collection_name}/points/search"
            response = requests.post(url, json=search_payload)
            
            if response.status_code != 200:
                raise ConnectionError(f"Erreur Qdrant: {response.text}")
            
            # Parser les résultats
            result_data = response.json()
            results = result_data.get("result", [])
            
            # Convertir les résultats en IndexedDocument
            indexed_docs = []
            scores = []
            for result in results:
                payload = result.get("payload", {})
                # Convertir l'ID en chaîne de caractères (Qdrant peut retourner un int)
                result_id = str(result.get("id"))
                indexed_docs.append(
                    IndexedDocument(
                        id=result_id,
                        document_id=str(payload.get("document_id", result_id)),
                        vector=result.get("vector", []) if request.include_metadata else [],
                        metadata=self._payload_to_metadata(payload),
                        indexed_at=datetime.datetime.utcnow()
                    )
                )
                scores.append(result.get("score", 0.0))
            
            execution_time = (time.time() - start_time) * 1000
            
            logger.debug(
                f"Recherche Qdrant terminée: {len(indexed_docs)} résultats "
                f"en {execution_time:.2f}ms (query: '{request.query}')"
            )
            
            return VectorSearchResult(
                documents=indexed_docs,
                scores=scores,
                total=len(indexed_docs),
                query_vector=query_vector if request.include_metadata else None,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche Qdrant: {e}")
            raise ConnectionError(f"Impossible d'effectuer la recherche: {e}")
    
    def _payload_to_metadata(self, payload: Dict[str, Any]) -> "DocumentMetadata":
        """
        Convertir un payload Qdrant en DocumentMetadata.
        
        Args:
            payload: Payload Qdrant.
        
        Returns:
            DocumentMetadata: Métadonnées du document.
        """
        from memory_hub.connectors.base import DocumentMetadata
        from datetime import datetime
        
        return DocumentMetadata(
            source=payload.get("source", "unknown"),
            source_id=payload.get("source_id", ""),
            created_at=datetime.fromisoformat(payload["created_at"]) if payload.get("created_at") else None,
            updated_at=datetime.fromisoformat(payload["updated_at"]) if payload.get("updated_at") else None,
            author=payload.get("author"),
            tags=payload.get("tags", []),
            ontology_class=payload.get("ontology_class"),
            extra=payload.get("extra", {})
        )
    
    def get_by_id(self, index_id: str) -> Optional[IndexedDocument]:
        """
        Récupérer un document indexé par son ID.
        
        Args:
            index_id: ID du document dans Qdrant.
        
        Returns:
            IndexedDocument: Document trouvé, ou None.
        """
        try:
            result = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[index_id],
                with_payload=True,
                with_vectors=True
            )
            
            if not result:
                return None
            
            payload = result[0].payload
            return IndexedDocument(
                id=index_id,
                document_id=payload.get("document_id", index_id),
                vector=result[0].vector,
                metadata=self._payload_to_metadata(payload),
                indexed_at=datetime.datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du document {index_id}: {e}")
            return None
    
    def delete(self, index_id: str) -> bool:
        """
        Supprimer un document de l'index.
        
        Args:
            index_id: ID du document à supprimer.
        
        Returns:
            bool: True si la suppression a réussi, False sinon.
        """
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.PointIdsList(
                    points=[index_id]
                )
            )
            logger.debug(f"Document {index_id} supprimé de Qdrant")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la suppression du document {index_id}: {e}")
            return False
    
    def delete_by_document_id(self, document_id: str) -> List[str]:
        """
        Supprimer tous les documents avec un ID Memory Hub donné.
        
        Args:
            document_id: ID Memory Hub du document.
        
        Returns:
            List[str]: Liste des IDs Qdrant supprimés.
        """
        try:
            # Récupérer tous les points avec ce document_id
            results = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id)
                        )
                    ]
                ),
                limit=100
            )
            
            # Supprimer chaque point
            deleted_ids = []
            for result in results[0]:
                self.client.delete(
                    collection_name=self.collection_name,
                    points_selector=models.PointIdsList(
                        points=[result.id]
                    )
                )
                deleted_ids.append(result.id)
                
            logger.debug(f"{len(deleted_ids)} documents supprimés pour document_id={document_id}")
            return deleted_ids
            
        except Exception as e:
            logger.error(f"Erreur lors de la suppression des documents pour document_id={document_id}: {e}")
            return []
    
    def clear(self) -> int:
        """
        Supprimer tous les documents de l'index.
        
        Returns:
            int: Nombre de documents supprimés.
        """
        try:
            # Récupérer tous les points
            results = self.client.scroll(
                collection_name=self.collection_name,
                limit=10000
            )
            
            # Supprimer tous les points
            all_ids = [result.id for result in results[0]]
            if all_ids:
                self.client.delete(
                    collection_name=self.collection_name,
                    points_selector=models.PointIdsList(
                        points=all_ids
                    )
                )
            
            logger.info(f"{len(all_ids)} documents supprimés de la collection {self.collection_name}")
            return len(all_ids)
            
        except Exception as e:
            logger.error(f"Erreur lors du vidage de la collection: {e}")
            return 0
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Récupérer les statistiques de l'index.
        
        Returns:
            Dict[str, Any]: Statistiques (nombre de documents, taille, etc.).
        """
        try:
            collection_info = self.client.get_collection(self.collection_name)
            # Pour Qdrant v1.7.0, la structure est : config.params.vectors
            vector_size = collection_info.config.params.vectors.size
            distance = collection_info.config.params.vectors.distance.value
            
            return {
                "collection_name": self.collection_name,
                "vector_size": vector_size,
                "distance": distance,
                "points_count": collection_info.points_count,
                "indexed_vectors": collection_info.indexed_vectors_count,
                "segments_count": collection_info.segments_count
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des stats: {e}")
            return {"error": str(e)}
    
    def health_check(self) -> bool:
        """
        Vérifier que la connexion à Qdrant fonctionne.
        
        Returns:
            bool: True si Qdrant est accessible, False sinon.
        """
        try:
            # Vérifier que la collection existe
            self.client.get_collection(self.collection_name)
            return True
            
        except Exception as e:
            logger.error(f"Health check Qdrant échoué: {e}")
            return False
