"""Envoi des e-mails transactionnels (invitation, mot de passe oublié) par SMTP.

- Sans ``SMTP_HOST`` configuré, rien n'est envoyé : on journalise destinataire et sujet,
  jamais le contenu (il contient un lien secret), sauf en développement où le lien est
  affiché pour pouvoir tester.
- Un échec d'envoi est journalisé et n'interrompt pas la requête : l'administrateur peut
  toujours transmettre le lien d'invitation à la main.
"""

from __future__ import annotations

import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings
from shared.logging import get_logger

logger = get_logger(__name__)


def _send_sync(destinataire: str, sujet: str, texte: str) -> None:
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = destinataire
    message["Subject"] = sujet
    message.set_content(texte)

    contexte = ssl.create_default_context()
    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, context=contexte, timeout=15) as smtp:
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD or "")
            smtp.send_message(message)
        return
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
        if settings.SMTP_STARTTLS:
            smtp.starttls(context=contexte)
        if settings.SMTP_USER:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD or "")
        smtp.send_message(message)


async def send_email(destinataire: str, sujet: str, texte: str) -> bool:
    """Renvoie True si l'e-mail est parti, False sinon (jamais d'exception)."""
    if not settings.SMTP_HOST:
        if settings.ENVIRONMENT == "development":
            logger.info("email_dev_not_sent", to=destinataire, subject=sujet, body=texte)
        else:
            logger.warning("email_not_sent_smtp_unconfigured", to=destinataire, subject=sujet)
        return False
    try:
        await asyncio.to_thread(_send_sync, destinataire, sujet, texte)
    except Exception as exc:
        logger.error("email_send_failed", to=destinataire, subject=sujet, error=f"{type(exc).__name__}: {exc}")
        return False
    logger.info("email_sent", to=destinataire, subject=sujet)
    return True


def lien(chemin: str, token: str) -> str:
    return f"{settings.APP_URL.rstrip('/')}/{chemin.lstrip('/')}?token={token}"
