interface Props {
  playerId: string;
  role: string;
  alive: boolean;
  isSpeaking: boolean;
  showRole: boolean;
  roleDisplay: Record<string, string>;
  roleIcon: Record<string, string>;
}

export function PlayerSeat({ playerId, role, alive, isSpeaking, showRole, roleDisplay, roleIcon }: Props) {
  const icon = roleIcon[role] || '❓';
  const name = roleDisplay[role] || '???';

  return (
    <div className={`player-seat ${!alive ? 'dead' : ''} ${isSpeaking ? 'speaking' : ''}`}>
      <div className="seat-avatar">
        <span className="seat-icon">{showRole || !alive ? icon : '❓'}</span>
        {!alive && <span className="dead-overlay">✕</span>}
      </div>
      <div className="seat-info">
        <div className="seat-name">{playerId}</div>
        <div className="seat-role">
          {(showRole || !alive) ? name : '???'}
        </div>
      </div>
    </div>
  );
}
