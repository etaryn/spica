/**
 * The real-provider switch: the default config builds Claude, Gemini needs its key, and every
 * Gemini overlay file still loads against the config schema.
 */
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import { loadConfig } from "@/mind/platform/config";
import { AnthropicProvider } from "@/mind/platform/llm/anthropic";
import { GeminiProvider } from "@/mind/platform/llm/gemini";
import { realLlm } from "@/runtime/llm";

const overlays = readdirSync("config").filter((f) => /^gemini.*\.json$/.test(f));
const key = process.env.GEMINI_API_KEY;

afterEach(() => {
  if (key === undefined) delete process.env.GEMINI_API_KEY;
  else process.env.GEMINI_API_KEY = key;
});

describe("realLlm", () => {
  it("builds Claude by default", () => {
    expect(realLlm(loadConfig())).toBeInstanceOf(AnthropicProvider);
  });

  it("builds Gemini from the overlay, and refuses without its key", () => {
    const config = loadConfig(JSON.parse(readFileSync("config/gemini.json", "utf8")));
    process.env.GEMINI_API_KEY = "test-key";
    expect(realLlm(config)).toBeInstanceOf(GeminiProvider);
    delete process.env.GEMINI_API_KEY;
    expect(() => realLlm(config)).toThrow(/GEMINI_API_KEY/);
  });

  it.each(overlays)("%s loads against the config schema", (file) => {
    const config = loadConfig(JSON.parse(readFileSync(path.join("config", file), "utf8")));
    expect(config.models.provider).toBe("gemini");
  });
});
