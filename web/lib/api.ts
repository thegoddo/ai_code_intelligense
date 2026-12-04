const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export type RepoStatus = {
  repo: string;
  state: "indexing" | "ready" | "failed";
  done: number;
  total: number;
  error: string;
};

export type Source = { file: string; start_line: number; end_line: number; text: string };
export type Answer = { answer: string; sources: Source[] };

export type Finding = {
  file: string;
  line: number;
  title: string;
  explanation: string;
  fix: string;
};

export type Line = {
  file: string;
  number: number | null;
  kind: "same" | "added" | "removed";
  text: string;
};

export type Review = { findings: Finding[]; lines: Line[] };

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

/** Call the backend. Sending a body makes it a POST request. */
export async function call<T>(path: string, body?: object): Promise<T> {
  let response: Response;
  try {
    response = await fetch(API_URL + path, {
      method: body ? "POST" : "GET",
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new ApiError("The backend isn't answering. Start it, then try again.", 0);
  }

  const data = await response.json().catch(() => null);
  if (response.ok) return data;
  const detail = typeof data?.detail === "string" ? data.detail : "Check what you entered.";
  throw new ApiError(response.status < 500 || data ? detail : "The backend failed.", response.status);
}

export function getMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Try again.";
}
