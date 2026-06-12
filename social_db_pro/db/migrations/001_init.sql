

CREATE TABLE dashboard_users (
  id BIGSERIAL PRIMARY KEY,
  username TEXT NOT NULL UNIQUE,
  email TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL, 
  is_approved BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT now()
);



CREATE TABLE users (
  id BIGSERIAL PRIMARY KEY,
  platform TEXT NOT NULL DEFAULT 'sim',
  external_user_id TEXT,
  username TEXT NOT NULL,
  location TEXT,
  followers_count INT DEFAULT 0,
  verified BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT now(),
  UNIQUE(platform, external_user_id)
);

CREATE TABLE posts (
  id BIGSERIAL PRIMARY KEY,
  platform TEXT NOT NULL DEFAULT 'sim',
  external_post_id TEXT,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  parent_post_id BIGINT REFERENCES posts(id) ON DELETE SET NULL,
  ts TIMESTAMPTZ NOT NULL,
  content TEXT,
  sentiment_score NUMERIC(5,4),
  language TEXT,
  UNIQUE(platform, external_post_id)
);
CREATE INDEX idx_posts_ts ON posts(ts);
CREATE INDEX idx_posts_user ON posts(user_id);

CREATE TABLE engagements (
  id BIGSERIAL PRIMARY KEY,
  post_id BIGINT UNIQUE NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  likes INT DEFAULT 0,
  shares INT DEFAULT 0,
  comments INT DEFAULT 0
);

CREATE TABLE hashtags (
  id BIGSERIAL PRIMARY KEY,
  tag_text TEXT NOT NULL UNIQUE,
  category TEXT
);

CREATE TABLE post_hashtags (
  post_id BIGINT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  hashtag_id BIGINT NOT NULL REFERENCES hashtags(id) ON DELETE CASCADE,
  PRIMARY KEY (post_id, hashtag_id)
);

DO $$ BEGIN
  CREATE TYPE relation_enum AS ENUM('follows','mentions','replies');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE user_relationships (
  source_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  target_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  relation_type relation_enum NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (source_user_id, target_user_id, relation_type)
);

CREATE TABLE mentions (
  post_id BIGINT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  mentioned_user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  PRIMARY KEY (post_id, mentioned_user_id)
);



CREATE TABLE communities (
  id BIGSERIAL PRIMARY KEY,
  run_id UUID NOT NULL,
  algorithm TEXT NOT NULL,
  window_start TIMESTAMPTZ NOT NULL,
  window_end TIMESTAMPTZ NOT NULL,
  label INT NOT NULL,
  size INT NOT NULL
);

CREATE TABLE community_members (
  community_id BIGINT NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  PRIMARY KEY (community_id, user_id)
);

CREATE TABLE influencer_scores (
  id BIGSERIAL PRIMARY KEY,
  run_id UUID NOT NULL,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  window_start TIMESTAMPTZ NOT NULL,
  window_end TIMESTAMPTZ NOT NULL,
  degree_centrality DOUBLE PRECISION,
  betweenness_centrality DOUBLE PRECISION,
  eigenvector_centrality DOUBLE PRECISION,
  pagerank DOUBLE PRECISION,
  UNIQUE(run_id, user_id)
);

CREATE TABLE hashtag_pairs (
  id BIGSERIAL PRIMARY KEY,
  run_id UUID NOT NULL,
  window_start TIMESTAMPTZ NOT NULL,
  window_end TIMESTAMPTZ NOT NULL,
  hashtag1 BIGINT NOT NULL REFERENCES hashtags(id),
  hashtag2 BIGINT NOT NULL REFERENCES hashtags(id),
  weight INT NOT NULL,
  UNIQUE (run_id, hashtag1, hashtag2)
);

CREATE TABLE network_stats (
  id BIGSERIAL PRIMARY KEY,
  run_id UUID NOT NULL,
  window_start TIMESTAMPTZ NOT NULL,
  window_end TIMESTAMPTZ NOT NULL,
  num_nodes INT,
  num_edges INT,
  density DOUBLE PRECISION,
  avg_clustering DOUBLE PRECISION,
  UNIQUE(run_id)
);

CREATE TABLE cascades (
  id BIGSERIAL PRIMARY KEY,
  run_id UUID NOT NULL,
  window_start TIMESTAMPTZ NOT NULL,
  window_end TIMESTAMPTZ NOT NULL,
  root_post_id BIGINT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  size INT,
  depth INT,
  UNIQUE(run_id, root_post_id)
);

