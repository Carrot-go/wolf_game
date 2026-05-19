import { useEffect, useRef, useCallback } from 'react';
import type { GameEvent } from './types';

export function useWebSocket(onEvent: (event: GameEvent) => void) {
  const wsRef = useRef<WebSocket | null>(null);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  const connect = useCallback(() => {
    const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = new WebSocket(`${protocol}://${location.host}/ws`);

    ws.onopen = () => console.log('[WS] connected');
    ws.onclose = () => console.log('[WS] disconnected');
    ws.onerror = (e) => console.error('[WS] error', e);

    ws.onmessage = (msg) => {
      try {
        const event: GameEvent = JSON.parse(msg.data);
        onEventRef.current(event);
      } catch (e) {
        console.error('[WS] parse error', e);
      }
    };

    wsRef.current = ws;
    return ws;
  }, []);

  const disconnect = useCallback(() => {
    wsRef.current?.close();
    wsRef.current = null;
  }, []);

  const startGame = useCallback((mode: 'rule' | 'llm') => {
    const ws = wsRef.current || connect();
    const send = () => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ action: 'start_game', mode }));
      } else {
        ws.addEventListener('open', () => {
          ws.send(JSON.stringify({ action: 'start_game', mode }));
        }, { once: true });
      }
    };
    if (ws.readyState === WebSocket.OPEN) {
      send();
    } else if (ws.readyState === WebSocket.CONNECTING) {
      ws.addEventListener('open', send, { once: true });
    } else {
      // Need to reconnect first
      const newWs = connect();
      newWs.addEventListener('open', () => {
        newWs.send(JSON.stringify({ action: 'start_game', mode }));
      }, { once: true });
    }
  }, [connect]);

  useEffect(() => {
    const ws = connect();
    return () => ws.close();
  }, [connect]);

  return { startGame, disconnect };
}
