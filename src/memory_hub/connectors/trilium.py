"""
Connecteur TriliumNext pour Memory Hub.

Ce module implémente l'interface IKnowledgeSource pour interagir avec
l'API ETAPI de TriliumNext. Il permet de rechercher, récupérer et lister
des notes depuis une instance TriliumNext.

Note: L'API ETAPI est disponible depuis TriliumNext v0.50.
"""

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from memory_hub.connectors.base import (
    Document,
    DocumentMetadata,
    IKnowledgeSource,
    SearchResult,
)

logger = logging.getLogger(__name__)


class TriliumConnector(IKnowledgeSource):
    """
    Connecteur pour TriliumNext.
    
    Ce connecteur implémente l'interface IKnowledgeSource pour permettre
    à Memory Hub d'interagir avec une instance TriliumNext via son API ETAPI.
    
    Attributes:
        api_url: URL de base de l'API TriliumNext (ex: "http://trilium.k3s.home.haingue.fr").
        api_token: Token ETAPI pour l'authentification.
        timeout: Timeout en secondes pour les requêtes HTTP (défaut: 10.0).
        use_bearer: Utiliser le format "Bearer" pour le token (défaut: True).
        client: Client HTTP async (httpx.AsyncClient).
    
    Example:
        ```python
        connector = TriliumConnector(
            api_url="http://trilium.k3s.home.haingue.fr",
            api_token="ta_token_etapi"
        )
        results = connector.search("Kubernetes", limit=5)
        ```
    """
    
    def __init__(
        self,
        api_url: str,
        api_token: str,
        timeout: float = 10.0,
        use_bearer: bool = True,
        host_header: Optional[str] = None
    ):
        """
        Initialiser le connecteur TriliumNext.
        
        Args:
            api_url: URL de base de l'API TriliumNext.
            api_token: Token ETAPI pour l'authentification.
            timeout: Timeout en secondes pour les requêtes HTTP.
            use_bearer: Si True, utilise "Bearer <token>", sinon "ETAPITOKEN <token>".
            host_header: Header Host à utiliser (pour les Ingress K3S).
        
        Raises:
            ValueError: Si api_url ou api_token est vide.
        """
        if not api_url:
            raise ValueError("api_url ne peut pas être vide")
        if not api_token:
            raise ValueError("api_token ne peut pas être vide")
        
        self.api_url = api_url.rstrip("/")
        self.api_token = api_token
        self.timeout = timeout
        self.use_bearer = use_bearer
        self.host_header = host_header
        self._client: Optional[httpx.AsyncClient] = None
        
        logger.info(f"Connecteur TriliumNext initialisé: {self.api_url}")
    
    @property
    def client(self) -> httpx.AsyncClient:
        """
        Récupérer ou créer le client HTTP async.
        
        Returns:
            httpx.AsyncClient: Client HTTP configuré.
        """
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client
    
    async def close(self) -> None:
        """Fermer le client HTTP."""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.debug("Client HTTP TriliumNext fermé")
    
    def _get_headers(self, include_host: bool = True) -> Dict[str, str]:
        """
        Récupérer les headers pour les requêtes HTTP.
        
        Args:
            include_host: Si True, inclut le header Host (pour les Ingress).
        
        Returns:
            Dict[str, str]: Headers avec le token ETAPI et éventuellement Host.
        """
        if self.use_bearer:
            auth_header = f"Bearer {self.api_token}"
        else:
            auth_header = self.api_token
        
        headers = {
            "Authorization": auth_header,
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        if include_host and self.host_header:
            headers["Host"] = self.host_header
        
        return headers
    
    def _build_url(self, endpoint: str) -> str:
        """
        Construire une URL complète à partir d'un endpoint.
        
        Args:
            endpoint: Endpoint de l'API (ex: "/etapi/notes").
        
        Returns:
            str: URL complète.
        """
        return f"{self.api_url}{endpoint}"
    
    def _handle_error(self, response: httpx.Response, context: str) -> None:
        """
        Gérer les erreurs HTTP.
        
        Args:
            response: Réponse HTTP.
            context: Contexte de l'erreur (pour les logs).
        
        Raises:
            ConnectionError: Si la connexion a échoué.
            ValueError: Si la requête est invalide.
            Exception: Pour les autres erreurs.
        """
        if response.status_code == 401:
            raise ConnectionError(
                f"[TriliumNext] Authentification échouée: token invalide ou expiré ({context})"
            )
        elif response.status_code == 403:
            raise ConnectionError(
                f"[TriliumNext] Accès refusé: permissions insuffisantes ou note protégée ({context})"
            )
        elif response.status_code == 404:
            raise ValueError(
                f"[TriliumNext] Ressource non trouvée: {response.url} ({context})"
            )
        elif response.status_code == 429:
            raise ConnectionError(
                f"[TriliumNext] Trop de requêtes: rate limiting ({context})"
            )
        elif response.status_code >= 500:
            raise ConnectionError(
                f"[TriliumNext] Erreur serveur: {response.status_code} ({context})"
            )
        else:
            logger.warning(
                f"[TriliumNext] Réponse inattendue: {response.status_code} - {response.text[:100]}"
            )
    
    def _to_document(self, note_data: Dict[str, Any], content: Optional[str] = None) -> Document:
        """
        Convertir les données d'une note TriliumNext en un objet Document.
        
        Args:
            note_data: Données de la note depuis l'API TriliumNext.
            content: Contenu de la note (optionnel, récupéré séparément).
        
        Returns:
            Document: Objet Document standardisé.
        """
        note_id = note_data.get("noteId", "")
        title = note_data.get("title", "Sans titre")
        note_type = note_data.get("type", "text")
        
        # Récupérer le contenu si non fourni
        if content is None:
            content = note_data.get("content", "")
        
        # Extraire les métadonnées
        metadata = DocumentMetadata(
            source="trilium",
            source_id=note_id,
            created_at=note_data.get("dateCreated"),
            updated_at=note_data.get("dateModified"),
            author=note_data.get("ownerId"),  # ID de l'auteur (à améliorer)
            tags=note_data.get("labels", []),
            ontology_class=None,  # À définir par l'orchestrateur
            extra={
                "type": note_type,
                "isProtected": note_data.get("isProtected", False),
                "isArchived": note_data.get("isArchived", False),
                "parentNoteId": note_data.get("parentNoteId"),
                "notePath": note_data.get("notePath", ""),
                "mime": note_data.get("mime"),
                "size": note_data.get("size")
            }
        )
        
        return Document(
            id=f"trilium_{note_id}",
            title=title,
            content=content,
            url=f"{self.api_url}/#notes/{note_id}",
            metadata=metadata
        )
    
    def _get_note_content(self, note_id: str) -> str:
        """
        Récupérer le contenu d'une note TriliumNext.
        
        Args:
            note_id: ID de la note.
        
        Returns:
            str: Contenu de la note (HTML ou Markdown).
        
        Raises:
            ConnectionError: Si la connexion échoue.
        """
        import httpx
        
        url = self._build_url(f"/etapi/notes/{note_id}/content")
        headers = self._get_headers()
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, headers=headers)
                
                if response.status_code == 404:
                    return ""
                elif response.status_code != 200:
                    self._handle_error(response, f"get_note_content: note_id='{note_id}'")
                
                # Le contenu peut être en HTML ou Markdown
                return response.text
                
        except httpx.TimeoutException:
            logger.error(f"[TriliumNext] Timeout lors de la récupération du contenu: {note_id}")
            raise ConnectionError("Timeout: la requête a pris trop de temps")
        except httpx.RequestError as e:
            logger.error(f"[TriliumNext] Erreur de requête: {e}")
            raise ConnectionError(f"Erreur de connexion: {e}")
    
    def search(
        self,
        query: str,
        limit: int = 10,
        offset: int = 0,
        ancestor_note_id: Optional[str] = None,
        fast_search: bool = False,
        include_archived: bool = False
    ) -> SearchResult:
        """
        Rechercher des notes dans TriliumNext.
        
        Args:
            query: Terme de recherche (syntaxe TriliumNext).
            limit: Nombre maximum de résultats.
            offset: Décalage pour la pagination.
            ancestor_note_id: ID de la note ancêtre pour limiter la recherche à un sous-arbre.
            fast_search: Si True, ignore le contenu (recherche dans les métadonnées seulement).
            include_archived: Si True, inclut les notes archivées.
        
        Returns:
            SearchResult: Résultat de la recherche.
        
        Raises:
            ConnectionError: Si la connexion à TriliumNext échoue.
            ValueError: Si la requête est invalide.
        """
        import httpx
        
        start_time = time.time()
        url = self._build_url("/etapi/notes")
        headers = self._get_headers()
        
        # Le paramètre 'search' est obligatoire dans TriliumNext
        # Si query est vide, on utilise un point (.) pour tout rechercher
        search_query = query if query.strip() else "."
        
        params: Dict[str, Any] = {
            "search": search_query,
            "limit": limit,
            "fastSearch": str(fast_search).lower(),
            "includeArchivedNotes": str(include_archived).lower()
        }
        
        # Si aucun ancestorNoteId n'est spécifié, on utilise 'root' pour récupérer toutes les notes
        if ancestor_note_id:
            params["ancestorNoteId"] = ancestor_note_id
        else:
            params["ancestorNoteId"] = "root"
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, headers=headers, params=params)
                
                if response.status_code != 200:
                    self._handle_error(response, f"recherche: query='{search_query}'")
                
                data = response.json()
                # Gérer les différents formats de réponse (notes vs results)
                notes = data.get("notes", data.get("results", []))
                total = data.get("total", len(notes))
                
                # Récupérer le contenu pour chaque note (si fast_search=False)
                documents = []
                for note in notes:
                    if fast_search:
                        # Si fast_search, on n'a pas besoin du contenu
                        documents.append(self._to_document(note, content=""))
                    else:
                        # Récupérer le contenu séparément
                        content = self._get_note_content(note["noteId"])
                        documents.append(self._to_document(note, content=content))
                
                execution_time = (time.time() - start_time) * 1000
                
                logger.debug(
                    f"[TriliumNext] Recherche terminée: {len(documents)} résultats "
                    f"en {execution_time:.2f}ms (query='{search_query}')"
                )
                
                return SearchResult(
                    documents=documents,
                    total=total,
                    query=query,
                    source="trilium",
                    execution_time_ms=execution_time
                )
                
        except httpx.TimeoutException:
            logger.error(f"[TriliumNext] Timeout lors de la recherche: {query}")
            raise ConnectionError("Timeout: la requête a pris trop de temps")
        except httpx.RequestError as e:
            logger.error(f"[TriliumNext] Erreur de requête: {e}")
            raise ConnectionError(f"Erreur de connexion: {e}")
        except Exception as e:
            logger.error(f"[TriliumNext] Erreur inattendue: {e}")
            raise
    
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        """
        Récupérer une note par son ID.
        
        Args:
            doc_id: ID de la note dans TriliumNext (sans le préfixe "trilium_").
        
        Returns:
            Document: La note trouvée, ou None si elle n'existe pas.
        
        Raises:
            ConnectionError: Si la connexion à TriliumNext échoue.
        """
        import httpx
        
        # Retirer le préfixe "trilium_" si présent
        if doc_id.startswith("trilium_"):
            doc_id = doc_id[8:]
        
        start_time = time.time()
        url = self._build_url(f"/etapi/notes/{doc_id}")
        headers = self._get_headers()
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, headers=headers)
                
                if response.status_code == 404:
                    return None
                elif response.status_code != 200:
                    self._handle_error(response, f"get_by_id: doc_id='{doc_id}'")
                
                note_data = response.json()
                
                # Récupérer le contenu
                content = self._get_note_content(doc_id)
                document = self._to_document(note_data, content=content)
                
                execution_time = (time.time() - start_time) * 1000
                logger.debug(
                    f"[TriliumNext] Récupération par ID terminée: {document.id} "
                    f"en {execution_time:.2f}ms"
                )
                
                return document
                
        except httpx.TimeoutException:
            logger.error(f"[TriliumNext] Timeout lors de la récupération: {doc_id}")
            raise ConnectionError("Timeout: la requête a pris trop de temps")
        except httpx.RequestError as e:
            logger.error(f"[TriliumNext] Erreur de requête: {e}")
            raise ConnectionError(f"Erreur de connexion: {e}")
        except Exception as e:
            logger.error(f"[TriliumNext] Erreur inattendue: {e}")
            raise
    
    def list_all(
        self,
        limit: Optional[int] = None,
        offset: int = 0,
        ancestor_note_id: Optional[str] = None,
        fast_search: bool = True
    ) -> SearchResult:
        """
        Lister toutes les notes de TriliumNext.
        
        Attention: Cette méthode peut être lente et consommatrice en mémoire
        pour les grandes instances. Utiliser avec précaution.
        
        Args:
            limit: Nombre maximum de notes à retourner (None = toutes).
            offset: Décalage pour la pagination.
            ancestor_note_id: ID de la note ancêtre pour limiter la liste à un sous-arbre.
            fast_search: Si True, ignore le contenu (plus rapide).
        
        Returns:
            SearchResult: Résultat avec toutes les notes.
        
        Raises:
            ConnectionError: Si la connexion à TriliumNext échoue.
        """
        import httpx
        
        start_time = time.time()
        url = self._build_url("/etapi/notes")
        headers = self._get_headers()
        
        all_documents: List[Document] = []
        current_offset = offset
        batch_size = limit if limit and limit <= 100 else 100
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                while True:
                    # Utiliser un caractère générique pour la recherche
                    params: Dict[str, Any] = {
                        "search": "*",
                        "limit": batch_size,
                        "offset": current_offset,
                        "fastSearch": str(fast_search).lower()
                    }
                    
                    if ancestor_note_id:
                        params["ancestorNoteId"] = ancestor_note_id
                    
                    response = client.get(url, headers=headers, params=params)
                    
                    if response.status_code != 200:
                        self._handle_error(response, f"list_all: offset={current_offset}")
                    
                    data = response.json()
                    notes = data.get("notes", [])
                    
                    if not notes:
                        break
                    
                    # Récupérer le contenu si nécessaire
                    for note in notes:
                        if fast_search:
                            all_documents.append(self._to_document(note, content=""))
                        else:
                            content = self._get_note_content(note["noteId"])
                            all_documents.append(self._to_document(note, content=content))
                    
                    # Vérifier si on a atteint la limite
                    if limit and len(all_documents) >= limit:
                        all_documents = all_documents[:limit]
                        break
                    
                    current_offset += batch_size
                    
                    # Vérifier si on a tout récupéré
                    if len(notes) < batch_size:
                        break
                
                execution_time = (time.time() - start_time) * 1000
                
                logger.debug(
                    f"[TriliumNext] Liste complète terminée: {len(all_documents)} notes "
                    f"en {execution_time:.2f}ms"
                )
                
                return SearchResult(
                    documents=all_documents,
                    total=len(all_documents),
                    query="",
                    source="trilium",
                    execution_time_ms=execution_time
                )
                
        except httpx.TimeoutException:
            logger.error(f"[TriliumNext] Timeout lors de la liste complète")
            raise ConnectionError("Timeout: la requête a pris trop de temps")
        except httpx.RequestError as e:
            logger.error(f"[TriliumNext] Erreur de requête: {e}")
            raise ConnectionError(f"Erreur de connexion: {e}")
        except Exception as e:
            logger.error(f"[TriliumNext] Erreur inattendue: {e}")
            raise
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        Récupérer les métadonnées du connecteur.
        
        Returns:
            Dict[str, Any]: Métadonnées (nom, version, etc.).
        """
        return {
            "source": "trilium",
            "api_url": self.api_url,
            "connector_version": "0.1.0",
            "description": "Connecteur TriliumNext pour Memory Hub",
            "use_bearer": self.use_bearer,
            "host_header": self.host_header
        }
    
    def create_note(
        self,
        title: str,
        content: str,
        note_type: str = "text",
        parent_note_id: str = "root"
    ) -> Optional[Document]:
        """
        Créer une nouvelle note dans TriliumNext.
        
        Args:
            title: Titre de la note.
            content: Contenu de la note (HTML ou Markdown).
            note_type: Type de la note (ex: "text", "markdown", "file").
            parent_note_id: ID de la note parente (défaut: "root").
        
        Returns:
            Document: La note créée, ou None en cas d'erreur.
        
        Raises:
            ConnectionError: Si la connexion échoue.
            ValueError: Si les paramètres sont invalides.
        """
        import httpx
        import random
        import string
        
        # Générer un ID valide (lettres + chiffres + underscores)
        def generate_id(length: int = 10) -> str:
            chars = string.ascii_letters + string.digits + '_'
            return ''.join(random.choice(chars) for _ in range(length))
        
        note_id = generate_id(10)
        
        new_note = {
            "noteId": note_id,
            "title": title,
            "type": note_type,
            "parentNoteId": parent_note_id,
            "content": content
        }
        
        url = self._build_url("/etapi/create-note")
        headers = self._get_headers()
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=headers, json=new_note)
                
                if response.status_code == 201:
                    note_data = response.json().get("note", {})
                    # Récupérer le contenu pour créer un Document complet
                    full_note = self.get_by_id(note_id)
                    if full_note:
                        logger.debug(f"[TriliumNext] Note créée: {full_note.title} (ID: {full_note.id})")
                        return full_note
                    else:
                        # Si on ne peut pas récupérer la note, retourner un Document basique
                        return self._to_document(note_data, content=content)
                else:
                    self._handle_error(response, f"create_note: title='{title}'")
                    return None
                    
        except httpx.TimeoutException:
            logger.error(f"[TriliumNext] Timeout lors de la création de la note: {title}")
            raise ConnectionError("Timeout: la requête a pris trop de temps")
        except httpx.RequestError as e:
            logger.error(f"[TriliumNext] Erreur de requête: {e}")
            raise ConnectionError(f"Erreur de connexion: {e}")
        except Exception as e:
            logger.error(f"[TriliumNext] Erreur inattendue: {e}")
            raise
    
    def health_check(self) -> bool:
        """
        Vérifier que la connexion à TriliumNext fonctionne.
        
        Returns:
            bool: True si la connexion est OK, False sinon.
        """
        import httpx
        
        try:
            url = self._build_url("/etapi/app-info")
            headers = self._get_headers()
            
            with httpx.Client(timeout=5.0) as client:
                response = client.get(url, headers=headers)
                
                if response.status_code == 200:
                    logger.debug("[TriliumNext] Health check OK")
                    return True
                else:
                    logger.warning(
                        f"[TriliumNext] Health check échoué: {response.status_code}"
                    )
                    return False
                    
        except httpx.RequestError as e:
            logger.error(f"[TriliumNext] Health check échoué: {e}")
            return False
        except Exception as e:
            logger.error(f"[TriliumNext] Health check erreur: {e}")
            return False
