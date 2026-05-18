import { Loader2, Sparkles } from "lucide-react";

interface TypingIndicatorProps {
  toolName: string;
}

export function TypingIndicator({ toolName }: TypingIndicatorProps) {
  return (
    <div className="flex gap-2">
      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-purple-500/30 bg-purple-600/20">
        <Sparkles className="h-3 w-3 text-purple-400" />
      </div>
      <div className="rounded-xl rounded-tl-sm border border-surface-border bg-white/5 px-4 py-3">
        <div className="flex items-center gap-2 text-sm text-surface-muted">
          <Loader2 className="h-4 w-4 animate-spin text-finva-400" />
          <span>{toolName} calisiyor...</span>
        </div>
      </div>
    </div>
  );
}
