import { AddRepo } from "@/components/AddRepo";
import { Listing } from "@/components/Listing";
import type { Line } from "@/lib/api";
import styles from "./page.module.css";

const FILE = "shop/sessions.py";

const EXAMPLE = `def open_session(token: str, max_age: int) -> Session:
    """Return the session for a token, unless it's too old."""
    session = sessions.get(token)
    if session is None:
        raise UnknownSession(token)

    age = time.time() - session.created_at
    if age < max_age:
        sessions.remove(token)
        raise SessionExpired(token)

    session.last_used = time.time()
    return session


def close_session(token: str) -> None:
    """Log someone out on this device."""
    sessions.remove(token)
    audit.record("session closed", token[:6])


def close_all_sessions(user: User) -> int:
    """Log someone out on every device."""
    tokens = sessions.find_by_user(user.id)
    for token in tokens:
        close_session(token)
    return len(tokens)`;

const LINES: Line[] = EXAMPLE.split("\n").map((text, index) => ({
  file: FILE,
  number: 18 + index,
  kind: "same",
  text,
}));

const FINDING = {
  file: FILE,
  line: 25,
  title: "This logs out new sessions and keeps old ones",
  explanation: "",
  fix: "use age > max_age",
};

export default function Home() {
  return (
    <main className={styles.page}>
      <div className={styles.intro}>
        <h1>Understand any codebase, and catch what’s wrong in it</h1>
        <p>
          Ask how a GitHub repo works, check its files for bugs, or get a pull request reviewed.
          Every answer comes with the code behind it.
        </p>
        <AddRepo />
      </div>
      <div className={styles.example}>
        <Listing lines={LINES} findings={[FINDING]} className={styles.sheet} />
      </div>
    </main>
  );
}
