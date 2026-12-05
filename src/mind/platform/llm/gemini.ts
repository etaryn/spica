/**
 * A second real model provider: Gemini through Google's Gen AI SDK, picked by config
 * (`models.provider`). Same contract as the Anthropic one: replies throw on a block, refusal or empty
 * text; structured calls ask for JSON against the zod schema and validate it. Gemini caches repeated
 * prompt prefixes on its own, so prompts keep their stable text first and the cache hits are reported.
 */
import type { GoogleGenAI } from "@google/genai";
import { z } from "zod";
import type { Config } from "@/mind/platform/config";
import type {
  ClassifyRequest,
  LLMProvider,
  ReplyRequest,
  StructuredModel,
  UsageSink,
} from "./types";
import { systemText } from "./types";

// The guard and crisis scripts quote insults and self-harm on purpose; the mind has its own guard.
const SAFETY = [
  "HARM_CATEGORY_HARASSMENT",
  "HARM_CATEGORY_HATE_SPEECH",
  "HARM_CATEGORY_SEXUALLY_EXPLICIT",
  "HARM_CATEGORY_DANGEROUS_CONTENT",
].map((category) => ({ category, threshold: "BLOCK_NONE" }));

const MIN_SERVER_DEADLINE_MS = 10_000;

const OK_FINISH = new Set(["STOP", "MAX_TOKENS", "FINISH_REASON_UNSPECIFIED", undefined]);

type Thinking = Config["models"]["reply_thinking"];

/** The minimal part of the SDK's response this provider reads. */
interface GenResponse {
  text?: string;
  candidates?: { finishReason?: string }[];
  promptFeedback?: { blockReason?: string };
  usageMetadata?: {
    promptTokenCount?: number;
    cachedContentTokenCount?: number;
    candidatesTokenCount?: number;
    thoughtsTokenCount?: number;
  };
}

export class GeminiProvider implements LLMProvider {
  constructor(
    private readonly client: Pick<GoogleGenAI, "models">,
    private readonly models: Config["models"],
    private readonly onUsage?: UsageSink,
  ) {}

  async generateReply({ userId, system, messages }: ReplyRequest): Promise<string> {
    const response = await this.call(
      this.models.reply,
      {
        systemInstruction: systemText(system),
        maxOutputTokens: this.models.reply_max_tokens,
        ...thinkingFor(this.models.reply_thinking),
      },
      messages.map((m) => ({
        role: m.role === "assistant" ? "model" : "user",
        parts: [{ text: m.content }],
      })),
      this.models.reply_timeout_ms,
      this.models.reply_max_retries,
    );
    this.report("reply", this.models.reply, response, userId);
    const text = readText(response, "reply model");
    if (!text.trim()) throw new Error("reply model returned empty text");
    return text;
  }

  async classifyJson<T>({
    purpose,
    userId,
    system,
    input,
    schema,
    timeoutMs,
    maxTokens,
    maxRetries = 0,
    model = "cheap",
    onUsage,
  }: ClassifyRequest<T>): Promise<T> {
    const modelId = this.modelIdFor(model);
    const response = await this.call(
      modelId,
      {
        systemInstruction: system,
        maxOutputTokens: maxTokens,
        responseMimeType: "application/json",
        responseJsonSchema: z.toJSONSchema(schema as z.ZodType, { target: "draft-7" }),
        ...thinkingFor(this.thinkingFor(model)),
      },
      [{ role: "user", parts: [{ text: input }] }],
      timeoutMs,
      maxRetries,
    );
    this.report(purpose, modelId, response, userId, onUsage);
    const text = readText(response, "classifier");
    // Thinking counts against the output cap, so a long think can cut the JSON off mid-object.
    if (response.candidates?.[0]?.finishReason === "MAX_TOKENS") {
      throw new Error("classifier output cut off at max tokens");
    }
    if (!text.trim()) throw new Error("classifier returned no parsed output");
    return schema.parse(parseJsonObject(text));
  }

  private async call(
    model: string,
    config: Record<string, unknown>,
    contents: unknown[],
    timeoutMs: number,
    maxRetries: number,
  ): Promise<GenResponse> {
    for (let attempt = 0; ; attempt++) {
      try {
        // Gemini rejects a server deadline under 10 s, and the crisis check, turn judge and guard
        // run on shorter ones; their own timeout is kept on our side by aborting.
        return (await this.client.models.generateContent({
          model,
          contents: contents as never,
          config: {
            ...config,
            safetySettings: SAFETY,
            httpOptions: { timeout: Math.max(timeoutMs, MIN_SERVER_DEADLINE_MS) },
            abortSignal: AbortSignal.timeout(timeoutMs),
          } as never,
        })) as GenResponse;
      } catch (e) {
        // Transport retries only, like the Anthropic SDK's: rate limits, overload, server errors.
        const status = (e as { status?: number }).status ?? 0;
        const timedOut = ["TimeoutError", "AbortError"].includes((e as Error).name);
        if (attempt >= maxRetries || !(timedOut || status === 429 || status >= 500)) throw e;
        // Doubling from 1 s, as the Anthropic SDK backs off; not tuned, so not in config.
        await new Promise((r) => setTimeout(r, 1000 * 2 ** attempt));
      }
    }
  }

  private thinkingFor(model: StructuredModel): Thinking {
    if (model === "judge") return this.models.judge_thinking;
    if (model === "labels") return this.models.labels_thinking;
    if (model === "user_mind") return this.models.user_mind_thinking;
    if (model === "core") return this.models.core_thinking;
    return this.models.structured_thinking;
  }

  private modelIdFor(model: StructuredModel): string {
    return this.models[model];
  }

  private report(
    purpose: string,
    model: string,
    response: GenResponse,
    userId?: string,
    extra?: UsageSink,
  ): void {
    if (!this.onUsage && !extra) return;
    const m = response.usageMetadata ?? {};
    const cached = m.cachedContentTokenCount ?? 0;
    const u = {
      purpose,
      model,
      ...(userId ? { user_id: userId } : {}),
      input_tokens: (m.promptTokenCount ?? 0) - cached,
      output_tokens: (m.candidatesTokenCount ?? 0) + (m.thoughtsTokenCount ?? 0),
      cache_read_input_tokens: cached,
      cache_creation_input_tokens: 0,
      cache_creation_1h_input_tokens: 0,
    };
    this.onUsage?.(u);
    extra?.(u);
  }
}

/** "disabled" asks for the least thinking the model allows; "adaptive" leaves it to the model. */
function thinkingFor(thinking: Thinking): Record<string, unknown> {
  return thinking === "disabled" ? { thinkingConfig: { thinkingLevel: "low" } } : {};
}

/**
 * JSON mode is not watertight on Gemini: now and then it writes "Here is the JSON…" around the
 * object. Read the outermost object out of the prose then; with none, fail plainly.
 */
export function parseJsonObject(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    const start = text.indexOf("{");
    const end = text.lastIndexOf("}");
    if (start >= 0 && end > start) {
      try {
        return JSON.parse(text.slice(start, end + 1));
      } catch {
        // fall through to the plain failure
      }
    }
    throw new Error(`classifier returned prose, not JSON: ${text.slice(0, 60)}`);
  }
}

function readText(response: GenResponse, who: string): string {
  const blocked = response.promptFeedback?.blockReason;
  if (blocked) throw new Error(`${who} blocked: ${blocked}`);
  const finish = response.candidates?.[0]?.finishReason;
  if (!OK_FINISH.has(finish)) throw new Error(`${who} refused: ${finish}`);
  return response.text ?? "";
}
