import React, { createContext, useCallback, useContext, useState } from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

type ToastKind = "success" | "error" | "info" | "warning";

interface ToastItem {
  id: number;
  kind: ToastKind;
  message: string;
}

interface ToastContextValue {
  notify: (kind: ToastKind, message: string) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export const useToast = (): ToastContextValue => {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used within ToastProvider");
  return ctx;
};

const KIND_STYLES: Record<ToastKind, { border: string; icon: React.ReactNode }> = {
  success: {
    border: "border-emerald-200 bg-surface text-ink",
    icon: <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />,
  },
  error: {
    border: "border-rose-200 bg-surface text-ink",
    icon: <AlertCircle className="h-4 w-4 shrink-0 text-rose-700" />,
  },
  warning: {
    border: "border-amber-200 bg-surface text-ink",
    icon: <AlertCircle className="h-4 w-4 shrink-0 text-amber-700" />,
  },
  info: {
    border: "border-sky-200 bg-surface text-ink",
    icon: <Info className="h-4 w-4 shrink-0 text-sky-700" />,
  },
};

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [items, setItems] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: number) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const notify = useCallback(
    (kind: ToastKind, message: string) => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setItems((prev) => [...prev.slice(-3), { id, kind, message }]);
      window.setTimeout(() => dismiss(id), 4500);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2 px-4 sm:px-0"
      >
        {items.map((item) => {
          const style = KIND_STYLES[item.kind];
          return (
            <div
              key={item.id}
              className={`pointer-events-auto flex items-start gap-2.5 rounded-panel border px-3.5 py-2.5 text-sm shadow-md ${style.border}`}
            >
              <span className="mt-0.5">{style.icon}</span>
              <span className="flex-1 text-xs leading-5 text-ink">{item.message}</span>
              <button
                type="button"
                onClick={() => dismiss(item.id)}
                aria-label="Dismiss notification"
                className="text-ink-muted hover:text-ink"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
};

