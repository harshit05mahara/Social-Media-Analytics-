import React from 'react';

// Interface for individual influencer data
interface Influencer {
  user_id: number; // Or string, depending on your DB schema
  username: string; // Add username
  pagerank: number;
}

// Interface for the component's props
interface InfluencersProps {
  influencers: Influencer[] | null;
}

const Influencers: React.FC<InfluencersProps> = ({ influencers }) => {
  if (!influencers || influencers.length === 0) {
    return <p className="text-gray-500 italic">No influencer data available.</p>;
  }

  return (
    <div className="max-h-96 overflow-y-auto pr-2"> {/* Added padding-right for scrollbar */}
      <ul className="space-y-2">
        {influencers.map((influencer) => (
          <li key={influencer.user_id} className="flex justify-between items-center text-sm">
            {/* Display username */}
            <span className="text-gray-800 font-medium truncate" title={influencer.username}>
              @{influencer.username}
            </span>
            {/* Format pagerank */}
            <span className="text-indigo-600 font-semibold ml-2">
              PR: {influencer.pagerank.toFixed(4)} {/* Format to 4 decimal places */}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
};

export default Influencers;

