import type { EngineClient } from './client';
import { createGatewayEngine } from './gateway';
import { createMockEngine } from './mock';

/**
 * Where the engine is. `VITE_GATEWAY_URL` wins; `mock` selects the scripted stand-in. Unset,
 * development uses the local API (`apps/api`) and a production build uses the mock, since
 * there is no hosted gateway yet.
 */
const url =
  import.meta.env.VITE_GATEWAY_URL ||
  (import.meta.env.DEV ? 'ws://localhost:8000/ws' : 'mock');

export const engineClient: EngineClient =
  url === 'mock' ? createMockEngine() : createGatewayEngine(url);
