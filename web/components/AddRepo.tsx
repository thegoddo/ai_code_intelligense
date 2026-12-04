"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { call, getMessage, type RepoStatus } from "@/lib/api";
import styles from "./AddRepo.module.css";

export function AddRepo() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [repos, setRepos] = useState<string[]>([]);

  useEffect(() => {
    // If this fails, the form still explains the problem when it's used.
    call<string[]>("/repos").then(setRepos, () => {});
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setIsSending(true);
    try {
      const { repo } = await call<RepoStatus>("/repos", { url });
      router.push(`/${repo}`);
    } catch (problem) {
      setError(getMessage(problem));
    }
    setIsSending(false);
  }

  return (
    <div>
      <form className={styles.form} onSubmit={submit}>
        <label htmlFor="url">Link to a public GitHub repo</label>
        <div className={styles.row}>
          <input
            id="url"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://github.com/owner/name"
            aria-describedby="url-error"
            autoComplete="off"
            required
          />
          <button disabled={isSending}>{isSending ? "Opening…" : "Read repo"}</button>
        </div>
        <p id="url-error" role="alert">
          {error}
        </p>
      </form>

      {repos.length > 0 && (
        <nav className={styles.repos} aria-label="Repos that are ready">
          <p>Already read</p>
          <ul>
            {repos.map((repo) => (
              <li key={repo}>
                <Link href={`/${repo}`}>{repo}</Link>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </div>
  );
}
