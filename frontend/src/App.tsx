import { useState, useCallback, useRef, useEffect } from 'react';
import { GameBoard } from './components/GameBoard';
import { StartScreen } from './components/StartScreen';
import type { GameEvent, GameState } from './types';

const ROLE_DISPLAY: Record<string, string> = {
  werewolf: '狼人', villager: '村民', seer: '预言家',
  witch: '女巫', hunter: '猎人', guard: '守卫',
};

const ROLE_ICON: Record<string, string> = {
  werewolf: '🐺', villager: '👤', seer: '🔮',
  witch: '🧪', hunter: '🏹', guard: '🛡️',
};

const PHASE_LABELS: Record<string, string> = {
  NIGHT_GUARD: '守卫守人', NIGHT_WEREWOLF: '狼人行动',
  NIGHT_WITCH: '女巫行动', NIGHT_SEER: '预言家查验',
  DAY_ANNOUNCE: '白天公告', DAY_SPEECH: '发言阶段',
  DAY_VOTE: '投票阶段', DAY_RESULT: '放逐结果', GAME_OVER: '游戏结束',
};

type Speed = 'fast' | 'normal' | 'slow' | 'step';

function initialState(): GameState {
  return {
    players: {}, round: 0, phase: '', winner: null, rounds: 0,
    events: [], speeches: [], votes: [], deathsThisRound: [],
    nightPhase: '', mode: 'rule', lastThought: null,
  };
}

export default function App() {
  const [game, setGame] = useState<GameState>(initialState);
  const [connected, setConnected] = useState(false);
  const [playerStates, setPlayerStates] = useState<Record<string, any>>({});
  const [speed, setSpeed] = useState<Speed>('normal');

  const handleEvent = useCallback((event: GameEvent) => {
    switch (event.type) {
      case 'game_start': {
        const raw = event.extra?.players || {};
        const players: Record<string, any> = {};
        for (const [pid, role] of Object.entries(raw)) {
          players[pid] = { role: role as string, alive: true };
        }
        setGame({ ...initialState(), players, round: 0 });
        setPlayerStates({});
        setConnected(true);
        break;
      }
      case 'round_start':
        setGame(g => ({ ...g, round: event.round, speeches: [], votes: [], deathsThisRound: [], phase: '' }));
        setPlayerStates({});
        break;

      case 'internal_thought':
        if (event.actor && event.content) {
          setPlayerStates((s: any) => ({
            ...s,
            [event.actor!]: { ...(s[event.actor!] || { thought: '', speech: '', vote: null }), thought: event.content },
          }));
          setGame(g => ({ ...g, lastThought: { player_id: event.actor!, content: event.content } }));
        }
        break;

      case 'night_action':
        setGame(g => ({ ...g, nightPhase: event.phase || g.nightPhase, lastThought: null }));
        break;

      case 'announcement':
        setGame(g => ({ ...g, phase: 'DAY_ANNOUNCE' }));
        break;

      case 'speech':
        if (event.actor) {
          setPlayerStates((s: any) => ({
            ...s,
            [event.actor!]: { ...(s[event.actor!] || { thought: '', speech: '', vote: null }), speech: event.content },
          }));
        }
        setGame(g => ({
          ...g, phase: 'DAY_SPEECH',
          speeches: [...g.speeches, { player_id: event.actor || '', content: event.content }],
        }));
        break;

      case 'vote':
        if (event.actor) {
          setPlayerStates((s: any) => ({
            ...s,
            [event.actor!]: { ...(s[event.actor!] || { thought: '', speech: '', vote: null }), vote: event.target },
          }));
        }
        setGame(g => ({
          ...g, phase: 'DAY_VOTE',
          votes: [...g.votes, { voter: event.actor || '', target: event.target }],
        }));
        break;

      case 'elimination':
      case 'player_death':
        if (event.target) {
          setGame(g => {
            if (!g.players[event.target!]) return g;
            return {
              ...g,
              players: { ...g.players, [event.target!]: { ...g.players[event.target!], alive: false } },
              deathsThisRound: [...g.deathsThisRound, event.target!],
            };
          });
        }
        break;

      case 'game_end': {
        const raw = event.extra?.players || {};
        const finalPlayers: Record<string, any> = {};
        for (const [pid, info] of Object.entries(raw)) {
          finalPlayers[pid] = { role: (info as any).role || '', alive: (info as any).alive };
        }
        setGame(g => ({
          ...g,
          winner: event.extra?.winner || null,
          rounds: event.extra?.rounds || g.round,
          players: finalPlayers,
          phase: 'GAME_OVER',
        }));
        break;
      }
    }
  }, []);

  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = new WebSocket(`${protocol}://${location.host}/ws`);
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (msg) => {
      try { handleEvent(JSON.parse(msg.data)); } catch (e) {}
    };
    wsRef.current = ws;
    return () => ws.close();
  }, [handleEvent]);

  const sendMsg = (data: object) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(data));
    }
  };

  const handleStartGame = (mode: 'rule' | 'llm', spd: Speed) => {
    setGame({ ...initialState(), mode });
    setPlayerStates({});
    setSpeed(spd);
    sendMsg({ action: 'start_game', mode, speed: spd });
  };

  const handleNextStep = () => {
    sendMsg({ action: 'next' });
  };

  const handleChangeSpeed = (newSpeed: Speed) => {
    setSpeed(newSpeed);
    sendMsg({ action: 'set_speed', speed: newSpeed });
  };

  const handleCloseGame = () => {
    setGame(initialState());
    setPlayerStates({});
    sendMsg({ action: 'stop_game' });
  };

  const isPlaying = Object.keys(game.players).length > 0 && game.winner === null;
  const isOver = game.winner !== null;

  return (
    <div className="app">
      <header className="app-header">
        <h1>🐺 狼人杀</h1>
        <span className="connection-status">{connected ? '🟢 已连接' : '🔴 未连接'}</span>
      </header>

      {!isPlaying && !isOver && <StartScreen onStart={handleStartGame} />}

      {(isPlaying || isOver) && (
        <GameBoard
          game={game}
          playerStates={playerStates}
          speed={speed}
          phaseLabels={PHASE_LABELS}
          roleDisplay={ROLE_DISPLAY}
          roleIcon={ROLE_ICON}
          onPlayAgain={handleStartGame}
          onClose={handleCloseGame}
          onNextStep={handleNextStep}
          onChangeSpeed={handleChangeSpeed}
        />
      )}
    </div>
  );
}
