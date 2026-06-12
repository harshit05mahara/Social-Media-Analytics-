import os, random, argparse, yaml, datetime as dt
import psycopg2
from faker import Faker
from nltk.sentiment import SentimentIntensityAnalyzer
import nltk
nltk.download('vader_lexicon')

DB_URL = os.environ["DATABASE_URL"]

HASHTAGS = ["#AI", "#Tech", "#News", "#Music", "#Sports", "#Gaming", "#Crypto", "#Health", "#Travel", "#Movies"]

# --- NEW: Word lists to make sentiment more interesting ---
POSITIVE_WORDS = ["love", "amazing", "beautiful", "wonderful", "excellent", "great", "best", "fantastic"]
NEGATIVE_WORDS = ["hate", "terrible", "awful", "worst", "disaster", "horrible", "bad", "angry"]

def db():
    return psycopg2.connect(DB_URL)

def upsert_user(cur, username, location, followers, verified):
    # This now only inserts into the 'users' table (for fake data)
    cur.execute("""
        INSERT INTO users (platform, external_user_id, username, location, followers_count, verified)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (platform, external_user_id) DO UPDATE SET -- This line is now correct
          location=EXCLUDED.location,
          followers_count=EXCLUDED.followers_count,
          verified=EXCLUDED.verified
        RETURNING id
    """, ('sim', username, username, location, followers, verified))
    return cur.fetchone()[0]

def upsert_hashtag(cur, tag):
    cur.execute("INSERT INTO hashtags (tag_text) VALUES (%s) ON CONFLICT (tag_text) DO UPDATE SET tag_text=EXCLUDED.tag_text RETURNING id", (tag,))
    return cur.fetchone()[0]

def insert_post(cur, user_id, ts, content, sentiment, parent_post_id=None):
    cur.execute("""
        INSERT INTO posts (platform, user_id, ts, content, sentiment_score, parent_post_id)
        VALUES ('sim', %s, %s, %s, %s, %s)
        RETURNING id
    """, (user_id, ts, content, sentiment, parent_post_id))
    return cur.fetchone()[0]

def insert_engagement(cur, post_id):
    likes = int(abs(random.gauss(25, 20)))
    shares = int(abs(random.gauss(6, 5)))
    comments = int(abs(random.gauss(4, 3)))
    cur.execute("INSERT INTO engagements (post_id, likes, shares, comments) VALUES (%s, %s, %s, %s) ON CONFLICT (post_id) DO NOTHING", (post_id, likes, shares, comments))

def get_post_author(cur, post_id):
    cur.execute("SELECT user_id FROM posts WHERE id=%s", (post_id,))
    row = cur.fetchone()
    return row[0] if row else None 

def insert_mentions(cur, post_id, mentioned_user_ids, post_author_id):
    if not post_author_id:
        return
    for uid in mentioned_user_ids:
        cur.execute("INSERT INTO mentions (post_id, mentioned_user_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (post_id, uid))
        cur.execute("""
            INSERT INTO user_relationships (source_user_id, target_user_id, relation_type)
            VALUES (%s, %s, 'mentions') ON CONFLICT DO NOTHING
        """, (post_author_id, uid))

def insert_post_hashtags(cur, post_id, tag_ids):
    for tid in tag_ids:
        cur.execute("INSERT INTO post_hashtags (post_id, hashtag_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (post_id, tid))

def simulate(users=200, posts=1500, hours=48):
    fake = Faker()
    sia = SentimentIntensityAnalyzer()
    with db() as conn:
        cur = conn.cursor()
        # Users
        user_ids = []
        for _ in range(users):
            username = fake.user_name()
            uid = upsert_user(cur, username, fake.city(), random.randint(0, 50000), random.random() < 0.1)
            user_ids.append(uid)
        
        # Follows graph
        for _ in range(users*2):
            a, b = random.sample(user_ids, 2)
            cur.execute("""
                INSERT INTO user_relationships (source_user_id, target_user_id, relation_type)
                VALUES (%s, %s, 'follows') ON CONFLICT DO NOTHING
            """, (a,b))
        
        # Hashtags
        tag_ids = {t: upsert_hashtag(cur, t) for t in HASHTAGS}
        
        # Posts
        now = dt.datetime.now(dt.timezone.utc)
        post_ids = []
        for i in range(posts):
            uid = random.choice(user_ids)
            ts = now - dt.timedelta(minutes=random.randint(0, hours*60))
            parent_post_id = random.choice(post_ids) if (i>50 and random.random()<0.2) else None
            content = fake.sentence(nb_words=random.randint(6, 20))
            chosen_tags = random.sample(HASHTAGS, k=random.choices([1,2,3],[0.6,0.3,0.1])[0])
            
            # --- THIS IS THE FIX ---
            # If the post is about #AI, make the sentiment non-neutral
            if "#AI" in chosen_tags:
                if random.random() < 0.5:
                    content += f" I {random.choice(POSITIVE_WORDS)} #AI!"
                else:
                    content += f" I {random.choice(NEGATIVE_WORDS)} #AI..."
            # --- END OF FIX ---
            
            if chosen_tags and random.random()<0.8:
                content += " " + " ".join(chosen_tags)
            
            sentiment = sia.polarity_scores(content)["compound"]
            pid = insert_post(cur, uid, ts, content, sentiment, parent_post_id)
            post_ids.append(pid)
            insert_engagement(cur, pid)
            
            if random.random()<0.25:
                mentioned = random.sample([u for u in user_ids if u!=uid], k=random.randint(1,3))
                insert_mentions(cur, pid, mentioned, uid)
            
            insert_post_hashtags(cur, pid, [tag_ids[t] for t in chosen_tags])
        
        conn.commit()
    print(f"Simulated {users} users, {posts} posts across {hours} hours.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--users", type=int, default=200)
    parser.add_argument("--posts", type=int, default=1500)
    parser.add_argument("--window_hours", type=int, default=48)
    args = parser.parse_args()
    
    simulate(args.users, args.posts, args.window_hours)


