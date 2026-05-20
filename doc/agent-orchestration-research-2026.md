# Agent Orchestration Research (May 2026)

## Sources

| Source | Version | Role |
|--------|---------|------|
| Anthropic "Building Effective Agents" | Dec 2024 | Foundational patterns: prompt-chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer |
| Claude Code Agent SDK | v2.1.x (May 2026) | Subagent types, context isolation, tool restrictions, model selection, resume support |
| Microsoft Agent Framework | 2026 | Merged AutoGen + Semantic Kernel. Graph-based workflows, deterministic execution, human-in-the-loop |
| Google Agent Development Kit (ADK) | v2.0 GA (2026) | SequentialAgent, ParallelAgent, LoopAgent. Template composition, output_key contracts, hierarchical delegation |

## Convergent Patterns

Three composition primitives appear in every framework:

| Pattern | Anthropic | Microsoft AF | Google ADK v2.0 |
|---------|-----------|-------------|-----------------|
| **Sequential Chain** | Prompt chaining with gates | `SequentialBuilder(participants=[...])` | `SequentialAgent(sub_agents=[...])` |
| **Parallel Fan-Out** | Parallelization (sectioning/voting) | `AddFanOutEdge(targets=[...])` | `ParallelAgent(sub_agents=[...])` |
| **Iterative Loop** | Evaluator-optimizer | Workflow with AgentRepeat edges | `LoopAgent(sub_agents=[drafter, reviewer], max_iterations)` |

## Five Architectural Rules

### 1. Determinism First
Both Microsoft and Google frameworks assume deterministic execution — workflows replay identically after failures. Microsoft: *"If you can write a function to handle the task, do that instead of using an AI agent."* AI agents are for open-ended reasoning, not deterministic pipelines.

### 2. Explicit Contracts Between Stages
Google ADK uses `output_key` to name the artifact each sub-agent produces. Microsoft uses typed output events. Every delegation must specify: input contract (what the agent gets), output contract (what the agent must produce), success criterion (how to verify), and max_turns limit.

### 3. Hard Termination at Every Level
Google: `max_iterations`, `exit_loop` tool. Microsoft: `MaximumIterationCount`, `termination_condition`. No unbounded agent execution. Sub-agents must have explicit stop conditions.

### 4. Context Isolation
Claude Code SDK: sub-agents start with fresh context — only system prompt + delegation prompt. Intermediate tool calls stay inside the sub-agent; only the final result returns to the parent. This means ALL needed context must be packed into the delegation prompt (file contents, specs, interfaces, ADRs).

### 5. Orchestrator Composes, Sub-Agents Execute
The orchestrator never reads output to make decisions — it only checks pass/fail. The orchestrator's entire role: plan → delegate → gate-keep → escalate. Sub-agents do all research, fact-finding, code generation, and testing.

## Application to Bird-Up v1.0

### The Pipeline is Deterministic
Bird-Up's runtime pipeline (classify → extract → assemble → stitch → write → validate) is a deterministic ETL process. AI agents are used ONLY for development (writing C# code), never in the runtime path.

### Development Orchestration Model

```
ORCHESTRATOR
│
├── SEQUENTIAL CHAIN (pipeline dependency chain)
│   ├── [1.1] schema.json     → gate(json_pp validates)
│   ├── [1.2] TDD-001         → gate(build + targeted tests)
│   ├── [1.3] TDD-002         → gate(build + targeted tests)
│   ├── [2.1] TDD-003         → gate(build + targeted tests)
│   ├── [2.2] TDD-004         → gate(build + targeted tests)
│   ├── [2.3] TDD-005         → gate(build + targeted tests)
│   ├── [3.1] TDD-006         → gate(build + targeted tests)
│   └── [3.2] CLI             → gate(smoke test)
│
├── PARALLEL FAN-OUT (independent infra — dispatched simultaneously)
│   ├── [I1] fix deploy.yml   → gate(yamllint)
│   ├── [I2] fix infra        → gate(tofu validate)
│   └── [I3] fix Dockerfile   → gate(docker build)
│
└── ITERATIVE LOOP (cross-validation)
    └── run → diff → fix → repeat until byte-identical (max_iterations=5)
```

### Delegation Contract Template

```
INPUT (file paths the agent must read):
  - spec: doc/tdd/NNN-xxx.md
  - interfaces: src/Pipeline/I*.cs
  - models: src/Models/*.cs

TOOLS: Read, Write, Edit, Bash

OUTPUT_KEY: dotnet build src/ tests/ && dotnet test --filter "..."

SUCCESS: exit code 0
FAILURE: any other exit code
MAX_TURNS: 30
```

### Retry Policy
- First failure → retry with full failure output as additional context
- Second failure → retry with more specific guidance
- Third failure → escalate to human with accumulated context
- Never chain past a failing gate

## What the Orchestrator Does NOT Do
- Run fact-finding commands (pdftotext, grep, dotnet test)
- Open files to extract information for agents
- Make architectural decisions
- Write code
- Debug failures
