/**
 * The Gemini provider against a fake client: what it sends, how it books usage (cache hits
 * included), and that a block, a refusal or an empty reply throws like the Anthropic provider.
 */
import { describe, expect, it } from "vitest";
import { z } from "zod";
import { loadConfig } from "@/mind/platform/config";
import { GeminiProvider, parseJsonObject } from "@/mind/platform/llm/gemini";
import type { LlmUsage } from "@/mind/platform/llm/types";

const models = loadConfig().models;

function fakeClient(response: object) {
  const calls: Record<string, unknown>[] = [];
  return {
    calls,
    client: {
      models: {
        generateContent: async (req: Record<string, unknown>) => {
          calls.push(req);
          return response;
        },
      },
    } as never,
  };
}

const usage = {
  promptTokenCount: 1000,
  cachedContentTokenCount: 800,
  candidatesTokenCount: 20,
  thoughtsTokenCount: 5,
};

describe("GeminiProvider", () => {
  it("sends the system prompt and maps assistant turns to model", async () => {
    const { client, calls } = fakeClient({
      text: "hey",
      candidates: [{ finishReason: "STOP" }],
      usageMetadata: usage,
    });
    const booked: LlmUsage[] = [];
    const p = new GeminiProvider(client, models, (u) => booked.push(u));
    const out = await p.generateReply({
      userId: "u1",
      system: [{ text: "values", cache: true }, { text: "" }, { text: "rest" }],
      messages: [
        { role: "user", content: "hi" },
        { role: "assistant", content: "yo" },
        { role: "user", content: "sup" },
      ],
    });
    expect(out).toBe("hey");
    const req = calls[0] as { contents: { role: string }[]; config: Record<string, unknown> };
    expect(req.config.systemInstruction).toBe("values\n\nrest");
    expect(req.contents.map((c) => c.role)).toEqual(["user", "model", "user"]);
    expect(booked[0]).toMatchObject({
      purpose: "reply",
      user_id: "u1",
      input_tokens: 200,
      cache_read_input_tokens: 800,
      output_tokens: 25,
    });
  });

  it("asks for JSON against the schema and validates it", async () => {
    const { client, calls } = fakeClient({
      text: '{"ok":true}',
      candidates: [{ finishReason: "STOP" }],
    });
    const p = new GeminiProvider(client, models);
    const out = await p.classifyJson({
      purpose: "t",
      system: "s",
      input: "i",
      schema: z.object({ ok: z.boolean() }),
      timeoutMs: 1000,
      maxTokens: 100,
    });
    expect(out).toEqual({ ok: true });
    const config = (calls[0] as { config: Record<string, unknown> }).config;
    expect(config.responseMimeType).toBe("application/json");
    expect(config.responseJsonSchema).toMatchObject({ type: "object" });
  });

  it("sends Gemini at least its 10 s minimum deadline but aborts at the caller's timeout", async () => {
    const { client, calls } = fakeClient({ text: "{}", candidates: [{ finishReason: "STOP" }] });
    const p = new GeminiProvider(client, models);
    await p.classifyJson({
      purpose: "crisis",
      system: "s",
      input: "i",
      schema: z.object({}),
      timeoutMs: 3000,
      maxTokens: 100,
    });
    const config = (calls[0] as { config: Record<string, unknown> }).config;
    expect(config.httpOptions).toEqual({ timeout: 10_000 });
    expect(config.abortSignal).toBeInstanceOf(AbortSignal);
  });

  it("reads the object out of prose around it, and fails plainly with none", () => {
    expect(parseJsonObject('Here is the JSON:\n```json\n{"relation":"new"}\n```')).toEqual({
      relation: "new",
    });
    expect(() => parseJsonObject("Here is the answer: new")).toThrow(/prose, not JSON/);
  });

  it("throws on a block, a refusal and empty text", async () => {
    const req = { system: [{ text: "s" }], messages: [{ role: "user" as const, content: "x" }] };
    const blocked = new GeminiProvider(
      fakeClient({ promptFeedback: { blockReason: "SAFETY" } }).client,
      models,
    );
    await expect(blocked.generateReply(req)).rejects.toThrow(/blocked/);
    const refused = new GeminiProvider(
      fakeClient({ text: "", candidates: [{ finishReason: "SAFETY" }] }).client,
      models,
    );
    await expect(refused.generateReply(req)).rejects.toThrow(/refused/);
    const empty = new GeminiProvider(
      fakeClient({ text: " ", candidates: [{ finishReason: "STOP" }] }).client,
      models,
    );
    await expect(empty.generateReply(req)).rejects.toThrow(/empty/);
  });
});
