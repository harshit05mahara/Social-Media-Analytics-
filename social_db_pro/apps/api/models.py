# Optional Pydantic response models (not strictly required by the endpoints)
from pydantic import BaseModel
from typing import Optional, List

class Influencer(BaseModel):
    username: str
    followers_count: int
    degree_centrality: float
    betweenness_centrality: float
    eigenvector_centrality: float
    pagerank: float

class CommunityCount(BaseModel):
    label: int
    members: int

class SentimentPoint(BaseModel):
    bucket: str
    avg_sentiment: float
    n: int

class HashtagPair(BaseModel):
    tag1: str
    tag2: str
    weight: int

class NetworkStats(BaseModel):
    num_nodes: int
    num_edges: int
    density: float
    avg_clustering: float

class GraphNode(BaseModel):
    id: int
    name: str
    followers: int

class GraphEdge(BaseModel):
    source: int
    target: int
    type: str

class GraphData(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]