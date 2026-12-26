export type ReviewResult = {
  task_id?: string;
  title?: string;
  role?: string;
  provider?: string;
  status?: string;
  output?: string;
  error?: string;
  artifacts?: string[];
  duration_ms?: number;
};

export type ReviewRun = {
  run_id: string;
  project_id?: string;
  status?: string;
  created_at?: number;
  completed?: number;
  task_count?: number;
  attempts?: Record<string, number>;
  results?: ReviewResult[];
};

export function formatRunTimestamp(value: unknown): string {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    return "Date unavailable";
  }
  const date = new Date(value * 1000);
  if (!Number.isFinite(date.getTime())) return "Date unavailable";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function filterReviewRuns(runs: ReviewRun[], query: string, status = "All statuses"): ReviewRun[] {
  const normalized = query.trim().toLowerCase();
  return runs.filter((run) => {
    if (status !== "All statuses" && run.status !== status) return false;
    if (!normalized) return true;
    return [
      run.run_id,
      run.project_id ?? "",
      run.status ?? "",
      ...(run.results ?? []).flatMap((item) => [
        item.task_id ?? "",
        item.title ?? "",
        item.role ?? "",
        item.provider ?? "",
        item.status ?? "",
        item.output ?? "",
        item.error ?? "",
        ...(item.artifacts ?? []),
      ]),
    ].join(" ").toLowerCase().includes(normalized);
  });
}

export function summarizeReviewRun(run?: ReviewRun) {
  const results = run?.results ?? [];
  return {
    coding: results.filter((item) => item.role === "coding").length,
    testing: results.filter((item) => item.role === "testing").length,
    review: results.filter((item) => item.role === "review").length,
    artifacts: results.reduce((total, item) => total + (item.artifacts?.length ?? 0), 0),
    failed: results.filter((item) => item.status === "failed").length,
    blocked: results.filter((item) => item.status === "blocked").length,
  };
}
