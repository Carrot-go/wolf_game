import { PhaseBar } from './PhaseBar';
import { GameOver } from './GameOver';
import type { GameState, PerPlayerState } from '../types';

type Speed = 'fast' | 'normal' | 'slow' | 'step';

interface Props {
  game: GameState;
  playerStates: Record<string, PerPlayerState>;
  speed: Speed;
  phaseLabels: Record<string, string>;
  roleDisplay: Record<string, string>;
  roleIcon: Record<string, string>;
  onPlayAgain: (mode: 'rule' | 'llm', speed: Speed) => void;
  onClose: () => void;
  onNextStep: () => void;
  onChangeSpeed: (speed: Speed) => void;
}

export function GameBoard({ game, playerStates, speed, phaseLabels, roleDisplay, roleIcon, onPlayAgain, onClose, onNextStep, onChangeSpeed }: Props) {
  const playerIds = Object.keys(game.players);
  const isOver = game.winner !== null;
  const phaseLabel = phaseLabels[game.phase] || game.phase || '等待中...';

  return (
    <div className="game-board-v">
      <PhaseBar round={game.round} phase={game.phase} phaseLabel={phaseLabel} mode={game.mode} speed={speed} onNextStep={onNextStep} onChangeSpeed={onChangeSpeed} />

      {/* Announcement banner */}
      {game.deathsThisRound.length > 0 && (
        <div className="announce-banner death-banner">
          死亡: {game.deathsThisRound.map(pid => <span key={pid} className="tag-death">{pid}</span>)}
        </div>
      )}
      {game.deathsThisRound.length === 0 && game.round > 0 && game.phase === 'DAY_ANNOUNCE' && (
        <div className="announce-banner safe-banner">平安夜 — 无人死亡</div>
      )}

      {/* Player list */}
      <div className="player-list">
        {playerIds.map(pid => {
          const player = game.players[pid];
          const ps = playerStates[pid] || { thought: '', speech: '', vote: null };
          const alive = (player as any).alive !== false;
          const icon = roleIcon[player.role] || '❓';
          const roleName = roleDisplay[player.role] || '???';
          const isNight = game.phase?.startsWith('NIGHT') || game.nightPhase?.startsWith('NIGHT');

          return (
            <div key={pid} className={`player-row ${!alive ? 'row-dead' : ''}`}>
              <div className="row-avatar-col">
                <div className={`row-avatar ${!alive ? 'avatar-dead' : ''}`}>
                  <span className="avatar-icon">{icon}</span>
                  {!alive && <span className="avatar-x">✕</span>}
                </div>
                <div className="row-name">{pid}</div>
                <div className="row-role">{roleName}</div>
                <div className={`row-status ${alive ? 'status-alive' : 'status-dead'}`}>
                  {alive ? '● 存活' : '✕ 死亡'}
                </div>
              </div>

              <div className="row-content">
                {ps.thought && (
                  <div className="content-bubble thought-bubble">
                    <div className="bubble-label">💭 内心想法</div>
                    <p>{ps.thought}</p>
                  </div>
                )}
                {ps.speech && (
                  <div className="content-bubble speech-bubble">
                    <div className="bubble-label">🗣️ 发言</div>
                    <p>{ps.speech}</p>
                  </div>
                )}
                {ps.vote !== null && ps.vote !== undefined && (
                  <div className="content-vote">
                    🗳️ 投票给了 <strong>{ps.vote || '弃权'}</strong>
                  </div>
                )}
                {!ps.thought && !ps.speech && (ps.vote === null || ps.vote === undefined) && (
                  <div className="content-empty">
                    {isNight ? '🌙 夜晚行动中...' : alive ? '等待发言/投票...' : ''}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom event log */}
      <div className="event-log">
        {game.events.slice(-8).map((evt, i) => (
          <span key={i} className="event-item">{evt.content}</span>
        ))}
      </div>

      {isOver && (
        <GameOver
          winner={game.winner!}
          rounds={game.rounds}
          players={game.players}
          roleDisplay={roleDisplay}
          roleIcon={roleIcon}
          onPlayAgain={() => onPlayAgain(game.mode, speed)}
          onClose={onClose}
        />
      )}
    </div>
  );
}
