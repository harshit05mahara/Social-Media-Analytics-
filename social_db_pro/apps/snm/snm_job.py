import os, uuid, time, datetime as dt
import psycopg2
from psycopg2 import OperationalError
import networkx as nx
import numpy as np
from collections import defaultdict
from psycopg2.extras import register_uuid

DB_URL = os.environ.get("DATABASE_URL")
if not DB_URL:
    raise RuntimeError("DATABASE_URL environment variable is not set")

# --- DB helper with retry ---
def db(max_attempts=20, delay=1.0):
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            conn = psycopg2.connect(DB_URL)
            conn.autocommit = False
            # Ensure UUIDs are handled correctly
            register_uuid()
            return conn
        except Exception as e:
            last_err = e
            print(f"Waiting for database... attempt {attempt}/{max_attempts} ({e})")
            time.sleep(delay)
    raise last_err

# --- Time window ---
def get_window(cur, hours=72): # Defaulting to 72 hours
    # Base the window end on the latest post
    cur.execute("SELECT COALESCE(MAX(ts), now()) FROM posts")
    max_ts_result = cur.fetchone()
    if max_ts_result is None or max_ts_result[0] is None:
        print("Warning: No posts found in DB, using current time for window.")
        max_ts = dt.datetime.now(dt.timezone.utc)
    else:
        max_ts = max_ts_result[0]

    # Ensure max_ts is timezone-aware (assuming UTC from DB)
    if max_ts.tzinfo is None:
         max_ts = max_ts.replace(tzinfo=dt.timezone.utc)

    end = max_ts
    start = end - dt.timedelta(hours=hours)
    print(f"Calculated time window: START={start}, END={end}")
    return start, end

# --- Load data ---
def load_data(cur, start: dt.datetime, end: dt.datetime):
    print(f"Loading data between {start} and {end}...")
    cur.execute("""
      SELECT p.id, p.user_id, p.parent_post_id, p.ts, p.sentiment_score
      FROM posts p
      WHERE p.ts BETWEEN %s AND %s
      ORDER BY p.ts ASC
    """, (start, end))
    posts = cur.fetchall()
    print(f" Found {len(posts)} posts in window.")

    cur.execute("""
      SELECT mr.source_user_id, mr.target_user_id, mr.relation_type
      FROM user_relationships mr
    """)
    # Consider adding filtering WHERE created_at <= end if rels have timestamps?
    rels = cur.fetchall()
    print(f" Found {len(rels)} total user relationships.")

    cur.execute("""
      SELECT m.post_id, m.mentioned_user_id
      FROM mentions m
      JOIN posts p ON p.id = m.post_id
      WHERE p.ts BETWEEN %s AND %s
    """, (start, end))
    mentions = cur.fetchall()
    print(f" Found {len(mentions)} mentions in window.")

    cur.execute("""
      SELECT ph.post_id, h.id, h.tag_text
      FROM post_hashtags ph
      JOIN hashtags h ON h.id = ph.hashtag_id
      JOIN posts p ON p.id = ph.post_id
      WHERE p.ts BETWEEN %s AND %s
    """, (start, end))
    post_tags = cur.fetchall()
    print(f" Found {len(post_tags)} post-hashtag links in window.")

    return posts, rels, mentions, post_tags

# --- Build user interaction graph ---
def build_user_graph(posts, rels, mentions):
    print("Building user graph...")
    G = nx.DiGraph()
    post_author = {} # Map post ID to author ID

    # Collect users who posted in the window
    users_who_posted = set()
    for pid, uid, parent_pid, ts, sent in posts:
        users_who_posted.add(uid)
        post_author[pid] = uid

    print(f" Found {len(users_who_posted)} unique users who posted in window.")

    # Collect all users potentially involved in interactions within the window
    all_users_in_graph = set(users_who_posted) # Start with authors

    follow_rels_in_graph = 0
    for s, t, typ in rels:
        if typ == 'follows':
            # Add both users even if they didn't post, if a follow exists between them
            all_users_in_graph.add(s)
            all_users_in_graph.add(t)
            follow_rels_in_graph += 1

    mention_rels_in_graph = 0
    for pid, mentioned_uid in mentions:
        author = post_author.get(pid) # Author must be from a post IN THE WINDOW
        if author:
             all_users_in_graph.add(author) # Already added if they posted
             all_users_in_graph.add(mentioned_uid) # Add mentioned user
             mention_rels_in_graph += 1

    reply_rels_in_graph = 0
    for pid, uid, parent_pid, ts, sent in posts:
        if parent_pid:
            puid = post_author.get(parent_pid) # Parent post's author
            if puid: # Ensure parent post was also in the loaded 'posts' data
                all_users_in_graph.add(uid) # Already added if they posted
                all_users_in_graph.add(puid)
                reply_rels_in_graph += 1

    print(f" Total potential nodes in graph: {len(all_users_in_graph)}")
    G.add_nodes_from(all_users_in_graph)

    # --- Add Edges ---
    edges_added = {'follows': 0, 'replies': 0, 'mentions': 0}

    # Follow edges
    for s, t, typ in rels:
        if typ == 'follows' and s in G and t in G: # Check if nodes exist
            w = G.get_edge_data(s, t, default={'weight': 0})['weight'] + 1
            G.add_edge(s, t, weight=w)
            edges_added['follows'] += 1

    # Reply edges (child -> parent author)
    for pid, uid, parent_pid, ts, sent in posts:
        if parent_pid:
            puid = post_author.get(parent_pid) # Parent post author needed
            if puid and uid in G and puid in G:
                w = G.get_edge_data(uid, puid, default={'weight': 0})['weight'] + 3
                G.add_edge(uid, puid, weight=w)
                edges_added['replies'] += 1

    # Mention edges (author -> mentioned)
    for pid, mentioned_uid in mentions:
        author = post_author.get(pid) # Author must be from a post in the window
        if author and author != mentioned_uid and author in G and mentioned_uid in G:
            w = G.get_edge_data(author, mentioned_uid, default={'weight': 0})['weight'] + 2
            G.add_edge(author, mentioned_uid, weight=w)
            edges_added['mentions'] += 1

    print(f" Added Edges - Follows: {edges_added['follows']}, Replies: {edges_added['replies']}, Mentions: {edges_added['mentions']}")
    print(f" Built graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges.")
    return G

# --- Pure NumPy PageRank (no SciPy) ---
def pagerank_power(G, alpha=0.85, weight='weight', max_iter=100, tol=1e-6):
    n = G.number_of_nodes()
    if n == 0:
        return {}

    nodelist = list(G)
    index = {n: i for i, n in enumerate(nodelist)}

    out_w = np.zeros(n, dtype=float)
    edges = []
    for u, v, data in G.edges(data=True):
        i = index[u]; j = index[v]
        w = float(data.get(weight, 1.0))
        edges.append((i, j, w))
        out_w[i] += w

    x = np.full(n, 1.0 / n, dtype=float)
    teleport = np.full(n, 1.0 / n, dtype=float)

    for iter_count in range(max_iter):
        y = np.zeros(n, dtype=float)
        for i, j, w in edges:
            if out_w[i] > 0.0:
                y[j] += x[i] * (w / out_w[i])
        y *= alpha
        dangling_mask = (out_w == 0.0)
        dangling_sum = x[dangling_mask].sum()
        y += alpha * dangling_sum * teleport
        personalization_vector_sum = 1.0
        y += (personalization_vector_sum - y.sum()) * teleport

        if np.abs(y - x).sum() < tol:
            x = y
            break
        x = y
    else:
        print(f"PageRank did not converge after {max_iter} iterations.")

    norm_factor = x.sum()
    if norm_factor > 1e-9:
        x /= norm_factor
    else:
        print("Warning: PageRank sum is close to zero, scores might be invalid.")
        x = np.full(n, 1.0 / n, dtype=float)

    return {nodelist[i]: float(x[i]) for i in range(n)}


# --- Centralities & influencers ---
def compute_influencers(G):
    if G.number_of_nodes() == 0:
        print("Graph is empty, cannot compute influencers.")
        return {}
    if G.number_of_edges() == 0:
        print("Graph has nodes but no edges. Centrality scores might be trivial.")
        pr = {n: 1.0 / G.number_of_nodes() for n in G.nodes()}
        return { n: {'degree': 0.0, 'betweenness': 0.0, 'eigenvector': 0.0, 'pagerank': pr.get(n, 0.0)} for n in G.nodes() }

    deg = nx.degree_centrality(G)
    print(f"Calculated Degree Centrality. Max: {max(deg.values()) if deg else 0:.4f}")

    for u, v in G.edges():
        w = G[u][v].get('weight', 1.0)
        G[u][v]['inv_weight'] = 1.0 / max(w, 1e-9)

    try:
        k_sample = min(100, G.number_of_nodes())
        bet = nx.betweenness_centrality(G, weight='inv_weight', normalized=True, k=k_sample)
        print(f"Calculated Betweenness Centrality (sampled k={k_sample}). Max: {max(bet.values()) if bet else 0:.4f}")
    except Exception as e:
        print(f"Could not compute Betweenness Centrality: {e}")
        bet = {n: 0.0 for n in G.nodes()}

    try:
        eig = nx.eigenvector_centrality_numpy(G, weight='weight')
        print(f"Calculated Eigenvector Centrality. Max: {max(eig.values()) if eig else 0:.4f}")
    except Exception as e:
        print(f"Could not compute Eigenvector Centrality: {e}")
        eig = {n: 0.0 for n in G.nodes()}

    pr = pagerank_power(G, weight='weight', alpha=0.85)
    print(f"Calculated PageRank. Max: {max(pr.values()) if pr else 0:.4f}")
    if not pr:
        print("PageRank calculation resulted in empty scores.")
        pr = {n: 0.0 for n in G.nodes()}

    return {
        n: {
            'degree': deg.get(n, 0.0),
            'betweenness': bet.get(n, 0.0),
            'eigenvector': eig.get(n, 0.0),
            'pagerank': pr.get(n, 0.0),
        }
        for n in G.nodes()
    }

# --- Communities ---
def detect_communities(G):
    UG = G.to_undirected()
    if UG.number_of_nodes() == 0:
        return {}
    try:
        print("Detecting communities using greedy modularity...")
        comms_gen = nx.algorithms.community.greedy_modularity_communities(UG, weight='weight')
        comms = list(comms_gen)
        print(f"Detected {len(comms)} communities.")
    except Exception as e:
        print(f"Greedy modularity failed ({e}), falling back to connected components...")
        comms = list(nx.connected_components(UG))
        print(f"Detected {len(comms)} connected components.")

    labels = {}
    for i, comp in enumerate(comms):
        for n in comp:
            labels[n] = i
    return labels

# --- Hashtag co-occurrence ---
def hashtag_cooccurrence(post_tags):
    tags_by_post = defaultdict(list)
    for post_id, hid, tag_text in post_tags:
        tags_by_post[post_id].append((hid, tag_text))

    co_counts = defaultdict(int)
    tag_id_to_text = {hid: tag_text for _, hid, tag_text in post_tags}

    for _, tags in tags_by_post.items():
        unique_tag_texts = sorted(list(set([t[1] for t in tags])))
        for i in range(len(unique_tag_texts)):
            for j in range(i + 1, len(unique_tag_texts)):
                tag1, tag2 = sorted((unique_tag_texts[i], unique_tag_texts[j]))
                co_counts[(tag1, tag2)] += 1
    return co_counts

# --- Cascades / info flow ---
def info_flow(posts):
    by_id = {pid: (uid, parent, ts) for pid, uid, parent, ts, sent in posts}
    roots = {}
    memo = {}

    def find_root(p):
        if p in memo:
            return memo[p]
        if p is None or by_id.get(p, (None, None, None))[1] is None:
            memo[p] = (p, 0)
            return p, 0

        path = [p]
        d = 0
        curr = p
        while True:
            parent_id = by_id.get(curr, (None, None, None))[1]
            if parent_id is None:
                root_id = curr
                depth = d
                break
            if parent_id in memo:
                root_id, parent_depth = memo[parent_id]
                depth = d + 1 + parent_depth
                break
            if parent_id in path:
                print(f"Warning: Cycle detected involving post {parent_id}")
                root_id = p
                depth = d
                break

            path.append(parent_id)
            curr = parent_id
            d += 1
            if d > 1000:
                print(f"Warning: Exceeded max depth searching for root of post {p}")
                root_id = p
                depth = d
                break
        
        for i, node_in_path in enumerate(reversed(path)):
             if node_in_path not in memo:
                 memo[node_in_path] = (root_id, depth - i)

        return root_id, depth

    for pid in by_id.keys():
        root, depth = find_root(pid)
        if root is None:
            root = pid
            depth = 0

        roots.setdefault(root, {'size': 0, 'max_depth': 0})
        roots[root]['size'] += 1
        roots[root]['max_depth'] = max(roots[root]['max_depth'], depth)
    return roots

# --- Write results to DB ---
def write_results(cur, run_id, start, end, G, influencers, communities, co_pairs, cascades):
    global conn
    print("Writing results to database...")

    # Communities
    label_to_members = defaultdict(list)
    for user, label in communities.items():
        label_to_members[label].append(user)

    print(f"Writing {len(label_to_members)} communities...")
    if label_to_members:
        for label, members in label_to_members.items():
            try:
                cur.execute("""
                    INSERT INTO communities (run_id, algorithm, window_start, window_end, label, size)
                    VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                """, (run_id, 'greedy_modularity', start, end, label, len(members)))
                cid = cur.fetchone()[0]
                member_tuples = [(cid, u) for u in members]
                psycopg2.extras.execute_values(cur, """
                    INSERT INTO community_members (community_id, user_id)
                    VALUES %s ON CONFLICT DO NOTHING
                """, member_tuples)
            except Exception as e:
                print(f"Error writing community {label}: {e}")
                if conn: conn.rollback()
                continue
    else:
        print("No communities detected to write.")

    # Influencers
    print(f"Writing {len(influencers)} influencer scores...")
    if influencers:
        influencer_tuples = [
            (run_id, u, start, end,
             sc.get('degree', 0.0), sc.get('betweenness', 0.0),
             sc.get('eigenvector', 0.0), sc.get('pagerank', 0.0))
            for u, sc in influencers.items()
        ]
        try:
            psycopg2.extras.execute_values(cur, """
                INSERT INTO influencer_scores (run_id, user_id, window_start, window_end,
                                                degree_centrality, betweenness_centrality,
                                                eigenvector_centrality, pagerank)
                VALUES %s
                ON CONFLICT (run_id, user_id) DO UPDATE SET
                    degree_centrality = EXCLUDED.degree_centrality,
                    betweenness_centrality = EXCLUDED.betweenness_centrality,
                    eigenvector_centrality = EXCLUDED.eigenvector_centrality,
                    pagerank = EXCLUDED.pagerank
            """, influencer_tuples)
            print(f"Successfully wrote/updated {len(influencer_tuples)} influencer scores.")
        except Exception as e:
             print(f"Error writing influencer scores: {e}")
             if conn: conn.rollback()
    else:
         print("No influencer scores calculated to write.")

    # Hashtag Co-occurrence
    print(f"Writing {len(co_pairs)} hashtag pairs...")
    if co_pairs:
        all_tags = set(t for pair in co_pairs.keys() for t in pair)
        tag_text_to_id = {}
        if all_tags:
            try:
                cur.execute("SELECT tag_text, id FROM hashtags WHERE tag_text = ANY(%s)", (list(all_tags),))
                tag_text_to_id = dict(cur.fetchall())
                print(f"Mapped {len(tag_text_to_id)} tags to IDs.")
            except Exception as e:
                print(f"Error fetching hashtag IDs: {e}")
                if conn: conn.rollback()

        if tag_text_to_id:
            pair_tuples = []
            skipped_pairs = 0
            for (t1, t2), w in co_pairs.items():
                id1 = tag_text_to_id.get(t1)
                id2 = tag_text_to_id.get(t2)
                if id1 is not None and id2 is not None:
                     h1, h2 = sorted((id1, id2))
                     pair_tuples.append((run_id, start, end, h1, h2, w))
                else:
                     skipped_pairs += 1

            if skipped_pairs > 0: print(f"Skipped {skipped_pairs} hashtag pairs due to missing IDs.")

            if pair_tuples:
                try:
                    psycopg2.extras.execute_values(cur, """
                        INSERT INTO hashtag_pairs (run_id, window_start, window_end, hashtag1, hashtag2, weight)
                        VALUES %s
                        ON CONFLICT (run_id, hashtag1, hashtag2) DO UPDATE SET weight = EXCLUDED.weight
                    """, pair_tuples)
                    print(f"Successfully wrote/updated {len(pair_tuples)} hashtag pairs.")
                except Exception as e:
                    print(f"Error writing hashtag pairs: {e}")
                    if conn: conn.rollback()
            else:
                 print("No valid hashtag pairs found to write after ID mapping.")
    else:
        print("No hashtag pairs detected to write.")

    # Network Stats
    print("Writing network stats...")
    try:
        num_nodes = G.number_of_nodes()
        num_edges = G.number_of_edges()
        if num_nodes > 1:
            density = nx.density(G)
            try:
                avg_clust = nx.average_clustering(G.to_undirected(as_view=True), weight='weight')
            except Exception as cluster_err:
                print(f"Could not calculate average clustering: {cluster_err}")
                avg_clust = 0.0
        else:
            density = 0.0
            avg_clust = 0.0

        cur.execute("""
            INSERT INTO network_stats (run_id, window_start, window_end, num_nodes, num_edges, density, avg_clustering)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (run_id) DO UPDATE SET
                window_start = EXCLUDED.window_start, window_end = EXCLUDED.window_end,
                num_nodes = EXCLUDED.num_nodes, num_edges = EXCLUDED.num_edges,
                density = EXCLUDED.density, avg_clustering = EXCLUDED.avg_clustering
        """, (run_id, start, end, num_nodes, num_edges, density, avg_clust))
        print(f"Successfully wrote network stats: Nodes={num_nodes}, Edges={num_edges}")
    except Exception as e:
        print(f"Error writing network stats: {e}")
        if conn: conn.rollback()

    # Cascades
    print(f"Writing {len(cascades)} cascades...")
    if cascades:
        cascade_tuples = [
             (run_id, start, end, root_pid, stats['size'], stats['max_depth'])
             for root_pid, stats in cascades.items()
        ]
        try:
             psycopg2.extras.execute_values(cur, """
                 INSERT INTO cascades (run_id, window_start, window_end, root_post_id, size, depth)
                 VALUES %s
                 ON CONFLICT (run_id, root_post_id) DO UPDATE SET
                    window_start = EXCLUDED.window_start, window_end = EXCLUDED.window_end,
                    size = EXCLUDED.size, depth = EXCLUDED.depth
             """, cascade_tuples)
             print(f"Successfully wrote/updated {len(cascade_tuples)} cascades.")
        except Exception as e:
             print(f"Error writing cascades: {e}")
             if conn: conn.rollback()
    else:
        print("No cascades detected to write.")

# --- Entrypoint ---
def run(window_hours=72): # Default window is 72 hours
    global conn
    conn = None
    try:
        conn = db()
        with conn:
            with conn.cursor() as cur:
                print(f"Starting SNM job for last {window_hours} hours...")
                start, end = get_window(cur, window_hours)
                posts, rels, mentions, post_tags = load_data(cur, start, end)

                G = build_user_graph(posts, rels, mentions)
                if G.number_of_nodes() > 0:
                    influencers = compute_influencers(G)
                    communities = detect_communities(G)
                else:
                    print("Graph is empty after build. Skipping influencer/community analysis.")
                    influencers = {}
                    communities = {}

                co_pairs = hashtag_cooccurrence(post_tags)
                print(f"Found {len(co_pairs)} co-occurring hashtag pairs.")
                cascades = info_flow(posts)
                print(f"Found {len(cascades)} potential cascades.")

                run_id = uuid.uuid4()
                print(f"Generated run_id: {run_id}")
                write_results(cur, run_id, start, end, G, influencers, communities, co_pairs, cascades)
                print(f"SNM job finished for window {start} to {end}")

    except OperationalError as e:
         print(f"Database connection error during SNM job: {e}")
    except NameError as e:
         print(f"NameError occurred: {e}. Check function definitions.")
         import traceback
         traceback.print_exc()
    except Exception as e:
         print(f"An unexpected error occurred during SNM job: {e}")
         import traceback
         traceback.print_exc()
         if conn:
             try:
                 conn.rollback()
                 print("Transaction rolled back due to error.")
             except Exception as rb_err:
                 print(f"Error during rollback: {rb_err}")
    finally:
        if conn:
            conn.close()
            print("Database connection closed.")

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--window_hours", type=int, default=72) # Default is 72
    args = ap.parse_args()
    run(args.window_hours)

