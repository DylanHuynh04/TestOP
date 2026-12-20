import React, { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Loader2, MessageSquarePlus, RotateCw, Send } from "lucide-react";
import { EmptyView, ErrorView, Skeleton } from "../components/StateViews";
import { Button } from "../components/ui/Button";
import { MarkdownMessage } from "../components/ui/MarkdownMessage";
import { useToast } from "../components/ui/Toast";
import { api } from "../services/api";

const SUGGESTED_QUESTIONS = [
  "How do I add a YouTube video?",
  "How do I create a broadcast to send scheduled dashboard snapshots?",
  "What AI tools are available in the portal?",
  "How do I pay by purchase order or invoice?",
];

export const ChatPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [lastFailedQuestion, setLastFailedQuestion] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const conversationsQuery = useQuery({
    queryKey: ["conversations"],
    queryFn: api.listConversations,
  });

  const selectedId = activeId ?? conversationsQuery.data?.[0]?.id ?? null;

  const messagesQuery = useQuery({
    queryKey: ["messages", selectedId],
    queryFn: () => api.listMessages(selectedId!),
    enabled: Boolean(selectedId),
  });

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messagesQuery.data?.length]);

  const createConvMutation = useMutation({
    mutationFn: () => api.createConversation("New OptiBot Chat"),
    onSuccess: (conv) => {
      void queryClient.invalidateQueries({ queryKey: ["conversations"] });
      setActiveId(conv.id);
      setLastFailedQuestion(null);
      textareaRef.current?.focus();
    },
    onError: () => {
      notify("error", "Could not create conversation. Check backend gateway health.");
    },
  });

  const sendMutation = useMutation({
    mutationFn: async (question: string) => {
      let convId = selectedId;
      if (!convId) {
        const created = await api.createConversation(question.slice(0, 60));
        convId = created.id;
        setActiveId(convId);
        await queryClient.invalidateQueries({ queryKey: ["conversations"] });
      }
      const res = await api.sendMessage(convId, question);
      return { convId, res };
    },
    onSuccess: ({ convId }) => {
      setDraft("");
      setLastFailedQuestion(null);
      void queryClient.invalidateQueries({ queryKey: ["messages", convId] });
      void queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (_err, question) => {
      setLastFailedQuestion(question);
      notify(
        "error",
        "Failed to send message. Ensure PostgreSQL is running and GEMINI_API_KEY / OPENAI_API_KEY is set."
      );
    },
  });

  const submitQuestion = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sendMutation.isPending) return;
    sendMutation.mutate(trimmed);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submitQuestion(draft);
    }
  };

  const messages = messagesQuery.data ?? [];

  return (
    <div className="grid gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
      {/* Conversation rail */}
      <aside className="flex flex-col rounded-panel border border-line bg-surface">
        <div className="flex items-center justify-between border-b border-line px-3.5 py-3">
          <h2 className="text-xs font-semibold text-ink-secondary">Conversations</h2>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => createConvMutation.mutate()}
            loading={createConvMutation.isPending}
            leftIcon={<MessageSquarePlus className="h-3.5 w-3.5" />}
          >
            New
          </Button>
        </div>
        <div className="max-h-56 overflow-y-auto p-2 lg:max-h-[calc(100vh-220px)]">
          {conversationsQuery.isLoading ? (
            <div className="space-y-2 p-1.5">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          ) : conversationsQuery.isError ? (
            <p className="px-2 py-3 text-xs text-rose-700">Unable to load history.</p>
          ) : (conversationsQuery.data?.length ?? 0) === 0 ? (
            <p className="px-2 py-4 text-xs text-ink-muted">No conversations yet.</p>
          ) : (
            <ul className="space-y-0.5">
              {conversationsQuery.data?.map((conv) => (
                <li key={conv.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setActiveId(conv.id);
                      setLastFailedQuestion(null);
                    }}
                    className={`w-full truncate rounded-control px-2.5 py-2 text-left text-[13px] transition-colors ${
                      selectedId === conv.id
                        ? "bg-accent-soft font-medium text-accent"
                        : "text-ink-secondary hover:bg-surface-subtle hover:text-ink"
                    }`}
                  >
                    {conv.title}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>

      {/* Main chat workspace */}
      <section className="flex min-h-[540px] flex-col overflow-hidden rounded-panel border border-line bg-surface lg:h-[calc(100vh-140px)]">
        {/* Scrollable transcript */}
        <div className="flex-1 overflow-y-auto px-4 py-5 sm:px-6">
          {messagesQuery.isLoading ? (
            <div className="space-y-4">
              <Skeleton className="ml-auto h-10 w-2/3" />
              <Skeleton className="h-24 w-4/5" />
            </div>
          ) : messagesQuery.isError ? (
            <ErrorView
              title="Could not load messages"
              message="Failed to fetch conversation messages from the Node.js gateway."
              onRetry={() => void messagesQuery.refetch()}
            />
          ) : messages.length === 0 ? (
            <div className="mx-auto flex h-full max-w-xl flex-col justify-center py-6">
              <EmptyView
                title="Ask OptiBot a support question"
                subtitle="Answers are grounded strictly in synced Help Center Markdown and cite up to 3 Article URLs."
              />
              <div className="mt-5">
                <p className="mb-2 text-xs font-medium text-ink-secondary">Suggested questions</p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {SUGGESTED_QUESTIONS.map((q) => (
                    <button
                      key={q}
                      type="button"
                      onClick={() => submitQuestion(q)}
                      disabled={sendMutation.isPending}
                      className="rounded-control border border-line bg-surface px-3 py-2.5 text-left text-xs text-ink-secondary transition-colors hover:border-line-strong hover:bg-surface-subtle hover:text-ink disabled:opacity-50"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-6">
              {messages.map((msg) => {
                const isUser = msg.role === "USER";
                return (
                  <article
                    key={msg.id}
                    className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}
                  >
                    <div className="mb-1 flex items-center gap-2 text-[11px] text-ink-muted">
                      <span className="font-medium text-ink-secondary">
                        {isUser ? "You" : "OptiBot"}
                      </span>
                      <span className="tabular-nums">
                        {new Date(msg.createdAt).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </span>
                    </div>

                    {isUser ? (
                      <div className="max-w-[85%] rounded-panel bg-accent px-4 py-2.5 text-sm leading-relaxed text-white">
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      </div>
                    ) : (
                      <div className="w-full max-w-[92%] rounded-panel border border-line bg-surface-subtle/35 px-4 py-3.5">
                        <MarkdownMessage content={msg.content} />
                        {msg.citations.length > 0 && (
                          <div className="mt-3.5 border-t border-line pt-2.5">
                            <p className="mb-1.5 text-[11px] font-medium text-ink-secondary">
                              Sources ({msg.citations.length})
                            </p>
                            <ul className="space-y-1">
                              {msg.citations.map((c) => (
                                <li key={c.url}>
                                  <a
                                    href={c.url}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="inline-flex max-w-full items-center gap-1.5 text-xs text-accent hover:text-accent-hover hover:underline"
                                  >
                                    <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                                    <span className="truncate">{c.title || c.url}</span>
                                  </a>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    )}
                  </article>
                );
              })}

              {sendMutation.isPending && (
                <div className="flex items-center gap-2 text-xs text-ink-secondary">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-accent" aria-hidden="true" />
                  <span>Searching documentation…</span>
                </div>
              )}

              {lastFailedQuestion && !sendMutation.isPending && (
                <ErrorView
                  title="Message failed to send"
                  message="Could not generate a reply from the AI service."
                  onRetry={() => submitQuestion(lastFailedQuestion)}
                />
              )}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        {/* Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitQuestion(draft);
          }}
          className="border-t border-line bg-surface p-3 sm:p-4"
        >
          <div className="mx-auto flex max-w-3xl items-end gap-2">
            <label htmlFor="chat-composer" className="sr-only">
              Ask OptiBot a question
            </label>
            <textarea
              id="chat-composer"
              ref={textareaRef}
              rows={1}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask OptiBot a question… (Enter to send, Shift+Enter for new line)"
              className="max-h-32 min-h-[40px] flex-1 resize-y rounded-control border border-line-strong bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
            />
            {lastFailedQuestion && !draft.trim() ? (
              <Button
                type="button"
                variant="secondary"
                onClick={() => submitQuestion(lastFailedQuestion)}
                leftIcon={<RotateCw className="h-3.5 w-3.5" />}
              >
                Retry
              </Button>
            ) : (
              <Button
                type="submit"
                disabled={!draft.trim() || sendMutation.isPending}
                loading={sendMutation.isPending}
                leftIcon={<Send className="h-3.5 w-3.5" />}
              >
                Send
              </Button>
            )}
          </div>
        </form>
      </section>
    </div>
  );
};
