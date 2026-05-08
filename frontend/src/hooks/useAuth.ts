import { useDispatch, useSelector } from 'react-redux';
import type { RootState, AppDispatch } from '@/store';
import { setCredentials, setUser, logout } from '@/store/authSlice';
import api from '@/utils/api';
import type { User, TokenResponse } from '@/types';

export function useAuth() {
  const dispatch = useDispatch<AppDispatch>();
  const { user, isAuthenticated, accessToken } = useSelector((state: RootState) => state.auth);

  async function login(email: string, password: string): Promise<void> {
    const response = await api.post<TokenResponse>('/auth/login', { email, password });
    const { access_token, refresh_token } = response.data;
    dispatch(setCredentials({ accessToken: access_token, refreshToken: refresh_token }));
    const meResponse = await api.get<User>('/auth/me', {
      headers: { Authorization: `Bearer ${access_token}` },
    });
    dispatch(setUser(meResponse.data));
  }

  async function fetchMe(): Promise<void> {
    try {
      const response = await api.get<User>('/auth/me');
      dispatch(setUser(response.data));
    } catch {
      dispatch(logout());
    }
  }

  function logoutUser(): void {
    dispatch(logout());
  }

  return { user, isAuthenticated, accessToken, login, fetchMe, logoutUser };
}
