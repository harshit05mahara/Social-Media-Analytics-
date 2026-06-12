import os
from contextlib import contextmanager
from datetime import timedelta
import psycopg2
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# --- Database Connection Setup ---
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@db:5432/snm")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@contextmanager
def get_db():
    """Provides a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- =================================================================
# --- AUTHENTICATION QUERIES (for REAL users)
# --- =================================================================

def create_user(username: str, email: str, password: str):
    """
    Creates a new, unapproved user in the 'dashboard_users' table.
    """
    query = text("""
        INSERT INTO dashboard_users (username, email, password, is_approved)
        VALUES (:username, :email, :password, FALSE)
        RETURNING id, username, email, is_approved;
    """)
    with get_db() as db:
        try:
            result = db.execute(query, {"username": username, "email": email, "password": password})
            db.commit()
            return result.mappings().first()
        except Exception as e:
            db.rollback()
            print(f"Error creating user: {e}")
            return None 

def get_user_by_username(username: str):
    """
    Fetches a single user from 'dashboard_users' by their username.
    """
    query = text("SELECT * FROM dashboard_users WHERE username = :username")
    with get_db() as db:
        try:
            result = db.execute(query, {"username": username})
            return result.mappings().first() # Returns the user row or None
        except Exception as e:
            print(f"Error fetching user by username: {e}")
            return None

# --- =================================================================
# --- ANALYTICS QUERIES (for FAKE simulation data)
# --- =================================================================

def top_influencers(hours: int = 24, limit: int = 10):
    """Fetches top influencers from the 'influencer_scores' table."""
    query = text("""
        SELECT i.user_id, u.username, i.pagerank
        FROM influencer_scores i
        JOIN users u ON i.user_id = u.id -- Joins with the FAKE users table
        WHERE i.window_end = (SELECT MAX(window_end) FROM influencer_scores)
        ORDER BY i.pagerank DESC
        LIMIT :limit
    """)
    with get_db() as db:
        try:
            result = db.execute(query, {"limit": limit})
            return result.mappings().all()
        except Exception as e:
            print(f"Error fetching top influencers: {e}")
            return []


def communities_for_hashtag(tag: str, hours: int = 24):
    """Placeholder: Fetches communities related to a hashtag."""
    print(f"Fetching communities for tag '{tag}' in last {hours} hours (Placeholder)")
    return [{"community_id": 1, "size": 10}, {"community_id": 2, "size": 5}]

def sentiment_trend(tag: str, hours: int = 48, bucket_minutes: int = 60):
    """Calculates sentiment trend for a hashtag over time from the 'posts' table."""
    interval_str = f"{hours} hours"
    bucket_interval_str = f"{bucket_minutes} minutes"

    # --- THIS IS THE FIX ---
    # The time window (w) is now based on the MAX(ts) from posts, not now().
    query = text("""
        WITH w AS (
            SELECT
                (MAX(ts) - INTERVAL :hours_interval) AS start_ts,
                MAX(ts) AS end_ts
            FROM posts -- Reads from FAKE posts
        ),
        tag AS (
            SELECT id FROM hashtags WHERE tag_text = :tag
        ),
        series AS (
            SELECT generate_series(
                date_trunc('minute', (SELECT start_ts FROM w)),
                date_trunc('minute', (SELECT end_ts FROM w)),
                INTERVAL :bucket_interval
            ) AS bucket
        )
        SELECT
            s.bucket::timestamp AT TIME ZONE 'UTC' as bucket,
            -- Only average sentiment if the tag matches
            COALESCE(AVG(CASE WHEN t.id IS NOT NULL THEN p.sentiment_score ELSE NULL END)::float, 0) AS avg_sentiment,
            -- Only count distinct posts if the tag matches
            COUNT(DISTINCT CASE WHEN t.id IS NOT NULL THEN p.id ELSE NULL END) AS n
        FROM series s
        LEFT JOIN posts p -- Reads from FAKE posts
            ON p.ts >= s.bucket
            AND p.ts < s.bucket + INTERVAL :bucket_interval
        LEFT JOIN post_hashtags ph ON ph.post_id = p.id
        LEFT JOIN tag t ON t.id = ph.hashtag_id -- tag t is *only* the specific tag
        GROUP BY s.bucket
        ORDER BY s.bucket;
    """)
    with get_db() as db:
        try:
            result = db.execute(query, {
                "hours_interval": interval_str,
                "tag": tag,
                "bucket_interval": bucket_interval_str
            })
            trend_data = [{"bucket": row.bucket.isoformat() if row.bucket else None, "avg_sentiment": row.avg_sentiment, "n": row.n}
                          for row in result.mappings().all()]
            return [{"tag": tag, "points": trend_data}]
        except Exception as e:
            print(f"Error fetching sentiment trend for '{tag}': {e}")
            return [{"tag": tag, "points": []}]


def hashtag_pairs(hours: int = 24, limit: int = 25):
    """Finds frequently co-occurring hashtag pairs from the 'hashtag_pairs' table."""
    query = text("""
        SELECT t1.tag_text AS tag1, t2.tag_text AS tag2, hp.weight
        FROM hashtag_pairs hp
        JOIN hashtags t1 ON hp.hashtag1 = t1.id
        JOIN hashtags t2 ON hp.hashtag2 = t2.id
        WHERE hp.window_end = (SELECT MAX(window_end) FROM hashtag_pairs)
        ORDER BY hp.weight DESC
        LIMIT :limit;
    """)
    with get_db() as db:
        try:
            result = db.execute(query, {"limit": limit})
            return result.mappings().all()
        except Exception as e:
            print(f"Error fetching hashtag pairs: {e}")
            return []


def network_stats(hours: int = 24):
    """Calculates basic network statistics from the 'network_stats' table."""
    query = text("""
        SELECT num_nodes as nodes, num_edges as edges, density
        FROM network_stats
        ORDER BY window_end DESC
        LIMIT 1;
    """)
    with get_db() as db:
        try:
            result = db.execute(query)
            stats = result.mappings().first()
            if stats:
                return dict(stats)
            else:
                 return {"nodes": 0, "edges": 0, "density": 0.0}
        except Exception as e:
            print(f"Error fetching network stats: {e}")
            return {"nodes": 0, "edges": 0, "density": 0.0}


def graph_users(hours: int = 24, limit: int = 300):
    """Fetches nodes and links for the user graph visualization from FAKE data."""
    
    nodes_query = text("""
        WITH recent_users AS (
            -- Find users active in the window
            SELECT DISTINCT user_id FROM posts -- From FAKE posts
            WHERE ts >= (SELECT MAX(window_end) FROM network_stats) - INTERVAL '72 hours'
            LIMIT :limit
        ),
        latest_pr AS (
            -- Get pagerank from the latest run
            SELECT user_id, pagerank
            FROM influencer_scores
            WHERE window_end = (SELECT MAX(window_end) FROM influencer_scores)
        ),
        latest_comm AS (
            -- Get community from the latest run
            SELECT cm.user_id, cm.community_id, c.label
            FROM community_members cm
            JOIN communities c ON cm.community_id = c.id
            WHERE c.window_end = (SELECT MAX(window_end) FROM communities)
        )
        SELECT
            u.id::text AS id,
            COALESCE(c.label, 0) AS "group",
            lp.pagerank
        FROM users u -- From FAKE users
        JOIN recent_users ru ON u.id = ru.user_id
        LEFT JOIN latest_comm c ON u.id = c.user_id
        LEFT JOIN latest_pr lp ON u.id = lp.user_id;
    """)

    links_query = text("""
        WITH recent_users AS (
            SELECT DISTINCT user_id FROM posts
            WHERE ts >= (SELECT MAX(window_end) FROM network_stats) - INTERVAL '72 hours'
            LIMIT :limit
        )
        SELECT
            ur.source_user_id::text AS source,
            ur.target_user_id::text AS target,
            1 AS value
        FROM user_relationships ur
        JOIN recent_users ru_source ON ur.source_user_id = ru_source.user_id
        JOIN recent_users ru_target ON ur.target_user_id = ru_target.user_id
        WHERE ur.relation_type = 'follows';
    """)
    
    nodes = []
    links = []
    with get_db() as db:
        try:
            # Execute nodes query
            node_result = db.execute(nodes_query, {"limit": limit})
            nodes = [dict(row) for row in node_result.mappings().all()]
            
            # This line is now correct
            link_result = db.execute(links_query, {"limit": limit})
            links = [dict(row) for row in link_result.mappings().all()]
            
            if not nodes:
                 print("Warning: Graph query returned 0 nodes.")
                 
            return {"nodes": nodes, "links": links}
        
        except Exception as e:
            print(f"Error fetching graph data: {e}")
            # Return empty data on error
            return {"nodes": [], "links": []}


