"""Protection de /login contre la force brute (essais de mots de passe à la chaîne).

Fenêtre glissante en mémoire (le service tourne en une seule instance) :
- par adresse e-mail : après ``MAX_PAR_EMAIL`` échecs, le compte est bloqué temporairement,
  quel que soit l'appareil de l'attaquant ;
- par adresse IP : après ``MAX_PAR_IP`` échecs, toute tentative depuis cette IP est refusée,
  même en changeant d'e-mail.
Une connexion réussie efface les échecs de l'e-mail. Le blocage expire seul.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, status

FENETRE_SECONDES = 15 * 60
MAX_PAR_EMAIL = 5
MAX_PAR_IP = 20


class LoginThrottle:
    def __init__(self, message: str = "Trop de tentatives de connexion.") -> None:
        self._echecs: dict[str, deque[float]] = defaultdict(deque)
        self.message = message

    def _recents(self, key: str, now: float) -> deque[float]:
        echecs = self._echecs[key]
        while echecs and now - echecs[0] > FENETRE_SECONDES:
            echecs.popleft()
        if not echecs:
            self._echecs.pop(key, None)
        return echecs

    def check(self, email: str, ip: str | None) -> None:
        """Lève 429 si l'e-mail ou l'IP a trop d'échecs récents."""
        now = time.monotonic()
        for key, limite in ((f"email:{email}", MAX_PAR_EMAIL), (f"ip:{ip}", MAX_PAR_IP)):
            if key == "ip:None":
                continue
            echecs = self._recents(key, now)
            if len(echecs) >= limite:
                attente = int(FENETRE_SECONDES - (now - echecs[0])) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"{self.message} Réessayez dans {max(1, attente // 60)} min.",
                    headers={"Retry-After": str(attente)},
                )

    def record_failure(self, email: str, ip: str | None) -> None:
        now = time.monotonic()
        self._echecs[f"email:{email}"].append(now)
        if ip:
            self._echecs[f"ip:{ip}"].append(now)

    def record_success(self, email: str) -> None:
        self._echecs.pop(f"email:{email}", None)

    def reset(self) -> None:
        self._echecs.clear()


login_throttle = LoginThrottle()
# « Mot de passe oublié » : chaque demande compte, pour éviter d'inonder une boîte mail
reset_throttle = LoginThrottle("Trop de demandes de réinitialisation.")
