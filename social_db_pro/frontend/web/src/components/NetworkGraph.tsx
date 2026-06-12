// Placeholder for NetworkGraph component
// Note: Ensure 'react-force-graph-2d' is installed
import React, { useRef, useEffect, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";

interface GraphNode {
  id: string;
  // Add other node properties if available (e.g., group, name)
}

interface GraphLink {
  source: string;
  target: string;
  // Add other link properties if available (e.g., value)
}

interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

const NetworkGraph: React.FC<{ data: GraphData | null }> = ({ data }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });

  useEffect(() => {
    // Debounce resize handler
    let timeoutId: NodeJS.Timeout | null = null;
    const handleResize = () => {
      if (timeoutId) clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
         if (containerRef.current) {
            setDimensions({
              width: containerRef.current.offsetWidth,
              height: containerRef.current.offsetHeight,
            });
         }
      }, 200); // Debounce resize checks
    };

    // Initial size
    handleResize();

    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      if (timeoutId) clearTimeout(timeoutId);
    };
  }, []); // Empty dependency array means this runs once on mount and cleans up on unmount

  if (!data) {
    return <div className="flex-grow flex items-center justify-center text-gray-400">Loading graph data...</div>;
  }
  if (!data.nodes || data.nodes.length === 0) {
     return <div className="flex-grow flex items-center justify-center text-gray-400">No nodes to display in graph.</div>;
  }

  return (
    <div ref={containerRef} style={{ width: '100%', height: '100%', minHeight: '350px' }}>
      {dimensions.width > 0 && dimensions.height > 0 && (
         <ForceGraph2D
            graphData={data}
            nodeLabel="id" // Show node ID on hover
            nodeAutoColorBy="id" // Color nodes automatically (adjust if you have groups)
            width={dimensions.width}
            height={dimensions.height}
            linkDirectionalParticles={1} // Optional: show direction particles on links
            linkDirectionalParticleSpeed={d => 0.005}
            // Add more customization options as needed
            // nodeCanvasObject={(node, ctx, globalScale) => { /* custom node drawing */ }}
            // linkCanvasObject={(link, ctx, globalScale) => { /* custom link drawing */ }}
          />
       )}
     </div>
  );
};

export default NetworkGraph;
