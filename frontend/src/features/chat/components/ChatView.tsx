export const ChatView = () => {
  return (
    <div className="flex-1 flex flex-col h-full bg-white">
      {/* Header Info */}
      <header className="px-6 py-4 border-b border-gray-200 bg-white">
        <h2 className="text-lg font-semibold text-gray-800">
          New Chat Session
        </h2>
      </header>

      {/* Area Pesan Chat (Scrollable) */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-gray-50">
        {/* Dummy Pesan Bot */}
        <div className="flex items-start max-w-3xl mx-auto w-full gap-4">
          <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center shrink-0">
            🤖
          </div>
          <div className="bg-white border border-gray-200 p-4 rounded-2xl rounded-tl-none shadow-sm text-gray-800">
            <p>
              Hello! I am the ITB Private Academic Chatbot. How can I assist you
              with academic information today?
            </p>
          </div>
        </div>
      </div>

      {/* Area Input Area */}
      <div className="p-4 bg-white border-t border-gray-200">
        <div className="max-w-3xl mx-auto flex gap-2">
          <input
            type="text"
            placeholder="Type your question here..."
            className="flex-1 border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            disabled
          />
          <button
            className="bg-blue-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-blue-700 disabled:opacity-50"
            disabled
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
};
