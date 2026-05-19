import type { PlayerInfo } from '../types';

interface Props {
  winner: string;
  rounds: number;
  players: Record<string, PlayerInfo>;
  roleDisplay: Record<string, string>;
  roleIcon: Record<string, string>;
  onPlayAgain: () => void;
  onClose: () => void;
}

export function GameOver({ winner, rounds, players, roleDisplay, roleIcon, onPlayAgain, onClose }: Props) {
  const winnerLabel = winner === 'werewolf' ? '🐺 狼人阵营' : '🛡️ 村民阵营';

  return (
    <div className="game-over-overlay">
      <div className="game-over-card">
        <button className="close-btn" onClick={onClose}>✕</button>
        <h2>游戏结束</h2>
        <div className="winner-banner">{winnerLabel} 获胜</div>
        <p className="rounds-info">{rounds} 轮结束</p>

        <div className="reveal-grid">
          {Object.entries(players).map(([pid, info]) => {
            const icon = roleIcon[info.role] || '❓';
            const name = roleDisplay[info.role] || info.role;
            const alive = (info as any).alive !== false;
            return (
              <div key={pid} className={`reveal-item ${!alive ? 'dead' : ''}`}>
                <span className="reveal-icon">{icon}</span>
                <span className="reveal-name">{pid}</span>
                <span className="reveal-role">{name}</span>
                <span className="reveal-status">{alive ? '存活' : '死亡'}</span>
              </div>
            );
          })}
        </div>

        <button className="btn btn-play-again" onClick={onPlayAgain}>
          再来一局
        </button>
      </div>
    </div>
  );
}
