import { Button } from "@/components/ui";
import { formatNumber } from "@/lib/format";
import type { PageMeta } from "@/types/api";

export function Pagination({ meta, onPage }: { meta: PageMeta; onPage: (page: number) => void }) {
  if (meta.total === 0) return null;
  return (
    <div className="mt-4 flex items-center justify-between text-sm text-muted">
      <span>
        Page {meta.page} of {Math.max(1, meta.pages)} · {formatNumber(meta.total)} results
      </span>
      <div className="flex gap-2">
        <Button variant="ghost" disabled={meta.page <= 1} onClick={() => onPage(meta.page - 1)}>
          Previous
        </Button>
        <Button
          variant="ghost"
          disabled={meta.page >= meta.pages}
          onClick={() => onPage(meta.page + 1)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}