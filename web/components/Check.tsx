"use client";

import { type FormEvent, useEffect, useState } from "react";
import { call, getMessage, type Review } from "@/lib/api";
import type { Focus } from "./Listing";
import styles from "./Panel.module.css";
import { Split } from "./Split";

type Props = { repo: string; kind: "file" | "pull"; isHidden: boolean };

const TEXT = {
  file: {
    title: "Which file should be checked?",
    help: "Likely bugs are checked twice, then marked on the code.",
    label: "File",
    button: "Find bugs",
  },
  pull: {
    title: "Which pull request should be reviewed?",
    help: "Use the number after “pull” in its GitHub link. Only its changes are reviewed.",
    label: "Pull request number",
    button: "Review",
  },
};

/** Finds bugs in a file or in a pull request. */
export function Check({ repo, kind, isHidden }: Props) {
  const text = TEXT[kind];
  const [target, setTarget] = useState("");
  const [files, setFiles] = useState<string[]>([]);
  const [review, setReview] = useState<Review>();
  const [focus, setFocus] = useState<Focus>();
  const [error, setError] = useState("");
  const [isBusy, setIsBusy] = useState(false);

  useEffect(() => {
    // Without the list, people can still type a file name.
    if (kind === "file") call<string[]>(`/repos/${repo}/files`).then(setFiles, () => {});
  }, [repo, kind]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setIsBusy(true);
    setError("");
    setReview(undefined);
    try {
      const next =
        kind === "file"
          ? await call<Review>(`/repos/${repo}/bugs`, { file: target })
          : await call<Review>(`/repos/${repo}/pulls/${target}/review`, {});
      setReview(next);
      setFocus(next.findings[0] && { file: next.findings[0].file, line: next.findings[0].line });
    } catch (problem) {
      setError(getMessage(problem));
    }
    setIsBusy(false);
  }

  return (
    <Split
      isHidden={isHidden}
      isBusy={isBusy}
      lines={review?.lines ?? []}
      findings={review?.findings}
      focus={focus}
    >
      <form className={styles.form} onSubmit={submit}>
        <h2>{text.title}</h2>
        <p>{text.help}</p>
        <label htmlFor={kind}>{text.label}</label>
        <div>
          <input
            id={kind}
            value={target}
            onChange={(event) => setTarget(event.target.value)}
            list={kind === "file" ? "files" : undefined}
            inputMode={kind === "file" ? "text" : "numeric"}
            pattern={kind === "file" ? undefined : "[1-9][0-9]*"}
            title={kind === "file" ? undefined : "A number, such as 12"}
            autoComplete="off"
            required
          />
          <button disabled={isBusy}>{text.button}</button>
        </div>
        <datalist id={kind === "file" ? "files" : undefined}>
          {files.map((file) => (
            <option key={file} value={file} />
          ))}
        </datalist>
      </form>

      <div className={styles.results} aria-live="polite">
        {isBusy && <p>Reading the code…</p>}
        {error && <p role="alert">{error}</p>}
        {review?.findings.length === 0 && (
          <article className={styles.result}>
            <h2>No likely bugs found</h2>
            <p>That doesn’t prove there are none.</p>
          </article>
        )}
        {review?.findings.map((finding, index) => (
          <article key={index} className={styles.result}>
            <h2>{finding.title}</h2>
            <button
              className={styles.link}
              onClick={() =>
                setFocus({ file: finding.file, line: finding.line, isClicked: true })
              }
            >
              <code>
                {finding.file}:{finding.line}
              </code>
            </button>
          </article>
        ))}
      </div>
    </Split>
  );
}
