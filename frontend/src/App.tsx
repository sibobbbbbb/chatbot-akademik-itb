import { useState } from "react";

function App() {
  const [count, setCount] = useState(0);

  return (
    <div className="min-h-screen bg-linear-to-br from-indigo-500 via-purple-500 to-pink-500 flex items-center justify-center p-4">
      <div className="max-w-2xl w-full bg-white/90 backdrop-blur-lg rounded-3xl shadow-2xl p-8 space-y-8">
        {/* Header */}
        <div className="text-center space-y-2">
          <h1 className="text-5xl font-bold bg-linear-to-r from-indigo-600 to-pink-600 bg-clip-text text-transparent">
            Tailwind CSS Test
          </h1>
          <p className="text-gray-600 text-lg">Chatbot Akademik ITB Frontend</p>
        </div>

        {/* Counter Card */}
        <div className="bg-linear-to-r from-blue-50 to-purple-50 rounded-2xl p-6 border border-purple-200 shadow-lg">
          <h2 className="text-2xl font-semibold text-gray-800 mb-4">
            Interactive Counter
          </h2>
          <div className="flex items-center justify-between">
            <div className="text-6xl font-bold text-purple-600">{count}</div>
            <button
              onClick={() => setCount(count + 1)}
              className="px-8 py-4 bg-linear-to-r from-indigo-500 to-purple-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl hover:scale-105 active:scale-95 transition-all duration-200"
            >
              Increment
            </button>
          </div>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-linear-to-br from-green-400 to-emerald-500 rounded-xl p-4 text-white shadow-lg hover:shadow-xl transition-shadow">
            <div className="text-3xl mb-2">✅</div>
            <h3 className="font-semibold">Responsive</h3>
            <p className="text-sm text-white/80">Grid system works!</p>
          </div>

          <div className="bg-linear-to-br from-yellow-400 to-orange-500 rounded-xl p-4 text-white shadow-lg hover:shadow-xl transition-shadow">
            <div className="text-3xl mb-2">🎨</div>
            <h3 className="font-semibold">Gradients</h3>
            <p className="text-sm text-white/80">Colors are vibrant!</p>
          </div>

          <div className="bg-linear-to-br from-blue-400 to-cyan-500 rounded-xl p-4 text-white shadow-lg hover:shadow-xl transition-shadow">
            <div className="text-3xl mb-2">⚡</div>
            <h3 className="font-semibold">Fast</h3>
            <p className="text-sm text-white/80">Smooth animations!</p>
          </div>
        </div>

        {/* Status Badge */}
        <div className="flex justify-center">
          <div className="inline-flex items-center gap-2 px-6 py-3 bg-green-100 text-green-700 rounded-full font-medium border-2 border-green-300">
            <span className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></span>
            Tailwind CSS is working perfectly! 🚀
          </div>
        </div>

        {/* Footer Info */}
        <div className="text-center text-gray-500 text-sm pt-4 border-t border-gray-200">
          <p>If you can see styled components with gradients and shadows,</p>
          <p className="font-semibold text-purple-600">
            Tailwind CSS is configured correctly! ✨
          </p>
        </div>
      </div>
    </div>
  );
}

export default App;
