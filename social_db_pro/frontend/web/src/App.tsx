import React, { useEffect, useState, FormEvent } from "react";
import axios, { AxiosError } from "axios";
// Import icons for the login page and dashboard
import { Loader2, User, Lock, LogOut, Mail, AlertTriangle, CheckCircle, BarChart2, Users, Hash, BrainCircuit } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import ForceGraph2D from "react-force-graph-2d";

// --- Interfaces (No changes) ---
interface NetworkStats {
  nodes: number;
  edges: number;
  density: number;
}
interface GraphData {
  nodes: { id: string; group: number; pagerank?: number }[];
  links: { source: string; target: string; value: number }[];
}
interface Influencer {
  user_id: string;
  username: string; 
  pagerank: number;
}
interface HashtagPair {
  tag1: string;
  tag2: string;
  weight: number;
}
interface SentimentPoint {
  bucket: string;
  avg_sentiment: number;
  n: number;
}
interface SentimentTrendData {
    tag: string;
    points: SentimentPoint[];
}

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

// --- Reusable Card Component ---
// Updated for dark mode (new teal/slate colors)
const Card: React.FC<{ title?: string; children: React.ReactNode; className?: string }> = ({ title, children, className = "" }) => (
    // Changed to a darker slate color
    <div className={`bg-slate-800 rounded-lg shadow-lg p-4 sm:p-6 ${className} transition-all duration-300 hover:shadow-2xl hover:-translate-y-1`}>
        {title && <h2 className="text-xl font-semibold text-white mb-4">{title}</h2>}
        {children}
    </div>
);

// --- Loading Spinner Component (Updated color) ---
const LoadingSpinner: React.FC = () => (
    <div className="flex justify-center items-center h-full min-h-[100px]">
        <Loader2 className="h-8 w-8 text-teal-400 animate-spin" />
    </div>
);

// --- Form Alert (No changes) ---
const FormAlert: React.FC<{ type: 'error' | 'success'; message: string }> = ({ type, message }) => {
  if (!message) return null;
  const isError = type === 'error';
  const bgColor = isError ? 'bg-red-500/80' : 'bg-green-500/80';
  const Icon = isError ? AlertTriangle : CheckCircle;
  return (
    <div className={`flex items-center text-center p-3 rounded-lg ${bgColor} text-white font-medium animate-pulse`}>
      <Icon className="h-5 w-5 mr-2 flex-shrink-0" />
      <span>{message}</span>
    </div>
  );
};


// --- Login Page Component (No changes) ---
const LoginPage: React.FC<{ 
  onLogin: (user: string, pass: string) => Promise<void>;
  onSwitchToSignUp: () => void; 
  error: string | null;
  isLoading: boolean;
}> = ({ onLogin, onSwitchToSignUp, error, isLoading }) => {
  
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onLogin(username, password);
  };

  return (
    <div className="flex items-center justify-center min-h-screen w-full login-bg">
      <div className="absolute inset-0 bg-black/60"></div>
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-md p-8 space-y-6 bg-white/10 backdrop-blur-md rounded-2xl shadow-2xl relative z-10"
      >
        <h1 className="text-3xl font-bold text-center text-white">
          SNM Dashboard Login
        </h1>
        {error && <FormAlert type="error" message={error} />}
        <div className="relative">
          <User className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-300" />
          <input
            type="text"
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-white/20 text-white rounded-lg placeholder-gray-300 focus:outline-none focus:ring-2 focus:ring-white/50"
            required
            disabled={isLoading}
          />
        </div>
        <div className="relative">
          <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-300" />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-white/20 text-white rounded-lg placeholder-gray-300 focus:outline-none focus:ring-2 focus:ring-white/50"
            required
            disabled={isLoading}
          />
        </div>
        <button
          type="submit"
          className="w-full py-3 font-semibold text-indigo-600 bg-white rounded-lg shadow-lg transition-transform duration-200 hover:scale-105 focus:outline-none focus:ring-2 focus:ring-white/50 disabled:opacity-50"
          disabled={isLoading}
        >
          {isLoading ? <Loader2 className="h-5 w-5 mx-auto animate-spin" /> : "Login"}
        </button>
        <p className="text-sm text-center text-gray-300">
          New user?{" "}
          <button
            type="button"
            onClick={onSwitchToSignUp}
            className="font-medium text-white hover:underline focus:outline-none"
          >
            Create an account
          </button>
        </p>
      </form>
    </div>
  );
};

// --- Sign Up Page Component (No changes) ---
const SignUpPage: React.FC<{
  onSignUp: (user: string, email: string, pass: string) => Promise<void>;
  onSwitchToLogin: () => void;
  error: string | null;
  isLoading: boolean;
}> = ({ onSignUp, onSwitchToLogin, error, isLoading }) => {
  
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSignUp(username, email, password);
  };

  return (
    <div className="flex items-center justify-center min-h-screen w-full login-bg">
      <div className="absolute inset-0 bg-black/60"></div>
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-md p-8 space-y-6 bg-white/10 backdrop-blur-md rounded-2xl shadow-2xl relative z-10"
      >
        <h1 className="text-3xl font-bold text-center text-white">
          Create Account
        </h1>
        {error && <FormAlert type="error" message={error} />}
        <div className="relative">
          <User className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-300" />
          <input
            type="text"
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-white/20 text-white rounded-lg placeholder-gray-300 focus:outline-none focus:ring-2 focus:ring-white/50"
            required
            disabled={isLoading}
          />
        </div>
        <div className="relative">
          <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-300" />
          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-white/20 text-white rounded-lg placeholder-gray-300 focus:outline-none focus:ring-2 focus:ring-white/50"
            required
            disabled={isLoading}
          />
        </div>
        <div className="relative">
          <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-300" />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-white/20 text-white rounded-lg placeholder-gray-300 focus:outline-none focus:ring-2 focus:ring-white/50"
            required
            disabled={isLoading}
          />
        </div>
        <button
          type="submit"
          className="w-full py-3 font-semibold text-indigo-600 bg-white rounded-lg shadow-lg transition-transform duration-200 hover:scale-105 focus:outline-none focus:ring-2 focus:ring-white/50 disabled:opacity-50"
          disabled={isLoading}
        >
          {isLoading ? <Loader2 className="h-5 w-5 mx-auto animate-spin" /> : "Sign Up"}
        </button>
        <p className="text-sm text-center text-gray-300">
          Already have an account?{" "}
          <button
            type="button"
            onClick={onSwitchToLogin}
            className="font-medium text-white hover:underline focus:outline-none"
          >
            Login
          </button>
        </p>
      </form>
    </div>
  );
};


// --- Child Components (Copied here from their files) ---

// --- Influencers Component (Dark Mode / Teal) ---
const Influencers: React.FC<{ influencers: Influencer[] | null }> = ({ influencers }) => {
  if (!influencers || influencers.length === 0) {
    return <p className="text-slate-400 italic">No influencer data available.</p>;
  }
  return (
    <div className="max-h-96 overflow-y-auto pr-2">
      <ul className="space-y-2">
        {influencers.map((influencer) => (
          <li key={influencer.user_id} className="flex justify-between items-center text-sm">
            <span className="text-slate-200 font-medium truncate" title={influencer.username}>
              @{influencer.username}
            </span>
            <span className="text-teal-400 font-semibold ml-2"> {/* Teal color */}
              PR: {influencer.pagerank.toFixed(4)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
};

// --- Hashtags Component (Dark Mode / Teal) ---
const Hashtags: React.FC<{ hashtags: { tag: string, count: number }[] }> = ({ hashtags }) => {
  if (!hashtags || hashtags.length === 0) {
    return <p className="text-slate-400 italic">No co-occurring hashtags found.</p>;
  }
  return (
    <div className="flex flex-wrap gap-2">
      {hashtags.map(({ tag, count }) => (
        <span key={tag} className="bg-teal-200 text-teal-800 text-xs font-semibold px-2.5 py-0.5 rounded-full"> {/* Teal colors */}
          {tag} ({count})
        </span>
      ))}
    </div>
  );
};

// --- Trends Component (Dark Mode / Teal) ---
const Trends: React.FC<{ tag: string; points: SentimentPoint[] | null }> = ({ tag, points }) => {
  if (!points || points.length === 0) {
    return <p className="text-slate-400 italic">No sentiment data available for {tag}.</p>;
  }
  const data = points.map(p => ({
    time: new Date(p.bucket).toLocaleString(undefined, {
        month: 'short', day: 'numeric', hour: 'numeric', minute: 'numeric', hour12: true
    }),
    Sentiment: p.avg_sentiment,
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data} margin={{ top: 5, right: 20, left: -20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#475569" /> {/* Darker grid line */}
        <XAxis dataKey="time" fontSize={12} tick={{ fill: '#94a3b8' }} dy={5} /> {/* Lighter text */}
        <YAxis domain={[-1, 1]} fontSize={12} tick={{ fill: '#94a3b8' }} /> {/* Lighter text */}
        <Tooltip 
          contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '4px' }} // Dark tooltip
          labelStyle={{ color: '#f1f5f9', fontWeight: 'bold' }}
          itemStyle={{ color: '#cbd5e1' }} // Lighter item text
          formatter={(value: number) => [value.toFixed(3), 'Sentiment']} 
        />
        <Legend wrapperStyle={{ color: '#cbd5e1' }} />
        <Line 
          type="monotone" 
          dataKey="Sentiment" 
          stroke="#2dd4bf" // Teal color
          strokeWidth={2}
          dot={{ r: 3, fill: '#2dd4bf' }}
          activeDot={{ r: 6, fill: '#5eead4' }} 
        />
      </LineChart>
    </ResponsiveContainer>
  );
};

// --- NetworkGraph Component (Dark Mode) ---
const NetworkGraph: React.FC<{ data: GraphData | null }> = ({ data }) => {
  if (!data || !data.nodes || data.nodes.length === 0) {
    return <p className="text-slate-400 italic h-full min-h-[300px] flex items-center justify-center">No nodes to display in graph.</p>;
  }
  return (
    // Set a background color for the graph area
    <div className="w-full h-[400px] md:h-[600px] rounded-lg overflow-hidden bg-slate-900/50">
      <ForceGraph2D
        graphData={data}
        nodeAutoColorBy="group"
        nodeCanvasObject={(node, ctx, globalScale) => {
          const label = node.id as string;
          const fontSize = 12 / globalScale;
          ctx.font = `${fontSize}px Sans-Serif`;
          ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(label, node.x!, node.y! + 8);
        }}
        linkColor={() => 'rgba(255, 255, 255, 0.2)'}
        linkWidth={0.5}
        backgroundColor="transparent" // Use transparent bg to see the card's dark bg
        enablePointerInteraction={true}
      />
    </div>
  );
};


// --- Dashboard Component ---
// REDESIGNED with a professional sticky header and tabbed navigation
type DashboardView = 'graph' | 'influencers' | 'hashtags' | 'trends';

const Dashboard: React.FC<{ username: string; onLogout: () => void }> = ({ username, onLogout }) => {
  const [statsData, setStatsData] = useState<NetworkStats | null>(null);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [influencersData, setInfluencersData] = useState<Influencer[] | null>(null);
  const [hashtagsData, setHashtagsData] = useState<HashtagPair[] | null>(null);
  const [trendsData, setTrendsData] = useState<SentimentTrendData[] | null>(null);
  const [loading, setLoading] = useState<Record<string, boolean>>({
    stats: true, graph: true, influencers: true, hashtags: true, trends: true,
  });
  const [error, setError] = useState<string | null>(null);

  // --- NEW: State for tabbed view ---
  const [view, setView] = useState<DashboardView>('graph');

  // Data fetching logic (no changes)
  useEffect(() => {
    const fetchData = async <T,>(
      endpoint: string,
      setter: React.Dispatch<React.SetStateAction<T | null>>,
      stateKey: string
    ) => {
      setLoading((prev) => ({ ...prev, [stateKey]: true }));
      try {
        const response = await axios.get<T>(`${API_BASE_URL}${endpoint}`);
        setter(response.data);
        setError(null);
      } catch (err) {
        console.error(`Failed to fetch ${stateKey}:`, err);
        setError(`Failed to fetch some data. Check console for details.`);
      } finally {
        setLoading((prev) => ({ ...prev, [stateKey]: false }));
      }
    };
    Promise.allSettled([
      fetchData<SentimentTrendData[]>('/sentiment_trend?tag=AI', setTrendsData, 'trends'),
      fetchData<HashtagPair[]>('/hashtag_pairs', setHashtagsData, 'hashtags'),
      fetchData<Influencer[]>('/top_influencers', setInfluencersData, 'influencers'),
      fetchData<GraphData>('/graph', setGraphData, 'graph'),
      fetchData<NetworkStats>('/stats', setStatsData, 'stats'),
    ]);
  }, []);

  // Data processing logic (no changes)
  const hashtagCounts = hashtagsData
    ? hashtagsData.reduce((acc, pair) => {
        acc[pair.tag1] = (acc[pair.tag1] || 0) + pair.weight;
        acc[pair.tag2] = (acc[pair.tag2] || 0) + pair.weight;
        return acc;
      }, {} as Record<string, number>)
    : {};
  const sortedHashtags = Object.entries(hashtagCounts)
    .map(([tag, count]) => ({ tag, count }))
    .sort((a, b) => b.count - a.count);
  const aiTrend = trendsData?.find(trend => trend.tag === 'AI');

  // --- Helper for Tab Button Styling (NEW Teal Theme) ---
  const getTabClass = (tabName: DashboardView) => {
    const baseClass = "flex items-center space-x-2 px-4 py-3 rounded-lg font-medium transition-all duration-200";
    if (view === tabName) {
      // Active tab: Bright teal
      return `${baseClass} bg-teal-500 text-white shadow-lg`;
    }
    // Inactive tab: Dark card style
    return `${baseClass} bg-slate-700 text-slate-300 hover:bg-slate-600`;
  };

  return (
    // Main wrapper uses the body animated-gradient-bg from index.css
    <div className="min-h-screen">
      {/* --- NEW STICKY HEADER (Dark Mode) --- */}
      <header className="sticky top-0 z-10 w-full bg-slate-800 shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16">
          
          <h1 className="text-xl sm:text-2xl font-bold text-white">
            Social Network Mining Dashboard
          </h1>
          
          <div className="flex items-center space-x-3 sm:space-x-4">
            <span className="text-slate-300 text-sm sm:text-base hidden sm:block">
              Welcome, <span className="font-medium text-white">{username}</span>!
            </span>
            <button
              onClick={onLogout}
              className="flex items-center px-3 py-2 bg-teal-600 text-white text-sm rounded-lg shadow-md transition-all duration-200 hover:bg-teal-500 hover:shadow-lg focus:outline-none focus:ring-2 focus:ring-teal-400"
            >
              <LogOut className="h-4 w-4 sm:mr-2" />
              <span className="hidden sm:block">Logout</span>
            </button>
          </div>
        </div>
      </header>

      {/* --- Main Content Area --- */}
      <div className="p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto">
        
        {/* Subheader for Stats & Errors */}
        <div className="mb-6">
          <h2 className="text-3xl font-bold text-white mb-2">
            Dashboard Overview
          </h2>
          {/* Stats Display */}
          {loading.stats ? (
            <div className="text-sm text-slate-400">Loading network stats...</div>
          ) : statsData ? (
            <div className="text-sm text-slate-300 flex flex-wrap gap-x-4 gap-y-1">
              <span><span className="font-bold text-slate-100">Nodes:</span> {statsData.nodes.toLocaleString()}</span>
              <span><span className="font-bold text-slate-100">Edges:</span> {statsData.edges.toLocaleString()}</span>
              <span><span className="font-bold text-slate-100">Density:</span> {statsData.density?.toLocaleString(undefined, { maximumFractionDigits: 4 }) ?? 'N/A'}</span>
            </div>
          ) : (
            <div className="text-sm text-red-400">Could not load network stats.</div>
          )}
        </div>

        {/* --- NEW: Tab Navigation (Buttons) --- */}
        <nav className="flex flex-wrap gap-2 sm:gap-4 mb-6">
          <button className={getTabClass('graph')} onClick={() => setView('graph')}>
            <BrainCircuit className="h-5 w-5" />
            <span>Network Graph</span>
          </button>
          <button className={getTabClass('influencers')} onClick={() => setView('influencers')}>
            <Users className="h-5 w-5" />
            <span>Top Influencers</span>
          </button>
          <button className={getTabClass('hashtags')} onClick={() => setView('hashtags')}>
            <Hash className="h-5 w-5" />
            <span>Trending Hashtags</span>
          </button>
          <button className={getTabClass('trends')} onClick={() => setView('trends')}>
            <BarChart2 className="h-5 w-5" />
            <span>Sentiment Trend</span>
          </button>
        </nav>

        {/* Error Message */}
        {error && (
          <div className="bg-red-200 border border-red-500 text-red-800 px-4 py-3 rounded relative mb-6" role="alert">
              <strong className="font-bold">Error: </strong>
              <span className="block sm:inline">{error}</span>
          </div>
        )}

        {/* --- NEW: Conditional Content Area --- */}
        <main className="animate-fade-in">
          {view === 'graph' && (
            <Card title="Network Graph" className="w-full">
              {loading.graph ? <LoadingSpinner /> : (graphData && graphData.nodes.length > 0) ? <NetworkGraph data={graphData} /> : <p className="text-slate-400 italic h-full min-h-[300px] flex items-center justify-center">No nodes to display in graph.</p>}
            </Card>
          )}
          
          {view === 'influencers' && (
            <Card title="Top Influencers (PageRank)" className="w-full max-w-2xl mx-auto">
              {loading.influencers ? <LoadingSpinner /> : influencersData && influencersData.length > 0 ? <Influencers influencers={influencersData} /> : <p className="text-slate-400 italic">No influencer data available.</p>}
            </Card>
          )}

          {view === 'hashtags' && (
             <Card title="Trending Hashtags (co-occurrence)" className="w-full max-w-2xl mx-auto">
               {loading.hashtags ? <LoadingSpinner /> : sortedHashtags.length > 0 ? <Hashtags hashtags={sortedHashtags} /> : <p className="text-slate-400 italic">No co-occurring hashtags found.</p>}
            </Card>
          )}
          
          {view === 'trends' && (
            <Card title="Sentiment Trend: #AI" className="w-full">
               {loading.trends ? <LoadingSpinner /> : aiTrend && aiTrend.points.length > 0 ? <Trends tag="#AI" points={aiTrend.points} /> : <p className="text-slate-400 italic">No sentiment data available for #AI.</p>}
            </Card>
          )}
        </main>
      </div>
    </div>
  );
}

// --- Main App Controller (No changes) ---
type PageState = 'login' | 'signup' | 'pending' | 'dashboard';

function App() {
  const [page, setPage] = useState<PageState>('login');
  const [username, setUsername] = useState<string>("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  // Handles login
  const handleLogin = async (user: string, pass: string) => {
    setIsLoading(true);
    setAuthError(null);
    try {
      const response = await axios.post(`${API_BASE_URL}/login`, { username: user, password: pass });
      setUsername(response.data.username);
      setPage('dashboard');
    } catch (err) {
      const axiosError = err as AxiosError;
      if (axiosError.response) {
        const detail = (axiosError.response.data as {detail: string}).detail;
        setAuthError(detail); // "Invalid..." or "Account is pending..."
      } else {
        setAuthError("Login failed. Check server connection.");
      }
    } finally {
      setIsLoading(false);
    }
  };
  
  // Handles registration
  const handleSignUp = async (user: string, email: string, pass: string) => {
    setIsLoading(true);
    setAuthError(null);
    try {
      await axios.post(`${API_BASE_URL}/register`, { username: user, email: email, password: pass });
      setPage('pending'); // Show "Pending Approval" page
    } catch (err) {
       const axiosError = err as AxiosError;
      if (axiosError.response) {
        const detail = (axiosError.response.data as {detail: string}).detail;
        setAuthError(detail); // "Username is already taken" etc.
      } else {
        setAuthError("Registration failed. Check server connection.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogout = () => {
    setUsername("");
    setPage('login');
    setAuthError(null); // Clear any old errors
  };

  // --- Page Rendering Logic ---
  switch (page) {
    case 'login':
      return (
        <LoginPage 
          onLogin={handleLogin} 
          onSwitchToSignUp={() => { setPage('signup'); setAuthError(null); }} 
          error={authError}
          isLoading={isLoading}
        />
      );
    
    case 'signup':
      return (
        <SignUpPage 
          onSignUp={handleSignUp}
          onSwitchToLogin={() => { setPage('login'); setAuthError(null); }}
          error={authError}
          isLoading={isLoading}
        />
      );

    case 'pending':
      return (
        <div className="flex items-center justify-center min-h-screen w-full login-bg">
          {/* Dark overlay for readability */}
          <div className="absolute inset-0 bg-black/60"></div>
          <div className="w-full max-w-md p-8 space-y-6 text-center bg-white/10 backdrop-blur-md rounded-2xl shadow-2xl relative z-10">
            <CheckCircle className="h-16 w-16 text-green-400 mx-auto" />
            <h1 className="text-3xl font-bold text-white">Registration Successful!</h1>
            <p className="text-lg text-gray-200">
              Your account is now pending approval.
            </p> 
            <p className="text-sm text-gray-300">
              You will be able to log in once your account is approved.
            </p>
            <button
              onClick={() => { setPage('login'); setAuthError(null); }}
              className="w-full py-3 font-semibold text-indigo-600 bg-white rounded-lg shadow-lg transition-transform duration-200 hover:scale-105 focus:outline-none focus:ring-2 focus:ring-white/50"
            >
              Back to Login
            </button>
          </div>
        </div>
      );
    
    case 'dashboard':
       return <Dashboard username={username} onLogout={handleLogout} />;
       
    default:
       return <LoginPage onLogin={handleLogin} onSwitchToSignUp={() => setPage('signup')} error={authError} isLoading={isLoading} />;
  }
}

export default App;

