// Placeholder for Hashtags component
import React from "react";

interface HashtagData {
  tag: string;
  count: number;
}

// Ensure the component name matches the export
const Hashtags: React.FC<{ hashtags: HashtagData[] }> = ({ hashtags }) => {
  return (
    <div className="flex flex-wrap gap-2">
      {hashtags.slice(0, 15).map((ht, index) => ( // Show top 15
        <span key={index} className="text-xs bg-indigo-100 text-indigo-700 font-medium px-2 py-1 rounded-full">
          #{ht.tag} ({ht.count.toLocaleString()})
        </span>
      ))}
      {hashtags.length === 0 && (
        <p className="text-sm text-gray-500">No co-occurring hashtags found.</p>
      )}
    </div>
  );
};

// Crucial line: Make sure this export default statement exists and is correct
export default Hashtags;

