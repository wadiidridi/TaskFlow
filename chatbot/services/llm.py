"""Client du modèle NVIDIA Nemotron (API compatible OpenAI).

- Requête envoyée depuis le backend Django uniquement (la clé API ne quitte
  jamais le serveur, elle n'est jamais exposée au JavaScript du navigateur).
- Aucune dépendance externe : `urllib` de la bibliothèque standard.
- Erreurs typées : configuration manquante, timeout, rate limit, clé
  invalide, modèle inconnu, réponse invalide.
"""

import json
import urllib.error
import urllib.request

from django.conf import settings


class AIConfigError(Exception):
    """Configuration manquante ou invalide (clé, modèle, endpoint)."""


class AIRequestError(Exception):
    """Échec de l'appel au fournisseur IA (réseau, HTTP, réponse invalide)."""


def is_configured():
    """Vrai si la clé API et le modèle sont renseignés."""
    return bool(settings.AI_API_KEY and settings.AI_MODEL)


def missing_settings():
    """Liste des variables d'environnement manquantes (pour le message d'erreur)."""
    missing = []
    if not settings.AI_API_KEY:
        missing.append("NVIDIA_API_KEY")
    if not settings.AI_MODEL:
        missing.append("NVIDIA_MODEL")
    return missing


def ask_nemotron(messages, temperature=0.2, max_tokens=None):
    """Interroge NVIDIA Nemotron et renvoie le texte de la réponse.

    ``messages`` : liste de dicts [{"role": ..., "content": ...}].
    Lève ``AIConfigError`` ou ``AIRequestError``.
    """
    if not is_configured():
        missing = ", ".join(missing_settings())
        raise AIConfigError(
            "L'assistant IA n'est pas configuré. Ajoutez ces variables dans "
            f"le fichier .env puis redémarrez le serveur : {missing}."
        )

    endpoint = settings.AI_API_BASE.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.AI_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens or settings.AI_MAX_TOKENS,
        "stream": False,
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.AI_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=settings.AI_TIMEOUT) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        raise AIRequestError(_http_error_message(exc)) from exc
    except urllib.error.URLError as exc:
        raise AIRequestError(
            "Impossible de joindre le service IA NVIDIA "
            f"({settings.AI_API_BASE}). Vérifiez votre connexion internet. "
            f"Détail : {exc.reason}"
        ) from exc
    except TimeoutError as exc:
        raise AIRequestError(
            f"Le service IA n'a pas répondu en moins de {settings.AI_TIMEOUT} s. "
            "Réessayez."
        ) from exc
    except OSError as exc:
        raise AIRequestError(
            f"Erreur réseau lors de l'appel au service IA : {exc}"
        ) from exc

    return _extract_content(raw)


def _http_error_message(exc):
    """Message utilisateur lisible selon le code HTTP retourné par NVIDIA."""
    code = exc.code
    if code == 401:
        return (
            "Clé API NVIDIA refusée (401). Vérifiez NVIDIA_API_KEY dans .env."
        )
    if code == 403:
        return (
            "Accès refusé par NVIDIA (403). Vérifiez les droits de votre clé "
            "API sur build.nvidia.com."
        )
    if code == 404:
        return (
            "Modèle introuvable (404). Vérifiez la valeur de NVIDIA_MODEL "
            "dans .env : ce modèle n'existe pas ou n'est pas disponible "
            "pour votre clé."
        )
    if code == 429:
        return (
            "Limite de requêtes atteinte (429). Patientez quelques instants "
            "avant de réessayer."
        )
    if code >= 500:
        return (
            f"Le service IA NVIDIA rencontre une erreur serveur ({code}). "
            "Réessayez plus tard."
        )
    return f"Le service IA a répondu avec l'erreur HTTP {code}. Réessayez."


def _extract_content(raw):
    """Extrait le texte de la réponse, en validant la structure JSON."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIRequestError(
            "Réponse illisible du service IA (JSON invalide). Réessayez."
        ) from exc

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIRequestError(
            "Le service IA a renvoyé une réponse inattendue. Réessayez."
        ) from exc

    if not isinstance(content, str) or not content.strip():
        raise AIRequestError(
            "Le service IA a renvoyé une réponse vide. Reformulez votre "
            "question."
        )
    return content.strip()
