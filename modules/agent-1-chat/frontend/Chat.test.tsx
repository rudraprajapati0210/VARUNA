// @vitest-environment jsdom
import React from "react";
import { expect, it, vi, afterEach } from "vitest";
import {
  render,
  screen,
  fireEvent,
  cleanup,
  waitFor,
} from "@testing-library/react";
import { VarunaChat, streamEvents } from "./Chat";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
it("renders streamed evidence, dispatches commands and retains the session", async () => {
  const command = vi.fn();
  const result = {
    conversation_id: "session",
    language: "en",
    text: "**Rain** 12 mm <script>bad()</script>",
    cards: [{ label: "fixture", values: { raw: 12 }, unit: "mm" }],
    citations: [{ title: "fixture reference" }],
    followups: ["Again"],
  };
  const stream = [
    ["tool.started", { name: "get_weather" }],
    ["globe.command", { action: "fly_to" }],
    ["message.delta", { text: "Rain" }],
    ["done", result],
  ]
    .map(([k, v]) => "event: " + k + "\ndata: " + JSON.stringify(v) + "\n\n")
    .join("");
  const fetcher = vi.fn(
    async (_url: string, _opts: RequestInit) => new Response(stream),
  );
  vi.stubGlobal("fetch", fetcher);
  render(<VarunaChat onCommand={command} />);
  fireEvent.click(screen.getByText("Compare rainfall in Gujarat"));
  await screen.findByText("Again");
  expect(command).toHaveBeenCalledOnce();
  expect(document.querySelector("script")).toBeNull();
  expect(screen.getByText("12 mm", { selector: "b" })).toBeTruthy();
  fireEvent.click(screen.getByText("Again"));
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  expect(
    JSON.parse(String(fetcher.mock.calls[1][1].body)).conversation_id,
  ).toBe("session");
});
it("handles split UTF-8 and CRLF", async () => {
  const bytes = new TextEncoder().encode(
    'event: done\r\ndata: {"text":"ગુજરાત"}\r\n\r\n',
  );
  const res = new Response(
    new ReadableStream({
      start(c) {
        for (const b of bytes) c.enqueue(Uint8Array.of(b));
        c.close();
      },
    }),
  );
  const emit = vi.fn();
  await streamEvents(res, emit);
  expect(emit).toHaveBeenCalledWith("done", { text: "ગુજરાત" });
});
it("can abort an in-flight turn", async () => {
  vi.stubGlobal(
    "fetch",
    (_url: string, opts: RequestInit) =>
      new Promise((_, reject) =>
        opts.signal?.addEventListener("abort", () => reject(Error())),
      ),
  );
  render(<VarunaChat />);
  fireEvent.click(screen.getByText("Compare rainfall in Gujarat"));
  fireEvent.click(await screen.findByTitle("Cancel"));
  expect(await screen.findByText("Generation cancelled.")).toBeTruthy();
});
