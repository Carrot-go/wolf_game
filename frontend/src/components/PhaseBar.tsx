type Speed = 'fast' | 'normal' | 'slow' | 'step';

interface Props {
  round: number;
  phase: string;
  phaseLabel: string;
  mode: string;
  speed: Speed;
  onNextStep: () => void;
  onChangeSpeed: (speed: Speed) => void;
}

const SPEED_LABELS: Record<Speed, string> = {
  fast: '快速',
  normal: '常速',
  slow: '慢速',
  step: '逐步',
};

export function PhaseBar({ round, phase, phaseLabel, mode, speed, onNextStep, onChangeSpeed }: Props) {
  const isNight = phase.startsWith('NIGHT') || phaseLabel.includes('狼人') || phaseLabel.includes('守卫') || phaseLabel.includes('女巫') || phaseLabel.includes('预言家');

  const cycleSpeed = () => {
    const speeds: Speed[] = ['fast', 'normal', 'slow', 'step'];
    const idx = speeds.indexOf(speed);
    onChangeSpeed(speeds[(idx + 1) % speeds.length]);
  };

  return (
    <div className={`phase-bar ${isNight ? 'night' : 'day'}`}>
      <div className="phase-left">
        <span className="phase-round">第 {round} 轮</span>
        <span className="phase-label">{phaseLabel}</span>
      </div>
      <div className="phase-right">
        <button className="speed-toggle" onClick={cycleSpeed} title="切换播放速度">
          {SPEED_LABELS[speed]}
        </button>
        {speed === 'step' && (
          <button className="next-step-btn" onClick={onNextStep}>
            下一步 ▶
          </button>
        )}
        <span className="phase-mode">{mode === 'llm' ? '🧠 LLM' : '🤖 规则'}</span>
      </div>
    </div>
  );
}
