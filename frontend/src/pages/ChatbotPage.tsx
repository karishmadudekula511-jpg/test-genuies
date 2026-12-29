import React, { useEffect, useState } from 'react';
import { MessageSquare, Send, Bot, User as UserIcon } from 'lucide-react';
import { ApiService } from '../services/api';
import { ChatMessage } from '../types';

interface ChatbotPageProps {
  analysisId: number | null;
}

const SUGGESTED_PROMPTS = [
  'Explain the website analysis report.',
  'Which elements are not covered?',
  'Why are these test cases high priority?',
  'Explain the detected accessibility issues.',
  'Suggest more negative or edge scenarios.',
  'Explain TC-001',
];

export const ChatbotPage: React.FC<ChatbotPageProps> = ({ analysisId }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getChatHistory(analysisId).then((res) => setMessages(res.messages || []));
  }, [analysisId]);

  const sendMessage = async (text: string) => {
    if (!analysisId || !text.trim() || sending) return;
    const userMsg: ChatMessage = { role: 'user', message: text.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setSending(true);
    try {
      const res = await ApiService.sendChat(analysisId, text.trim());
      setMessages((prev) => [...prev, { role: 'assistant', message: res.reply, created_at: res.created_at }]);
    } finally {
      setSending(false);
    }
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to chat with the grounded AI QA assistant.</div>;
  }

  return (
    <div className="glass-card rounded-2xl p-5 flex flex-col h-[calc(100vh-150px)] min-h-[520px]">
      <div className="pb-3 border-b border-indigo-500/20 flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-indigo-400" /> Context-Aware AI Testing Chatbot
          </h2>
          <p className="text-xs text-slate-400">
            Grounded strictly in Analysis #{analysisId} DOM, coverage, accessibility, and test case records.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 py-3 border-b border-indigo-500/15">
        {SUGGESTED_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => sendMessage(p)}
            className="px-3 py-1 rounded-full bg-indigo-500/15 hover:bg-indigo-500/30 border border-indigo-400/30 text-[11px] text-indigo-200 transition"
          >
            {p}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto py-4 space-y-3 pr-1">
        {messages.length === 0 ? (
          <div className="text-center text-xs text-slate-400 py-12">
            Ask a question about test cases, uncovered elements, priority reasons, or accessibility findings for this website.
          </div>
        ) : (
          messages.map((m, idx) => (
            <div key={idx} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === 'assistant' && (
                <div className="w-7 h-7 rounded-lg gradient-accent flex items-center justify-center shrink-0 mt-0.5">
                  <Bot className="w-4 h-4 text-white" />
                </div>
              )}
              <div
                className={`max-w-2xl rounded-2xl px-4 py-3 text-xs whitespace-pre-wrap leading-relaxed ${
                  m.role === 'user'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-navy-900/80 border border-indigo-500/25 text-slate-100'
                }`}
              >
                {m.message}
              </div>
              {m.role === 'user' && (
                <div className="w-7 h-7 rounded-lg bg-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                  <UserIcon className="w-4 h-4 text-white" />
                </div>
              )}
            </div>
          ))
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="pt-3 border-t border-indigo-500/20 flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about this website's test coverage, priorities, or issues..."
          className="flex-1 bg-navy-900/90 border border-indigo-500/30 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="px-4 py-2.5 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
        >
          <Send className="w-4 h-4" /> Send
        </button>
      </form>
    </div>
  );
};
