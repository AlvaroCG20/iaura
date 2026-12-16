// Producción: el sitio y la API viven en el mismo dominio (Caddy envía /api/* al backend), por eso la dirección es relativa.
export const environment = {
  apiUrl: '/api/v1',
};
