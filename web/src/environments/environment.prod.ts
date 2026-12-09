// Production : le front est servi derrière Traefik, sur la même origine que l'API.
// Les services Angular appellent déjà des chemins complets ('/api/...') : pas de préfixe ici.
const wsProtocol = window.location.protocol === 'https:' ? 'wss' : 'ws';

export const environment = {
  production: true,
  apiUrl: '',
  wsUrl: `${wsProtocol}://${window.location.host}/ws`
};
