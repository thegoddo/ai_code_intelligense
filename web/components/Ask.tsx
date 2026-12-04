"use client";

import { type FormEvent, useState } from "react";
import Markdown from "react-markdown";
import { type Answer, call, getMessage, type Line } from "@/lib/api";
import { findBestLine, findTerm, getLines } from "@/lib/cite";
import type { Focus } from "./Listing";
import styles from "./Panel.module.css";
import { Split } from "./Split";

type Exchange = {
  question: string;
  answer?: string;
  error?: string;
  lines: Line[];
  best?: Line; // Where the answer is in the code.
};

const STARTERS = [
  "What does this project do?",
  "Which file should I read first?",
  "How does it handle errors?",
];

export function Ask({ repo, isHidden }: { repo: string; isHidden: boolean }) {
  const [question, setQuestion] = useState("");
  const [exchanges, setExchanges] = useState<Exchange[]>([]);
  const [shown, setShown] = useState(0);
  const [focus, setFocus] = useState<Focus>();
  const isBusy = exchanges.some(({ answer, error }) => !answer && !error);

  async function ask(text: string) {
    const index = exchanges.length;
    setExchanges([...exchanges, { question: text, lines: [] }]);
    setShown(index);
    setQuestion("");

    let result: Partial<Exchange>;
    try {
      const reply = await call<Answer>(`/repos/${repo}/ask`, { question: text });
      const lines = getLines(reply);
      const best = findBestLine(reply.answer, lines);
      result = { answer: reply.answer, lines, best };
      setFocus(best && { file: best.file, line: best.number });
    } catch (problem) {
      result = { error: getMessage(problem) };
    }
    setExchanges((all) => all.map((item, at) => (at === index ? { ...item, ...result } : item)));
  }

  function show(index: number, line?: Line) {
    setShown(index);
    setFocus(line && { file: line.file, line: line.number, isClicked: true });
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (question.trim() && !isBusy) ask(question.trim());
  }

  return (
    <Split
      isHidden={isHidden}
      isBusy={isBusy}
      lines={exchanges[shown]?.lines ?? []}
      focus={focus}
    >
      <div className={styles.results} aria-live="polite">
        {exchanges.length === 0 && (
          <div className={styles.starters}>
            <h2>What do you want to know?</h2>
            {STARTERS.map((text) => (
              <button key={text} onClick={() => ask(text)}>
                {text}
              </button>
            ))}
          </div>
        )}
        {exchanges.map(({ question, answer, error, lines, best }, index) => (
          <article key={index} className={styles.result}>
            <h2>{question}</h2>
            {error && <p role="alert">{error}</p>}
            {!answer && !error && <p>Reading the code…</p>}
            {answer && (
              <Markdown
                components={{
                  // Names in an answer lead to their code.
                  code({ children }) {
                    const line = findTerm(String(children), lines, best);
                    if (!line) return <code>{children}</code>;
                    return (
                      <button className={styles.link} onClick={() => show(index, line)}>
                        <code>{children}</code>
                      </button>
                    );
                  },
                }}
              >
                {answer}
              </Markdown>
            )}
            {answer && index !== shown && (
              <button className={styles.link} onClick={() => show(index, best)}>
                Show the code for this answer
              </button>
            )}
          </article>
        ))}
      </div>
      <form className={styles.form} onSubmit={submit}>
        <label htmlFor="question">Your question</label>
        <div>
          <input
            id="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            autoComplete="off"
            required
          />
          <button disabled={isBusy}>Ask</button>
        </div>
      </form>
    </Split>
  );
}
