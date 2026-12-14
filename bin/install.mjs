#!/usr/bin/env node
/**
 * CWOS Writing System — zero-dependency cross-agent npx skill installer.
 * Supports Codex, Claude Code, Antigravity, WorkBuddy, CodeBuddy, OpenCode,
 * Cursor, Cline, Qwen-Code, and universal .agents/skills/ layouts.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SKILL_NAME = "cwos-writing-system";
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PKG_ROOT = path.resolve(__dirname, "..");

const PAYLOAD_ENTRIES = [
  "SKILL.md",
  "README.md",
  "package.json",
  "agents",
  "bin",
  "claude",
  "codex",
  "workbuddy",
  "references",
  "scripts",
  "tests",
];

const AGENT_TARGETS = {
  codex: {
    label: "OpenAI Codex",
    globalDir: (home) => path.join(process.env.CODEX_HOME || path.join(home, ".codex"), "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".agents", "skills", SKILL_NAME),
  },
  "claude-code": {
    label: "Claude Code",
    globalDir: (home) => path.join(home, ".claude", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".claude", "skills", SKILL_NAME),
  },
  antigravity: {
    label: "Google Antigravity",
    globalDir: (home) => path.join(home, ".gemini", "config", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".agents", "skills", SKILL_NAME),
  },
  workbuddy: {
    label: "WorkBuddy",
    globalDir: (home) => path.join(home, ".workbuddy", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".workbuddy", "skills", SKILL_NAME),
  },
  codebuddy: {
    label: "CodeBuddy",
    globalDir: (home) => path.join(home, ".codebuddy", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".codebuddy", "skills", SKILL_NAME),
  },
  opencode: {
    label: "OpenCode",
    globalDir: (home) => path.join(home, ".config", "opencode", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".opencode", "skills", SKILL_NAME),
  },
  cursor: {
    label: "Cursor",
    globalDir: (home) => path.join(home, ".cursor", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".cursor", "skills", SKILL_NAME),
  },
  cline: {
    label: "Cline",
    globalDir: (home) => path.join(home, ".cline", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".cline", "skills", SKILL_NAME),
  },
  "qwen-code": {
    label: "Qwen Code",
    globalDir: (home) => path.join(home, ".qwen", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".qwen", "skills", SKILL_NAME),
  },
  universal: {
    label: "Universal (.agents/skills)",
    globalDir: (home) => path.join(home, ".agents", "skills", SKILL_NAME),
    projectDir: (cwd) => path.join(cwd, ".agents", "skills", SKILL_NAME),
  },
};

const ALIASES = {
  claude: "claude-code",
  qwen: "qwen-code",
  wb: "workbuddy",
  agy: "antigravity",
  open: "opencode",
};

function printHelp() {
  console.log(`CWOS 中文写作思维系统 (${SKILL_NAME}) — 跨开源 Agent 技能安装器

用法:
  npx --yes github:Walnut017/cwos-writing-system [选项]

选项:
  -a, --agent <list>   目标 Agent（逗号分隔或多次传入，支持 all）
                       可选: ${Object.keys(AGENT_TARGETS).join(", ")}
  -g, --global         安装到用户全局技能目录（默认）
  -p, --project        安装到当前项目工作区目录
  -t, --target <dir>   安装到指定自定义目录（自动追加 ${SKILL_NAME}）
      --no-backup      覆盖已有目录时不创建备份（默认备份到 skills 目录之外）
      --list           列出所有支持的 Agent 及对应路径
      --dry-run        仅预览将要写入的路径，不实际复制文件
  -h, --help           显示本帮助信息

示例:
  npx --yes github:Walnut017/cwos-writing-system --agent workbuddy --global
  npx --yes github:Walnut017/cwos-writing-system --agent codex,claude-code,workbuddy,antigravity --global
  npx --yes github:Walnut017/cwos-writing-system --agent workbuddy,claude-code --project
  npx --yes github:Walnut017/cwos-writing-system --agent all --dry-run
`);
}

function parseArgs(argv) {
  const opts = {
    agents: [],
    scope: "global",
    customTargets: [],
    dryRun: false,
    noBackup: false,
    list: false,
    help: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "-h" || arg === "--help") {
      opts.help = true;
    } else if (arg === "-g" || arg === "--global") {
      opts.scope = "global";
    } else if (arg === "-p" || arg === "--project") {
      opts.scope = "project";
    } else if (arg === "--dry-run") {
      opts.dryRun = true;
    } else if (arg === "--no-backup") {
      opts.noBackup = true;
    } else if (arg === "--list" || arg === "-l") {
      opts.list = true;
    } else if (arg === "-a" || arg === "--agent") {
      const next = argv[i + 1];
      if (!next || next.startsWith("-")) {
        throw new Error(`${arg} 需要提供至少一个 Agent 名称`);
      }
      i += 1;
      for (const item of next.split(",")) {
        const clean = item.trim().toLowerCase();
        if (clean) opts.agents.push(clean);
      }
    } else if (arg === "-t" || arg === "--target") {
      const next = argv[i + 1];
      if (!next || next.startsWith("-")) {
        throw new Error(`${arg} 需要提供目标目录路径`);
      }
      i += 1;
      opts.customTargets.push(path.resolve(next));
    } else if (arg === "--yes" || arg === "-y" || arg === "--copy" || arg === "--force") {
      // Accepted for familiarity with skills CLI flags; clean copy/replace is default.
    } else {
      throw new Error(`未知参数: ${arg}（运行 --help 查看用法）`);
    }
  }
  return opts;
}

function resolveBackupRoot(scope, home) {
  // Always keep backups OUTSIDE agent skills/ trees so recursive skill scanners never load duplicates.
  if (scope === "project") {
    return path.join(os.tmpdir(), "cwos-writing-system-backups");
  }
  return path.join(home, ".cwos-backups");
}

function copyPayload(destDir, { dryRun, noBackup, scope, home, tag }) {
  if (dryRun) {
    return;
  }
  const resolvedDest = path.resolve(destDir);
  if (resolvedDest === PKG_ROOT) {
    throw new Error(`拒绝覆盖当前技能源目录自身: ${resolvedDest}`);
  }

  // Stage payload into an isolated temp directory first so destination is never left half-written.
  const stageParent = fs.mkdtempSync(path.join(os.tmpdir(), "cwos-stage-"));
  const stageDir = path.join(stageParent, SKILL_NAME);
  try {
    fs.mkdirSync(stageDir, { recursive: true });
    for (const entry of PAYLOAD_ENTRIES) {
      const src = path.join(PKG_ROOT, entry);
      if (!fs.existsSync(src)) {
        continue;
      }
      fs.cpSync(src, path.join(stageDir, entry), { recursive: true, force: true });
    }

    if (fs.existsSync(resolvedDest) && !noBackup) {
      const backupRoot = resolveBackupRoot(scope, home);
      fs.mkdirSync(backupRoot, { recursive: true });
      const safeTag = tag.replace(/[^a-z0-9_-]+/gi, "-").toLowerCase();
      const backup = fs.mkdtempSync(path.join(backupRoot, `${SKILL_NAME}-${safeTag}-`));
      fs.cpSync(resolvedDest, path.join(backup, SKILL_NAME), {
        recursive: true,
        dereference: false,
      });
      console.log(`[BACKUP] ${backup}`);
    }

    // Remove stale files from prior versions only after backup & staging succeed.
    if (fs.existsSync(resolvedDest)) {
      fs.rmSync(resolvedDest, { recursive: true, force: true });
    }
    fs.mkdirSync(path.dirname(resolvedDest), { recursive: true });
    fs.cpSync(stageDir, resolvedDest, { recursive: true, force: true });
  } finally {
    fs.rmSync(stageParent, { recursive: true, force: true });
  }
}

function main() {
  let opts;
  try {
    opts = parseArgs(process.argv.slice(2));
  } catch (err) {
    console.error(`ERROR: ${err.message}`);
    process.exit(1);
  }

  const home = os.homedir();
  const cwd = process.cwd();

  if (opts.help) {
    printHelp();
    process.exit(0);
  }

  if (opts.list) {
    console.log("支持的开源/桌面 Agent 技能目录：\n");
    for (const [key, cfg] of Object.entries(AGENT_TARGETS)) {
      console.log(`- ${key.padEnd(12)} (${cfg.label})`);
      console.log(`    global : ${cfg.globalDir(home)}`);
      console.log(`    project: ${cfg.projectDir(cwd)}`);
    }
    process.exit(0);
  }

  let selected = opts.agents.map((name) => ALIASES[name] ?? name);
  if (selected.includes("all") || selected.includes("*")) {
    selected = Object.keys(AGENT_TARGETS);
  }
  if (selected.length === 0 && opts.customTargets.length === 0) {
    selected = ["codex", "claude-code", "antigravity", "workbuddy"];
  }

  const destinations = new Map();
  for (const agent of selected) {
    const cfg = AGENT_TARGETS[agent];
    if (!cfg) {
      console.error(
        `ERROR: 不支持的 Agent "${agent}"。可选值: ${Object.keys(AGENT_TARGETS).join(", ")}`
      );
      process.exit(1);
    }
    const dir = opts.scope === "project" ? cfg.projectDir(cwd) : cfg.globalDir(home);
    const existing = destinations.get(dir) ?? { labels: [], keys: [] };
    existing.labels.push(cfg.label);
    existing.keys.push(agent);
    destinations.set(dir, existing);
  }

  for (const custom of opts.customTargets) {
    const dir = path.basename(custom) === SKILL_NAME ? custom : path.join(custom, SKILL_NAME);
    const existing = destinations.get(dir) ?? { labels: [], keys: [] };
    existing.labels.push("Custom Target");
    existing.keys.push("custom");
    destinations.set(dir, existing);
  }

  const modeTag = opts.dryRun ? "[DRY-RUN]" : "[INSTALLED]";
  console.log(`CWOS v3.0.1 技能安装（scope=${opts.scope}${opts.dryRun ? ", dry-run" : ""}）\n`);
  for (const [dir, meta] of destinations.entries()) {
    try {
      copyPayload(dir, {
        dryRun: opts.dryRun,
        noBackup: opts.noBackup,
        scope: opts.scope,
        home,
        tag: meta.keys.join("-"),
      });
    } catch (err) {
      console.error(`ERROR: 安装到 ${dir} 失败: ${err.message}`);
      process.exit(1);
    }
    console.log(`${modeTag} ${meta.labels.join(" / ")} -> ${dir}`);
  }

  console.log(
    opts.dryRun
      ? "\n预览完成，未修改磁盘文件。"
      : "\n安装完成。请在新对话中调用 cwos-writing-system，或检查对应 Agent 的技能列表。"
  );
}

main();
