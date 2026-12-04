"use client";

import { useEffect, useRef } from "react";
import type { Finding, Line } from "@/lib/api";
import styles from "./Listing.module.css";

/** The place to scroll to. Clicking makes a new one, so the same place works twice. */
export type Focus = { file: string; line: number | null; isClicked?: boolean };

type Props = {
  lines: Line[];
  findings?: Finding[];
  focus?: Focus;
  isFeeding?: boolean;
  className?: string;
};

/** Code on striped printer paper, with each problem circled and explained. */
export function Listing({ lines, findings = [], focus, isFeeding, className = "" }: Props) {
  const scroller = useRef<HTMLDivElement>(null);
  const files = [...new Set(lines.map((line) => line.file))];

  useEffect(() => {
    const line = scroller.current?.querySelector<HTMLElement>("[data-focus]");
    if (!focus || !line) return;
    // On a phone the code is further down the page, so only go there after a click.
    if (focus.isClicked) scroller.current!.scrollIntoView({ block: "nearest" });
    const top = line.offsetTop - scroller.current!.clientHeight / 3;
    scroller.current!.scrollTo({ top });
  }, [focus]);

  return (
    <div className={`${styles.paper} ${className}`} data-feeding={isFeeding || undefined}>
      <div ref={scroller} className={styles.scroller} tabIndex={0} role="region" aria-label="Code">
        {files.map((file) => (
          <FileSection
            key={file}
            file={file}
            lines={lines.filter((line) => line.file === file)}
            findings={findings.filter((finding) => finding.file === file)}
            focus={focus?.file === file ? focus.line : null}
          />
        ))}
      </div>
    </div>
  );
}

type FileProps = { file: string; lines: Line[]; findings: Finding[]; focus: number | null };

function FileSection({ file, lines, findings, focus }: FileProps) {
  return (
    <section className={styles.file}>
      <h3 className={styles.name}>{file}</h3>
      {lines.map((line, index) => {
        const notes = findings.filter((finding) => finding.line === line.number);
        const before = lines[index - 1]?.number;
        const isGap = line.number && before && line.number > before + 1;
        const indent = line.text.length - line.text.trimStart().length;
        return (
          <div key={index}>
            {isGap && <div className={styles.gap}>⋮</div>}
            <div
              className={`${styles.line} ${styles[line.kind]}`}
              data-focus={(line.number && line.number === focus) || undefined}
              data-bar={Math.floor(index / 3) % 2 === 0 || undefined}
            >
              <span className={styles.number}>{line.number}</span>
              <span className={styles.sign}>
                {line.kind === "added" ? "+" : line.kind === "removed" ? "-" : ""}
              </span>
              <code>
                {line.text.slice(0, indent)}
                <span className={notes.length ? styles.circled : undefined}>
                  {line.text.slice(indent)}
                </span>
              </code>
            </div>
            {notes.map((note) => (
              <div key={note.title} className={styles.note}>
                <strong>{note.title}</strong>
                {note.explanation && <p>{note.explanation}</p>}
                {note.fix && <p>Fix: {note.fix}</p>}
              </div>
            ))}
          </div>
        );
      })}
    </section>
  );
}
