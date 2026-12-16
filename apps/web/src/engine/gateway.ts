// The real engine connection: a WebSocket to `apps/api`, which runs crowspeak-engine.
// The server already sends events in the shape of `types.ts`.

import type { EngineClient } from './client';
import type { ClientEvent, EngineEvent, NpcInfo } from './types';

const KNOWN: ReadonlySet<string> = new Set<EngineEvent['type']>([
  'session_started',
  'learner_message',
  'turn_started',
  'turn_skipped',
  'transcript_delta',
  'expression_change',
  'turn_completed',
  'corrections_ready',
  'analyzer_error',
  'engine_error',
]);

const MAX_RETRY_MS = 10_000;

/** The part of `WebSocket` the adapter uses, so tests can pass a fake. */
export interface Socket {
  send(data: string): void;
  close(): void;
  onopen: (() => void) | null;
  onmessage: ((message: { data: unknown }) => void) | null;
  onclose: (() => void) | null;
}

export function createGatewayEngine(
  url: string,
  connect: (url: string) => Socket = (u) =>
    new WebSocket(u) as unknown as Socket,
): EngineClient {
  const listeners = new Set<(event: ClientEvent) => void>();
  const npcs: Record<string, NpcInfo> = {};
  let socket: Socket | null = null;
  let retry: ReturnType<typeof setTimeout> | undefined;
  let attempts = 0;

  const emit = (event: ClientEvent) => {
    for (const listener of [...listeners]) listener(event);
  };

  function receive(data: unknown) {
    let event;
    try {
      event = JSON.parse(String(data));
    } catch {
      return;
    }
    if (!KNOWN.has(event?.type)) return;
    // The session also says who is in it.
    if (event.type === 'session_started') {
      for (const npc of (event.npcs ?? []) as NpcInfo[]) npcs[npc.id] = npc;
      emit({
        type: 'session_started',
        sessionId: event.sessionId,
        learnerId: event.learnerId,
      });
      emit({ type: 'connection_changed', status: 'connected' });
      return;
    }
    emit(event as EngineEvent);
  }

  function open() {
    const next = connect(url);
    socket = next;
    next.onopen = () => {
      attempts = 0;
    };
    next.onmessage = (message) => {
      if (socket === next) receive(message.data);
    };
    next.onclose = () => {
      if (socket !== next) return; // stopped, or already replaced
      emit({
        type: 'connection_changed',
        status: attempts < 3 ? 'reconnecting' : 'offline',
      });
      retry = setTimeout(open, Math.min(1000 * 2 ** attempts++, MAX_RETRY_MS));
    };
  }

  return {
    npcs,
    start() {
      if (socket) return;
      emit({ type: 'connection_changed', status: 'connecting' });
      open();
    },
    stop() {
      clearTimeout(retry);
      const current = socket;
      socket = null;
      current?.close();
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    sendText(target, text) {
      // A group is addressed whole; otherwise the one NPC in front of the learner.
      socket?.send(
        JSON.stringify({
          type: 'send_text',
          groupId: target.groupId,
          npcIds: target.groupId ? target.npcIds : [target.nearestNpcId],
          text,
        }),
      );
    },
  };
}
