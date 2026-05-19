import { useState } from 'react';

type Speed = 'fast' | 'normal' | 'slow' | 'step';

interface Props {
  onStart: (mode: 'rule' | 'llm', speed: Speed) => void;
}

const SPEED_OPTIONS: { key: Speed; label: string; desc: string }[] = [
  { key: 'normal', label: '常速', desc: '每步间隔 1.5 秒' },
  { key: 'fast', label: '快速', desc: '无延迟，立即结束' },
  { key: 'slow', label: '慢速', desc: '每步间隔 3 秒' },
  { key: 'step', label: '逐步', desc: '手动点击"下一步"推进' },
];

export function StartScreen({ onStart }: Props) {
  const [speed, setSpeed] = useState<Speed>('normal');

  return (
    <div className="start-screen">
      <div className="start-card">
        <h2>选择对战模式</h2>
        <p className="start-desc">9人标准局：3狼人 · 1预言家 · 1女巫 · 1猎人 · 1守卫 · 2村民</p>

        <div className="start-buttons">
          <button className="btn btn-rule" onClick={() => onStart('rule', speed)}>
            <span className="btn-icon">🤖</span>
            <span className="btn-label">
              <strong>规则模式</strong>
              <small>AI 基于策略模板行动</small>
            </span>
          </button>
          <button className="btn btn-llm" onClick={() => onStart('llm', speed)}>
            <span className="btn-icon">🧠</span>
            <span className="btn-label">
              <strong>LLM 模式</strong>
              <small>AI 由大模型驱动发言与投票</small>
            </span>
          </button>
        </div>

        <div className="speed-selector">
          <div className="speed-label">播放速度</div>
          <div className="speed-options">
            {SPEED_OPTIONS.map(opt => (
              <button
                key={opt.key}
                className={`speed-btn ${speed === opt.key ? 'active' : ''}`}
                onClick={() => setSpeed(opt.key)}
                title={opt.desc}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
