import { useEffect, useRef, useState } from "react";

import { Job, getJob } from "./api";

const POLL_INTERVAL_MS = 1000;

/** Polls a job by id until it reaches a terminal status (done/failed). */
export function useJobPolling(jobId: string | null) {
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!jobId) return;

    setJob(null);
    setError(null);

    const poll = async () => {
      try {
        const latest = await getJob(jobId);
        setJob(latest);
        if (latest.status === "done" || latest.status === "failed") {
          if (intervalRef.current) clearInterval(intervalRef.current);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
        if (intervalRef.current) clearInterval(intervalRef.current);
      }
    };

    poll();
    intervalRef.current = setInterval(poll, POLL_INTERVAL_MS);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [jobId]);

  return { job, error };
}
