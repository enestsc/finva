import { motion } from "framer-motion";
import { Loader2, Sparkles } from "lucide-react";

interface TypingIndicatorProps {
  toolName: string;
}

export function TypingIndicator({ toolName }: TypingIndicatorProps) {
  return (
    <motion.div
      animate={{ opacity: 1, y: 0 }}
      className="flex gap-2"
      initial={{ opacity: 0, y: 8 }}
      transition={{ duration: 0.2 }}
    >
      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-purple-500/30 bg-purple-600/20">
        <Sparkles className="h-3 w-3 text-purple-400" />
      </div>
      <div className="rounded-2xl rounded-tl-sm border border-surface-border bg-white/5 px-4 py-3">
        <div className="mb-2 flex items-center gap-2 text-[11px] uppercase tracking-[0.18em] text-purple-300/80">
          <span className="h-1.5 w-1.5 rounded-full bg-purple-400" />
          Finva dusunuyor
        </div>
        <div className="flex items-center gap-2 text-sm text-surface-muted">
          <Loader2 className="h-4 w-4 animate-spin text-finva-400" />
          <span>{toolName} calisiyor...</span>
        </div>
        <div className="mt-3 flex gap-1">
          {[0, 1, 2].map((item) => (
            <motion.span
              animate={{ opacity: [0.3, 1, 0.3], y: [0, -2, 0] }}
              className="h-1.5 w-1.5 rounded-full bg-finva-400/80"
              key={item}
              transition={{ duration: 1.1, repeat: Infinity, delay: item * 0.15 }}
            />
          ))}
        </div>
      </div>
    </motion.div>
  );
}
