// Placeholder for Trends component
// Note: Ensure 'recharts' is installed
import React from "react";
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";

interface Point {
  bucket: string; // Assuming bucket is a date/time string
  avg_sentiment?: number;
}

interface TrendsProps {
  tag: string;
  points: Point[];
}


const Trends: React.FC<TrendsProps> = ({ tag, points }) => {
  // Format data for Recharts: Ensure points are sorted by time if needed
  const data = (points || [])
    .map(p => ({
      // Attempt to parse the bucket string as a Date for potential sorting/formatting
      // You might need more robust date parsing depending on the format from your API
      time: new Date(p.bucket).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }),
      sentiment: p.avg_sentiment !== undefined ? parseFloat(p.avg_sentiment.toFixed(3)) : 0, // Ensure sentiment is a number
      // Store original bucket time if needed for sorting before formatting
      originalTime: new Date(p.bucket).getTime()
    }))
    .sort((a, b) => a.originalTime - b.originalTime); // Sort by time

  if (!data || data.length === 0) {
    return <div className="flex items-center justify-center h-full text-gray-500">No sentiment data points available for #{tag}.</div>;
  }

  return (
    // ResponsiveContainer makes the chart adapt to the parent Card size
     <ResponsiveContainer width="100%" height="100%">
      <LineChart
        data={data}
        margin={{
          top: 5, right: 30, left: 0, bottom: 5, // Adjusted margins
        }}
      >
        <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
        <XAxis
           dataKey="time"
           stroke="#6b7280"
           fontSize={12} // Smaller font size for X-axis labels
           tick={{ dy: 5 }} // Adjust vertical position of ticks
           // Optional: Limit the number of ticks shown if labels overlap
           // interval="preserveStartEnd"
           // tickCount={5}
         />
        <YAxis
           stroke="#6b7280"
           fontSize={12}
           domain={[-1, 1]} // Sentiment typically ranges from -1 to 1
           tick={{ dx: -5 }} // Adjust horizontal position of ticks
         />
        <Tooltip
          contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc', borderRadius: '4px', fontSize: '12px', padding: '5px' }}
          labelStyle={{ color: '#333', fontWeight: 'bold' }}
          itemStyle={{ color: '#007bff' }}
        />
         <Legend wrapperStyle={{ fontSize: '12px' }} />
        <Line
           type="monotone"
           dataKey="sentiment"
           stroke="#007bff" // Blue line color
           strokeWidth={2}
           dot={{ r: 3, fill: '#007bff' }} // Small dots on data points
           activeDot={{ r: 6 }} // Larger dot on hover
           name={`Avg. Sentiment for #${tag}`} // Name shown in tooltip/legend
         />
      </LineChart>
     </ResponsiveContainer>
  );
};

export default Trends;
