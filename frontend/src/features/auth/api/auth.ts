import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { apiFetch } from '@/lib/api';
import { type UserProfile } from '@/features/auth/types';

// Hook to get the current user profile
export const useAuthUser = () => {
  return useQuery<UserProfile>({
    queryKey: ["auth", "user"],
    queryFn: () => apiFetch("/users/me"),
    retry: false,
    staleTime: 5 * 60 * 1000,
  });
};

// Hook to logout
export const useLogout = () => {
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  return useMutation({
    mutationFn: () => apiFetch("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      queryClient.clear();
      navigate("/login", { replace: true });
    },
  });
};
