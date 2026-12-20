import { useEffect, useState } from "react";
import { ArrowLeft, MessageCircle, RefreshCw, Send } from "lucide-react";
import { fetchChatConversations, fetchChatMessages, sendChatMessage } from "../api/creators.js";

function timeLabel(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleString();
}

export default function ChatPanel() {
  const [conversations, setConversations] = useState([]);
  const [active, setActive] = useState(null);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  async function loadConversations() {
    setStatus("loading"); setError("");
    try {
      setConversations(await fetchChatConversations());
      setStatus("success");
    } catch (e) { setError(e.message); setStatus("error"); }
  }

  async function openConversation(item) {
    setActive(item); setMessages([]); setError("");
    try { setMessages(await fetchChatMessages(item.request_id)); }
    catch (e) { setError(e.message); }
  }

  useEffect(() => { loadConversations(); }, []);

  async function handleSend(event) {
    event.preventDefault();
    const body = draft.trim();
    if (!body || !active || sending) return;
    setSending(true); setError("");
    try {
      const created = await sendChatMessage(active.request_id, body);
      setMessages((current) => [...current, created]);
      setDraft("");
      await loadConversations();
    } catch (e) { setError(e.message); }
    finally { setSending(false); }
  }

  return (
    <section className="border-t border-slate-200 py-8" aria-labelledby="chat-heading">
      <div className="mb-5 flex items-center justify-between gap-3">
        <div>
          <h2 id="chat-heading" className="text-xl font-bold text-slate-950">Chats</h2>
          <p className="mt-1 text-sm text-slate-600">Private conversations with creators whose requests you accepted.</p>
        </div>
        <button type="button" onClick={loadConversations} className="inline-flex min-h-10 items-center gap-2 rounded-md border border-slate-300 px-3 text-sm font-semibold text-slate-700 hover:bg-slate-50">
          <RefreshCw size={15} /> Refresh
        </button>
      </div>
      {error && <p role="alert" className="mb-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      <div className="grid min-h-[420px] overflow-hidden rounded-xl border border-slate-200 bg-white md:grid-cols-[280px_minmax(0,1fr)]">
        <aside className={`border-b border-slate-200 md:border-b-0 md:border-r ${active ? "hidden md:block" : ""}`}>
          {status === "loading" && <p className="p-5 text-sm text-slate-500">Loading conversations…</p>}
          {status === "error" && <p className="p-5 text-sm text-slate-500">Could not load chats. Use Refresh to retry.</p>}
          {status === "success" && conversations.length === 0 && <p className="p-5 text-sm text-slate-500">No chats yet. Accept a collaboration request to start messaging.</p>}
          {conversations.map((item) => (
            <button key={item.request_id} type="button" onClick={() => openConversation(item)}
              className={`w-full border-b border-slate-100 p-4 text-left hover:bg-slate-50 ${active?.request_id === item.request_id ? "bg-blue-50" : ""}`}>
              <span className="block font-semibold text-slate-900">{item.creator.name}</span>
              <span className="block text-xs text-slate-500">@{item.creator.username}</span>
              <span className="mt-2 block truncate text-sm text-slate-600">{item.last_message || "Start your conversation"}</span>
            </button>
          ))}
        </aside>
        <div className={`flex min-h-[420px] flex-col ${!active ? "hidden md:flex" : ""}`}>
          {!active ? (
            <div className="flex flex-1 flex-col items-center justify-center p-8 text-center text-slate-500">
              <MessageCircle size={32} className="mb-3 text-blue-700" />
              <p className="font-semibold text-slate-800">Your collaboration chats</p>
              <p className="mt-1 text-sm">Choose a conversation to view messages.</p>
            </div>
          ) : (
            <>
              <div className="flex items-center gap-3 border-b border-slate-200 p-4">
                <button type="button" onClick={() => setActive(null)} className="md:hidden" aria-label="Back to conversations"><ArrowLeft size={18}/></button>
                <div><p className="font-semibold text-slate-900">{active.creator.name}</p><p className="text-xs text-slate-500">@{active.creator.username} · {active.creator.city}</p></div>
              </div>
              <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50 p-4">
                {messages.length === 0 && <p className="py-12 text-center text-sm text-slate-500">No messages yet. Say hello and start planning a collaboration.</p>}
                {messages.map((message) => (
                  <div key={message.id} className={`flex ${message.sender_id === active.creator.id ? "justify-start" : "justify-end"}`}>
                    <div className="max-w-[85%] rounded-2xl bg-white px-4 py-3 shadow-sm ring-1 ring-slate-200">
                      <p className="whitespace-pre-wrap break-words text-sm text-slate-800">{message.body}</p>
                      <p className="mt-1 text-right text-[10px] text-slate-400">{timeLabel(message.created_at)}</p>
                    </div>
                  </div>
                ))}
              </div>
              <form onSubmit={handleSend} className="flex gap-2 border-t border-slate-200 p-3">
                <label className="sr-only" htmlFor="chat-message">Write a message</label>
                <input id="chat-message" value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={2000} placeholder="Write a message…" className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"/>
                <button type="submit" disabled={!draft.trim() || sending} className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"><Send size={15}/><span className="hidden sm:inline">{sending ? "Sending…" : "Send"}</span></button>
              </form>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
