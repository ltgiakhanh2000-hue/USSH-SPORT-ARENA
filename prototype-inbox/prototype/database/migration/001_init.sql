CREATE TABLE IF NOT EXISTS players (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  username VARCHAR(50) UNIQUE NOT NULL,
  selected_uniform VARCHAR(20) NOT NULL DEFAULT 'polo1',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS match_history (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sport VARCHAR(30) NOT NULL,
  court_id VARCHAR(20) NOT NULL,
  score_home INT NOT NULL DEFAULT 0,
  score_away INT NOT NULL DEFAULT 0,
  had_npc_substitution BOOLEAN NOT NULL DEFAULT FALSE,
  ended_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);