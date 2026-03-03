import { useQuery } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import type { ChatMessagesResponse } from '../types';

export function useChatMessages(sessionId?: string) {
  return useQuery({
    queryKey: ['chat', 'messages', sessionId],
    queryFn: () => apiFetch<ChatMessagesResponse>(`/chat/sessions/${sessionId}`),
    enabled: !!sessionId,
    staleTime: 5 * 60 * 1000,
  });
}