import type { MessageBubbleProps } from '@/features/chat/types';
import { TypingIndicator } from './TypingIndicator';

/**
 * Message bubble component for chat messages
 */
export const MessageBubble = ({ message, isStreaming = false }: MessageBubbleProps) => {
  const isUser = message.role === 'user';

  return (
    <div
      className={`flex items-start gap-3 max-w-3xl mx-auto w-full ${
        isUser ? 'flex-row-reverse' : 'flex-row'
      }`}
    >
      {/* Avatar */}
      <div
        className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 font-medium text-sm ${
          isUser
            ? 'bg-blue-600 text-white'
            : 'bg-linear-to-br from-amber-100 to-amber-200 text-amber-700'
        }`}
        aria-hidden="true"
      >
        {isUser ? 'U' : 'AI'}
      </div>

      {/* Message Content */}
      <div
        className={`max-w-[80%] ${
          isUser
            ? 'bg-blue-600 text-white rounded-2xl rounded-tr-none'
            : 'bg-white border border-gray-200 text-gray-800 rounded-2xl rounded-tl-none shadow-sm'
        } px-4 py-3`}
      >
        {isStreaming ? (
          <TypingIndicator className={isUser ? '[&>span]:bg-white/70' : ''} />
        ) : (
          <div
            className={`prose prose-sm max-w-none ${
              isUser ? 'prose-invert' : ''
            }`}
            // Semantic HTML structure prepared for Markdown rendering
            // When adding markdown parser, render here instead of plain text
          >
            <p className="m-0 whitespace-pre-wrap wrap-break-word">{message.content}</p>
          </div>
        )}
      </div>
    </div>
  );
};