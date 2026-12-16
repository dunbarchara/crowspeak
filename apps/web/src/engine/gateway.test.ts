import { afterEach, describe, expect, it, vi } from 'vitest';
import { type Socket, createGatewayEngine } from './gateway';
import type { ClientEvent } from './types';

function setup() {
  const sockets: (Socket & { sent: string[] })[] = [];
  const engine = createGatewayEngine('ws://test', () => {
    const sent: string[] = [];
    const socket = {
      sent,
      send: (data: string) => void sent.push(data),
      close: () => {},
      onopen: null,
      onmessage: null,
      onclose: null,
    };
    sockets.push(socket);
    return socket;
  });
  const events: ClientEvent[] = [];
  engine.subscribe((e) => events.push(e));
  engine.start();
  const receive = (data: object) =>
    sockets.at(-1)!.onmessage!({ data: JSON.stringify(data) });
  return { engine, sockets, events, receive };
}

afterEach(() => vi.useRealTimers());

describe('gateway engine', () => {
  it('is connected once the session starts, and learns the cast', () => {
    const { engine, events, receive } = setup();
    receive({
      type: 'session_started',
      sessionId: 's',
      learnerId: 'learner',
      npcs: [{ id: 'rosa', name: 'Rosa', role: 'student' }],
    });
    receive({ type: 'something_new' });
    expect(engine.npcs.rosa.name).toBe('Rosa');
    expect(events.map((e) => e.type)).toEqual([
      'connection_changed',
      'session_started',
      'connection_changed',
    ]);
  });

  it('sends to the nearest NPC, or to a whole group', () => {
    const { engine, sockets } = setup();
    engine.sendText(
      { nearestNpcId: 'rosa', groupId: null, npcIds: ['rosa'] },
      'hola',
    );
    engine.sendText(
      { nearestNpcId: 'maria', groupId: 'g', npcIds: ['poncho', 'maria'] },
      'hola',
    );
    expect(sockets[0].sent.map((s) => JSON.parse(s).npcIds)).toEqual([
      ['rosa'],
      ['poncho', 'maria'],
    ]);
  });

  it('reconnects after a drop, but not after stop', () => {
    vi.useFakeTimers();
    const { engine, sockets, events } = setup();
    sockets[0].onclose!();
    expect(events.at(-1)).toEqual({
      type: 'connection_changed',
      status: 'reconnecting',
    });
    vi.advanceTimersByTime(1000);
    expect(sockets).toHaveLength(2);
    engine.stop();
    sockets[1].onclose!();
    vi.advanceTimersByTime(60_000);
    expect(sockets).toHaveLength(2);
  });
});
