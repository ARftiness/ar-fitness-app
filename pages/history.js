// pages/history.js
import { useState, useEffect } from "react";

export default function History() {
  const [history, setHistory] = useState([]);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    const savedHistory = JSON.parse(localStorage.getItem("workoutHistory") || "[]");
    setHistory(savedHistory);
  }, []);

  const deleteItem = (id) => {
    const updatedHistory = history.filter((item) => item.id !== id);
    setHistory(updatedHistory);
    localStorage.setItem("workoutHistory", JSON.stringify(updatedHistory));
  };

  const clearHistory = () => {
    setHistory([]);
    localStorage.removeItem("workoutHistory");
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  if (!mounted) {
    return (
      <div className="max-w-2xl mx-auto bg-secondary p-8 rounded-2xl shadow-lg">
        <h1 className="text-3xl font-bold mb-4">Workout History</h1>
        <p className="text-accent">Loading...</p>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto bg-secondary p-8 rounded-2xl shadow-lg">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Workout History</h1>
        {history.length > 0 && (
          <button
            onClick={clearHistory}
            className="px-4 py-2 bg-gray-700 text-accent rounded-lg hover:bg-gray-600 text-sm"
          >
            Clear All
          </button>
        )}
      </div>

      {history.length === 0 ? (
        <p className="text-accent text-center py-8">
          No workout history yet. Generate your first workout to see it here!
        </p>
      ) : (
        <div className="space-y-4">
          {history.map((item) => (
            <div
              key={item.id}
              className="bg-gray-800 p-4 rounded-lg border border-gray-700"
            >
              <div className="flex justify-between items-start mb-2">
                <div>
                  <span className="text-primary font-semibold">Goal: </span>
                  <span className="text-accent">{item.goal}</span>
                </div>
                <button
                  onClick={() => deleteItem(item.id)}
                  className="text-gray-500 hover:text-primary ml-2"
                  title="Delete"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    className="h-5 w-5"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              </div>
              <p className="text-gray-500 text-sm mb-3">{formatDate(item.date)}</p>
              <div className="text-accent whitespace-pre-wrap text-sm">
                {item.workout}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
