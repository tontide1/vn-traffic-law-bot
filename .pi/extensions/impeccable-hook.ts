/**
 * Impeccable design-detector bridge for pi.
 *
 * `npx impeccable hooks on` only wires manifests for .claude/.codex/.cursor/.github/.grok/.gemini
 * (see `scripts/impeccable hooks status`), so pi gets the same automatic check here: after
 * `edit`/`write` on a UI source file inside the project, run the deterministic detector and append
 * its findings to the tool result the model reads.
 */
import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { promisify } from "node:util";
import type { ExtensionAPI, ExtensionContext, ToolResultEvent } from "@earendil-works/pi-coding-agent";

const run = promisify(execFile);
const LAUNCHER = path.join(".agents", "skills", "impeccable", "scripts", "impeccable");
const UI_SOURCE = /\.(?:css|scss|sass|less|html|htm|tsx|jsx|vue|svelte|astro|mdx)$/i;
const MAX_FINDINGS = 5;
const MAX_REMEMBERED = 500;
const TIMEOUT_MS = 5000;

interface Finding {
  antipattern: string;
  name: string;
  description: string;
  line: number;
}

export function isUiSource(filePath: string): boolean {
  return UI_SOURCE.test(filePath);
}

/** Findings for one file, or undefined when the detector cannot run (missing launcher, timeout, bad output). */
export async function detect(cwd: string, launcher: string, filePath: string): Promise<Finding[] | undefined> {
  if (!existsSync(launcher)) return undefined;
  const options = { cwd, timeout: TIMEOUT_MS, maxBuffer: 1 << 20, encoding: "utf8" as const };
  try {
    const { stdout } = await run(launcher, ["detect", "--json", filePath], options);
    return JSON.parse(stdout) as Finding[];
  } catch (error) {
    // Exit code 2 means findings, not failure; execFile rejects and keeps stdout on the error.
    const failed = error as { code?: number; stdout?: string };
    if (failed.code === 2 && failed.stdout) {
      try {
        return JSON.parse(failed.stdout) as Finding[];
      } catch {
        return undefined;
      }
    }
    return undefined;
  }
}

export function formatFindings(relPath: string, findings: Finding[]): string {
  const shown = findings.slice(0, MAX_FINDINGS).map((f) => `- L${f.line} [${f.antipattern}] ${f.name}: ${f.description}`);
  const hidden = findings.length - shown.length;
  return [
    `[impeccable] deterministic design findings in ${relPath} (${findings.length}):`,
    ...shown,
    hidden > 0 ? `…and ${hidden} more; run \`${LAUNCHER} detect ${relPath}\` for the full list.` : "",
    `Fix the real problems. For a finding that is intentional, persist the narrowest ignore (\`${LAUNCHER} hooks ignore-value <rule> "<value>" --reason "<evidence>"\`, see /impeccable hooks); otherwise say in your reply why it stays.`,
  ]
    .filter(Boolean)
    .join("\n");
}

export default function (pi: ExtensionAPI) {
  const reported = new Set<string>();

  pi.on("session_start", async () => {
    reported.clear();
  });

  pi.on("tool_result", async (event: ToolResultEvent, ctx: ExtensionContext) => {
    if (event.isError || (event.toolName !== "edit" && event.toolName !== "write")) return;
    const input = event.input as { path?: unknown };
    if (typeof input.path !== "string" || !isUiSource(input.path)) return;

    const launcher = path.join(ctx.cwd, LAUNCHER);
    const filePath = path.resolve(ctx.cwd, input.path);
    if (!filePath.startsWith(ctx.cwd + path.sep)) return; // only this project's files

    const findings = await detect(ctx.cwd, launcher, filePath);
    if (!findings?.length) return;

    const relPath = path.relative(ctx.cwd, filePath);
    const fresh = findings.filter((finding) => {
      const key = `${relPath}|${finding.antipattern}|${finding.line}`;
      if (reported.has(key)) return false;
      if (reported.size >= MAX_REMEMBERED) reported.clear();
      reported.add(key);
      return true;
    });
    if (!fresh.length) return;

    return { content: [...event.content, { type: "text" as const, text: formatFindings(relPath, fresh) }] };
  });
}
