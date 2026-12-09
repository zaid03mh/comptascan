// Développement (ng serve sur :4200) : l'API passe par Traefik (docker compose, port 80).
export const environment = {
  production: false,
  apiUrl: 'http://localhost',
  wsUrl: 'ws://localhost/ws'
};
