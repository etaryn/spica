/**
 * Builds the real model provider config names (`models.provider`): Claude by default, Gemini as the
 * second option. Every real provider in the app and the eval tools comes from here.
 */
import Anthropic from "@anthropic-ai/sdk";
import { GoogleGenAI } from "@google/genai";
import type { Config } from "@/mind/platform/config";
import { AnthropicProvider } from "@/mind/platform/llm/anthropic";
import { GeminiProvider } from "@/mind/platform/llm/gemini";
import type { LLMProvider, UsageSink } from "@/mind/platform/llm/types";

export function realLlm(config: Config, onUsage?: UsageSink): LLMProvider {
  if (config.models.provider === "gemini") {
    const apiKey = process.env.GEMINI_API_KEY;
    if (!apiKey) throw new Error("GEMINI_API_KEY is not set");
    return new GeminiProvider(new GoogleGenAI({ apiKey }), config.models, onUsage);
  }
  return new AnthropicProvider(new Anthropic(), config.models, onUsage);
}
