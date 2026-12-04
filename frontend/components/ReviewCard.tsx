import clsx from "clsx";
import { ExternalLink, Star } from "lucide-react";
import Link from "next/link";

import { Badge, SentimentBadge, SeverityBadge } from "@/components/ui";
import { formatDate, isHttpUrl, sourceLabel, titleCase } from "@/lib/format";
import type { ReviewOut } from "@/types/api";

function Stars({ rating }: { rating: number | null }) {
  if (!rating) return null;
  return (
    <span className="inline-flex items-center gap-0.5" aria-label={`${rating} out of 5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <Star
          key={n}
          className={clsx(
            "h-3 w-3",
            n <= rating ? "fill-warn text-warn" : "text-line",
          )}
        />
      ))}
    </span>
  );
}

export function ReviewCard({ review, compact = false }: { review: ReviewOut; compact?: boolean }) {
  const hasLink = !review.is_demo && isHttpUrl(review.source_url);
  return (
    <article className="rounded-lg border border-line bg-surface p-4">
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
        <Badge tone="accent">{sourceLabel(review.source)}</Badge>
        <Stars rating={review.rating} />
        <span>{formatDate(review.published_at)}</span>
        {review.platform && <span>· {review.platform}</span>}
        {review.version && <span>· v{review.version}</span>}
        {review.language !== "en" && <span>· {review.language.toUpperCase()}</span>}
        {review.is_demo && <Badge tone="warn">Synthetic demo</Badge>}
      </div>
      {review.title && <h4 className="mt-2 text-sm font-semibold">{review.title}</h4>}
      <p className={clsx("mt-2 whitespace-pre-line text-sm leading-relaxed", compact && "line-clamp-3")}>
        {review.text}
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <SentimentBadge sentiment={review.sentiment} />
        {review.theme && <Badge>{titleCase(review.theme)}</Badge>}
        <SeverityBadge severity={review.severity} />
        {review.problem && (
          <Link
            href={`/reviews?problem=${encodeURIComponent(review.problem)}`}
            className="max-w-full truncate rounded bg-subtle px-1.5 py-0.5 text-xs text-muted hover:text-fg"
            title="Other reviews that support the same problem"
          >
            Supports problem: {review.problem}
          </Link>
        )}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
        {hasLink ? (
          <a
            href={review.source_url as string}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 font-medium text-accent hover:underline"
          >
            Open original source <ExternalLink className="h-3 w-3" />
          </a>
        ) : (
          <span>{review.is_demo ? "Demo record: no real source link" : "No source link available"}</span>
        )}
        {review.confidence !== null && (
          <span title="How sure the classifier is about this one label. Not the same as evidence strength.">
            Classifier confidence {review.confidence.toFixed(2)}
          </span>
        )}
      </div>
    </article>
  );
}