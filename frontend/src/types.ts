export interface GameEvent {
  type: string;
  round: number;
  phase: string;
  actor: string | null;
  role: string | null;
  target: string | null;
  content: string;
  extra: Record<string, any>;
}

export interface PlayerInfo {
  role: string;
  alive?: boolean;
}

export interface GameState {
  players: Record<string, PlayerInfo>;
  round: number;
  phase: string;
  winner: string | null;
  rounds: number;
  events: GameEvent[];
  speeches: SpeechEntry[];
  votes: VoteEntry[];
  deathsThisRound: string[];
  nightPhase: string;
  mode: 'rule' | 'llm';
  lastThought: ThoughtEntry | null;
}

export interface SpeechEntry {
  player_id: string;
  content: string;
}

export interface VoteEntry {
  voter: string;
  target: string | null;
}

export interface ThoughtEntry {
  player_id: string;
  content: string;
}

export interface PerPlayerState {
  thought: string;
  speech: string;
  vote: string | null;
}
