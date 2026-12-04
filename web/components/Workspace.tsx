"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, call, getMessage, type RepoStatus } from "@/lib/api";
import { Ask } from "./Ask";
import { Check } from "./Check";
import styles from "./Workspace.module.css";

const TABS = ["Ask", "Find bugs", "Review a pull request"] as const;
const POLL_MS = 1500;

export function Workspace({ repo }: { repo: string }) {
  const [status, setStatus] = useState<RepoStatus>();
  const [error, setError] = useState("");
  const [isUnread, setIsUnread] = useState(false);
  const [tab, setTab] = useState<(typeof TABS)[number]>("Ask");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let isOpen = true;

    async function check() {
      try {
        const next = await call<RepoStatus>(`/repos/${repo}`);
        if (!isOpen) return;
        setStatus(next);
        setIsUnread(false);
        setError("");
        if (next.state === "indexing") timer = setTimeout(check, POLL_MS);
      } catch (problem) {
        if (!isOpen) return;
        const isMissing = problem instanceof ApiError && problem.status === 404;
        setStatus(undefined);
        setIsUnread(isMissing);
        setError(isMissing ? "This repo hasn’t been read yet." : getMessage(problem));
      }
    }

    check();
    return () => {
      isOpen = false;
      clearTimeout(timer);
    };
  }, [repo, attempt]);

  async function read() {
    try {
      await call("/repos", { url: `https://github.com/${repo}` });
      setAttempt((count) => count + 1);
    } catch (problem) {
      setError(getMessage(problem));
    }
  }

  const problem = error || status?.error;
  return (
    <div className={styles.page}>
      <title>{`${repo} | Code Intelligence`}</title>
      <header className={styles.header}>
        <Link href="/">All repos</Link>
        <h1>{repo}</h1>
        {status?.state === "ready" && (
          <nav aria-label="What to do">
            {TABS.map((name) => (
              <button key={name} aria-pressed={name === tab} onClick={() => setTab(name)}>
                {name}
              </button>
            ))}
          </nav>
        )}
      </header>

      {status?.state === "ready" ? (
        <>
          <Ask repo={repo} isHidden={tab !== "Ask"} />
          <Check repo={repo} kind="file" isHidden={tab !== "Find bugs"} />
          <Check repo={repo} kind="pull" isHidden={tab !== "Review a pull request"} />
        </>
      ) : (
        <main className={styles.waiting}>
          {problem ? (
            <>
              <h2 role="alert">{problem}</h2>
              {isUnread || status ? (
                <button onClick={read}>{isUnread ? "Read this repo" : "Try again"}</button>
              ) : (
                <button onClick={() => setAttempt(attempt + 1)}>Try again</button>
              )}
            </>
          ) : (
            status && <Progress status={status} />
          )}
        </main>
      )}
    </div>
  );
}

function Progress({ status: { done, total } }: { status: RepoStatus }) {
  return (
    <div role="status">
      <h2>{total ? `Read ${done} of ${total} pieces of code` : "Downloading the code"}</h2>
      <progress value={total ? done : undefined} max={total || undefined} />
      <p>This can take a few minutes. It pauses when Gemini’s free limit is reached.</p>
    </div>
  );
}
