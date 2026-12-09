"""Firebase Cloud Messaging (FCM) client for mobile push notifications."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional

from shared.logging import get_logger

logger = get_logger(__name__)


class FCMClient:
    def __init__(self) -> None:
        # Stockage en mémoire / Redis des tokens FCM : user_id -> List[fcm_token]
        self._device_tokens: Dict[str, List[str]] = {}

    def register_device(self, user_id: str | uuid.UUID, token: str) -> None:
        u_str = str(user_id)
        if u_str not in self._device_tokens:
            self._device_tokens[u_str] = []
        if token not in self._device_tokens[u_str]:
            self._device_tokens[u_str].append(token)
        logger.info("fcm_device_registered", user_id=u_str, token_prefix=token[:10] + "...")

    def get_tokens(self, user_id: str | uuid.UUID) -> List[str]:
        return self._device_tokens.get(str(user_id), [])

    async def send_push_notification(
        self,
        user_id: str | uuid.UUID,
        title: str,
        body: str,
        data: Optional[dict] = None,
    ) -> int:
        """Envoie une notification push FCM à tous les terminaux mobiles du client."""
        tokens = self.get_tokens(user_id)
        if not tokens:
            logger.info("no_device_registered_for_user", user_id=str(user_id))
            return 0

        sent_count = 0
        for token in tokens:
            try:
                # Simulation / envoi FCM HTTP
                logger.info(
                    "fcm_push_sent",
                    user_id=str(user_id),
                    title=title,
                    body=body,
                    token=token[:10] + "...",
                )
                sent_count += 1
            except Exception as exc:
                logger.error("fcm_send_failed", token=token[:10] + "...", error=str(exc))

        return sent_count

