import React, { useState } from 'react';
import { Lock, Mail, User as UserIcon, Zap, ShieldCheck, Loader2 } from 'lucide-react';
import { ApiService } from '../services/api';

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
}

interface AuthGateProps {
  onAuthenticated: (user: AuthUser) => void;
}

export const AuthGate: React.FC<AuthGateProps> = ({ onAuthenticated }) => {
  const [mode, setMode] = useState<'login' | 'register' | 'reset'>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [resetNotice, setResetNotice] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setResetNotice('');
    setLoading(true);
    try {
      if (mode === 'reset') {
        if (!resetToken) {
          const req = await ApiService.requestPasswordReset(username || email);
          setResetToken(req.reset_token);
          setResetNotice(`Reset token generated for ${req.username}. Enter your new password below.`);
        } else {
          await ApiService.resetPassword(resetToken, password);
          setMode('login');
          setResetToken('');
          setPassword('');
          setResetNotice('Password updated! Sign in with your new password.');
        }
        return;
      }
      const res =
        mode === 'login'
          ? await ApiService.login(username || email, password)
          : await ApiService.register(username, email, password, fullName || username);
      localStorage.setItem('tg_token', res.access_token);
      onAuthenticated(res.user);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Authentication failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = () => {
    setMode('login');
    setUsername('qa_architect');
    setPassword('testgenius123');
    setError('');
  };

  return (
    <div className="min-h-screen bg-[#050816] text-slate-100 flex items-center justify-center p-4 relative overflow-hidden">
      <div className="absolute -top-32 -left-32 w-96 h-96 rounded-full bg-indigo-600/20 blur-3xl pointer-events-none" />
      <div className="absolute -bottom-32 -right-32 w-96 h-96 rounded-full bg-purple-600/20 blur-3xl pointer-events-none" />

      <div className="glass-card rounded-3xl p-7 w-full max-w-md border border-indigo-500/30 shadow-2xl space-y-6 relative z-10">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-2xl gradient-accent flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <Zap className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white tracking-wide">TestGenius AI</h1>
            <p className="text-xs text-indigo-300/80">Multi-Agent QA & Test Automation Platform</p>
          </div>
        </div>

        <div className="flex rounded-xl bg-navy-900/80 p-1 border border-indigo-500/20 text-xs font-semibold">
          <button
            type="button"
            onClick={() => { setMode('login'); setError(''); setResetNotice(''); }}
            className={`flex-1 py-2 rounded-lg transition ${
              mode === 'login' ? 'gradient-accent text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => { setMode('register'); setError(''); setResetNotice(''); }}
            className={`flex-1 py-2 rounded-lg transition ${
              mode === 'register' ? 'gradient-accent text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Create Account
          </button>
          <button
            type="button"
            onClick={() => { setMode('reset'); setError(''); setResetToken(''); setResetNotice(''); }}
            className={`flex-1 py-2 rounded-lg transition ${
              mode === 'reset' ? 'gradient-accent text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Reset Password
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
          <div className="relative">
            <UserIcon className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              required
              placeholder={mode === 'login' ? 'Username or email' : 'Username'}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full bg-navy-900/90 border border-indigo-500/30 rounded-xl pl-10 pr-3.5 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          {mode === 'register' && (
            <>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  required
                  type="email"
                  placeholder="Work email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full bg-navy-900/90 border border-indigo-500/30 rounded-xl pl-10 pr-3.5 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
              <input
                placeholder="Full name (optional)"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </>
          )}

          {(mode !== 'reset' || resetToken) && (
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                required
                type="password"
                placeholder={mode === 'reset' ? 'New password (min 6 chars)' : 'Password (min 6 chars)'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-navy-900/90 border border-indigo-500/30 rounded-xl pl-10 pr-3.5 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          )}

          {resetNotice && (
            <div className="p-2.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs">
              {resetNotice}
            </div>
          )}

          {error && (
            <div className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-xl gradient-accent text-white font-semibold flex items-center justify-center gap-2 shadow-lg shadow-indigo-500/25 disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
            {mode === 'login'
              ? 'Sign In to Workspace'
              : mode === 'register'
              ? 'Create Account & Sign In'
              : resetToken
              ? 'Confirm New Password'
              : 'Request Password Reset'}
          </button>
        </form>

        <div className="pt-3 border-t border-indigo-500/20 flex items-center justify-between text-[11px] text-slate-400">
          <span>Demo: <code className="text-indigo-300">qa_architect</code> / <code className="text-indigo-300">testgenius123</code></span>
          <button
            type="button"
            onClick={fillDemo}
            className="text-indigo-300 hover:text-indigo-200 font-semibold underline"
          >
            Fill Demo
          </button>
        </div>
      </div>
    </div>
  );
};
