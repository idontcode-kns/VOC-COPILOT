"use client";

import { useMutation } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { ProductGate } from "@/components/ProductGate";
import { ReviewCard } from "@/components/ReviewCard";
import { Badge, Button, Card, PageHeader, Skeleton } from "@/components/ui";
import { api } from "@/lib/api";
import type { CopilotChatResponse } from "@/types/api";

type Message =
  | { id: number; role: "user"; text: string }
  | { id: number; role: "assistant"; data: CopilotChatResponse }
  | { id: number; role: "error"; text: string };

const SUGGESTIONS = [
  "What are users complaining about most?",
  "Which problems are growing fastest?",
  "What changed after the latest product event?",
  "Show evidence for performance complaints.",
  "Compare Copilot feedback across sources.",
  "Which issue should I investigate further?",
];

function AssistantMessage({ data }: { data: CopilotChatResponse }) {
  return (
    <Card className="space-y-4 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={data.ai_used ? "accent" : "neutral"}>
          {data.ai_used ? "AI summary of database results" : "Direct database readout (no AI)"}
        </Badge>
        {data.insufficient_evidence && <Badge tone="warn">Insufficient evidence</Badge>}
      </div>

      <section>
        <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Answer</h3>
        <p className="mt-1 text-sm leading-relaxed">{data.answer}</p>
      </section>

      {data.key_findings.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Key findings</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">
            {data.key_findings.map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
        </section>
      )}

      {data.evidence.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">
            Evidence ({data.evidence.length} review{data.evidence.length === 1 ? "" : "s"})
          </h3>
          <div className="mt-2 space-y-3">
            {data.evidence.map((r) => (
              <ReviewCard key={r.id} review={r} compact />
            ))}
          </div>
        </section>
      )}

      {data.sources.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Sources</h3>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {data.sources.map((s) => (
              <Badge key={s} tone="accent">
                {s}
              </Badge>
            ))}
          </div>
        </section>
      )}

      {data.limitations.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Limitations</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-muted">
            {data.limitations.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </section>
      )}

      {data.tools_used.length > 0 && (
        <p className="text-xs text-muted">Tools used: {data.tools_used.join(", ")}</p>
      )}
    </Card>
  );
}

function Chat({ slug }: { slug: string }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const nextId = useRef(1);
  const bottom = useRef<HTMLDivElement | null>(null);

  const chat = useMutation({
    mutationFn: (message: string) => api.copilot(message, slug),
    onSuccess: (data) =>
      setMessages((m) => [...m, { id: nextId.current++, role: "assistant", data }]),
    onError: (error: Error) =>
      setMessages((m) => [...m, { id: nextId.current++, role: "error", text: error.message }]),
  });

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, chat.isPending]);

  const send = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || chat.isPending) return;
    setMessages((m) => [...m, { id: nextId.current++, role: "user", text: trimmed }]);
    setInput("");
    chat.mutate(trimmed);
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    send(input);
  };

  return (
    <>
      <PageHeader
        title="PM copilot"
        description="Ask about customer feedback. Numbers come from database queries and evidence cards are real reviews; the AI only summarizes what was retrieved."
      />

      <div className="space-y-4">
        {messages.length === 0 && (
          <Card className="p-4">
            <p className="text-sm font-medium">Try a question</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => send(s)}
                  className="rounded-full border border-line bg-surface px-3 py-1.5 text-xs hover:border-accent hover:text-accent"
                >
                  {s}
                </button>
              ))}
            </div>
          </Card>
        )}

        {messages.map((m) => {
          if (m.role === "user") {
            return (
              <div key={m.id} className="flex justify-end">
                <div className="max-w-xl rounded-lg bg-accent px-4 py-2 text-sm text-white dark:text-slate-900">
                  {m.text}
                </div>
              </div>
            );
          }
          if (m.role === "error") {
            return (
              <div key={m.id} className="rounded-lg border border-neg/40 bg-neg/10 px-4 py-3 text-sm">
                {m.text}
              </div>
            );
          }
          return <AssistantMessage key={m.id} data={m.data} />;
        })}

        {chat.isPending && (
          <div className="space-y-2">
            <Skeleton className="h-5 w-48" />
            <Skeleton className="h-24" />
          </div>
        )}
        <div ref={bottom} />
      </div>

      <form onSubmit={submit} className="sticky bottom-4 mt-6 flex gap-2 rounded-lg border border-line bg-surface p-2 shadow">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          maxLength={1000}
          placeholder="Ask about complaints, trends, sources or events…"
          className="flex-1 bg-transparent px-2 py-1.5 text-sm text-fg focus:outline-none"
        />
        <Button type="submit" disabled={chat.isPending || !input.trim()}>
          <Send className="h-4 w-4" /> Send
        </Button>
      </form>
    </>
  );
}

export default function CopilotPage() {
  return <ProductGate>{(slug) => <Chat slug={slug} />}</ProductGate>;
}