/**
 * Lists the Gemini models this key can call, so the role overlay names real ids. Free: no
 * generation, only the model list.
 */
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY! });
const pager = await ai.models.list();
for await (const m of pager) {
  const actions = (m.supportedActions ?? []).join(",");
  if (actions.includes("generateContent")) console.log(m.name, "|", m.displayName, "|", actions);
}
