"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { motion, AnimatePresence, useReducedMotion } from "motion/react";
import { X, Send, Sparkles, Loader2 } from "lucide-react";
import { sendChatMessage, type ChatProduct, type ChatResponse } from "@/lib/api/chat";
import { formatPrice } from "@/lib/utils";

interface Msg {
  id: string;
  role: "user" | "assistant";
  text: string;
  products?: ChatProduct[];
  quickReplies?: string[];
  questions?: string[];
}

let msgId = 0;
const nextId = () => `m${++msgId}`;

const GREETING: Msg = {
  id: nextId(),
  role: "assistant",
  text: "Welcome to Qurashi. Tell me the occasion, mood, or note you're drawn to — I'll find the right piece or scent.",
  quickReplies: ["A gift for him", "Something for an evening out", "Fresh and light", "Show me bestsellers"],
};

export function ChatWidget() {
  const reduce = useReducedMotion();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<Msg[]>([GREETING]);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, sending, open]);

  async function send(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setInput("");
    setMessages((m) => [...m, { id: nextId(), role: "user", text: trimmed }]);
    setSending(true);
    try {
      const res: ChatResponse = await sendChatMessage(trimmed);
      setMessages((m) => [
        ...m,
        {
          id: nextId(),
          role: "assistant",
          text: res.message,
          products: res.products?.length ? res.products : undefined,
          quickReplies: res.quick_replies?.length ? res.quick_replies : undefined,
          questions: res.clarification_questions?.length ? res.clarification_questions : undefined,
        },
      ]);
    } catch {
      setMessages((m) => [
        ...m,
        {
          id: nextId(),
          role: "assistant",
          text: "I'm having trouble reaching the concierge right now — please try again in a moment, or browse the collection directly.",
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  return (
    <>
      {/* Floating button */}
      <motion.button
        onClick={() => setOpen((v) => !v)}
        aria-label={open ? "Close concierge" : "Open concierge"}
        className="fixed bottom-6 right-6 z-50 flex h-14 w-14 items-center justify-center rounded-full border border-primary/60 bg-background/90 text-primary shadow-[0_8px_30px_rgba(0,0,0,0.5)] backdrop-blur-md transition-colors hover:bg-primary hover:text-background"
        whileHover={reduce ? undefined : { scale: 1.06 }}
        whileTap={reduce ? undefined : { scale: 0.94 }}
        initial={reduce ? false : { opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 1, duration: 0.5 }}
      >
        {open ? <X className="h-5 w-5" /> : <Sparkles className="h-5 w-5" />}
      </motion.button>

      {/* Panel */}
      <AnimatePresence>
        {open && (
          <motion.div
            initial={reduce ? false : { opacity: 0, y: 24, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={reduce ? { opacity: 0 } : { opacity: 0, y: 16, scale: 0.98 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            className="fixed bottom-24 right-4 z-50 flex h-[560px] w-[calc(100vw-2rem)] max-w-sm flex-col overflow-hidden border border-border bg-background shadow-[0_24px_80px_rgba(0,0,0,0.6)] sm:right-6"
            role="dialog"
            aria-label="Qurashi concierge chat"
          >
            {/* Header */}
            <div className="flex items-center justify-between border-b border-border bg-surface px-5 py-4">
              <div>
                <p className="font-serif text-lg font-medium text-foreground">Qurashi</p>
                <p className="text-[10px] font-semibold uppercase tracking-[0.25em] text-primary">
                  Personal concierge
                </p>
              </div>
              <span className="flex items-center gap-2 text-[10px] uppercase tracking-[0.2em] text-success">
                <span className="h-1.5 w-1.5 rounded-full bg-success" /> Online
              </span>
            </div>

            {/* Messages */}
            <div ref={scrollRef} className="flex-1 space-y-5 overflow-y-auto px-4 py-5">
              {messages.map((m) => (
                <div key={m.id} className={m.role === "user" ? "flex justify-end" : "flex justify-start"}>
                  <div className={`max-w-[85%] ${m.role === "user" ? "order-2" : ""}`}>
                    <div
                      className={`px-4 py-3 text-sm leading-relaxed ${
                        m.role === "user"
                          ? "bg-primary text-background"
                          : "border border-border/70 bg-surface text-text-secondary"
                      }`}
                    >
                      {m.text}
                    </div>

                    {/* Product cards */}
                    {m.products && m.products.length > 0 && (
                      <div className="mt-3 space-y-3">
                        {m.products.map((p) => (
                          <Link
                            key={p.id}
                            href={`/products?q=${encodeURIComponent(p.name)}`}
                            className="group flex gap-3 border border-border/70 bg-surface p-3 transition-colors hover:border-primary/50"
                          >
                            <div className="relative h-16 w-14 shrink-0 overflow-hidden bg-surface-muted">
                              {p.image_url ? (
                                <Image src={p.image_url} alt={p.name} fill sizes="56px" className="object-cover" />
                              ) : (
                                <div className="flex h-full items-center justify-center font-serif text-lg text-primary/40">
                                  {p.name.charAt(0)}
                                </div>
                              )}
                            </div>
                            <div className="min-w-0 flex-1">
                              <p className="truncate text-[10px] font-semibold uppercase tracking-[0.2em] text-primary">
                                {p.brand || p.family}
                              </p>
                              <p className="mt-0.5 truncate font-serif text-sm text-foreground group-hover:text-primary">
                                {p.name}
                              </p>
                              <p className="mt-1 text-xs text-text-muted">{p.why}</p>
                              <p className="mt-1 text-sm font-medium text-secondary">
                                {formatPrice(p.price)} {p.currency && p.currency !== "USD" ? p.currency : ""}
                              </p>
                            </div>
                          </Link>
                        ))}
                      </div>
                    )}

                    {/* Quick replies + clarification questions */}
                    {((m.quickReplies?.length ?? 0) > 0 || (m.questions?.length ?? 0) > 0) && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {[...(m.questions ?? []), ...(m.quickReplies ?? [])].map((q) => (
                          <button
                            key={q}
                            onClick={() => send(q)}
                            disabled={sending}
                            className="border border-primary/40 px-3 py-1.5 text-[11px] text-primary transition-colors hover:bg-primary hover:text-background disabled:opacity-50"
                          >
                            {q}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {sending && (
                <div className="flex justify-start">
                  <div className="flex items-center gap-1.5 border border-border/70 bg-surface px-4 py-3">
                    {[0, 1, 2].map((i) => (
                      <motion.span
                        key={i}
                        className="h-1.5 w-1.5 rounded-full bg-primary"
                        animate={reduce ? undefined : { opacity: [0.3, 1, 0.3] }}
                        transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }}
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Input */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                send(input);
              }}
              className="flex items-center gap-2 border-t border-border bg-surface p-3"
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about a scent, gift, occasion…"
                maxLength={500}
                className="h-10 flex-1 border border-border bg-background px-3 text-sm text-foreground placeholder:text-text-muted focus:border-primary focus:outline-none"
                aria-label="Message the concierge"
              />
              <button
                type="submit"
                disabled={sending || !input.trim()}
                aria-label="Send message"
                className="flex h-10 w-10 items-center justify-center bg-primary text-background transition-colors hover:bg-secondary disabled:opacity-40"
              >
                {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              </button>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
