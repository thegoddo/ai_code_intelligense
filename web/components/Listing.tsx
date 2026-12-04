import type { Finding, Line } from "@/lib/api";
import styles from "./Listing.module.css";

type Props = { lines: Line[]; findings?: Finding[]; className?: string };

export function getLineId(file: string, line: number) {
  return `line-${file}-${line}`;
}

/** Code on striped printer paper, with each problem circled and explained. */
export function Listing({ lines, findings = [], className = "" }: Props) {
  const files = [...new Set(lines.map((line) => line.file))];
  return (
    <div className={`${styles.paper} ${className}`}>
      <div className={styles.scroller} tabIndex={0} role="region" aria-label="Code">
        {files.map((file) => (
          <FileSection
            key={file}
            file={file}
            lines={lines.filter((line) => line.file === file)}
            findings={findings.filter((finding) => finding.file === file)}
          />
        ))}
      </div>
    </div>
  );
}

function FileSection({ file, lines, findings }: { file: string } & Required<Omit<Props, "className">>) {
  return (
    <section className={styles.file}>
      <h3 className={styles.name} id={getLineId(file, 0)}>
        {file}
      </h3>
      {lines.map((line, index) => {
        const notes = findings.filter((finding) => finding.line === line.number);
        const before = lines.slice(0, index).findLast((other) => other.number)?.number;
        const isGap = line.number && before && line.number > before + 1;
        const indent = line.text.length - line.text.trimStart().length;
        return (
          <div key={index}>
            {isGap && <div className={styles.gap}>⋮</div>}
            <div
              id={line.number ? getLineId(file, line.number) : undefined}
              className={`${styles.line} ${styles[line.kind]}`}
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
