import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from '@/lib/api';
import { type UserProfile } from '@/features/auth/types';

// Hook to get the current user profile
export const useAuthUser = () => {
  return useQuery<UserProfile>({
    queryKey: ["authUser"],
    queryFn: () => apiFetch("/users/me"),
    retry: false,
  });
};

// Hook to logout
export const useLogout = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiFetch("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      queryClient.setQueryData(["authUser"], null);
    },
  });
};
