"""
Meta-Prompting Framework — Advanced prompting strategies for production LLM calls.

Implements:
- Tree of Thought (ToT): Explore multiple reasoning paths, select best
- Self-Consistency: Generate N answers, pick most common
- Chain of Thought (CoT): Step-by-step reasoning
- Few-Shot: Examples before the task
- Socratic: Question-driven reasoning
- ReAct: Reasoning + Acting loop
- Multi-Step: Break complex tasks into subtasks
- Reflection: Self-critique and refinement
"""
import json
import re
from typing import List, Dict, Optional, Literal
from collections import Counter
import structlog

from core.interfaces.llm_provider import LLMProvider

logger = structlog.get_logger()

PromptStrategy = Literal[
    "direct",           # Simple prompt
    "cot",              # Chain of Thought
    "few_shot",         # Examples + task
    "self_consistency", # Multiple samples, vote
    "tree_of_thought",  # Explore branches, prune
    "socratic",         # Question-driven
    "react",            # Reason + Act loop
    "reflection",       # Generate + critique + refine
    "multi_step",       # Break into subtasks
]


class MetaPrompter:
    """Production-grade LLM interface with advanced prompting strategies."""

    def __init__(self, llm: LLMProvider):
        self.llm = llm

    async def generate(
        self,
        task: str,
        strategy: PromptStrategy = "cot",
        model: Optional[str] = None,
        examples: Optional[List[Dict[str, str]]] = None,
        context: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> str:
        """
        Generate response using specified prompting strategy.

        Args:
            task: The main task/question
            strategy: Prompting strategy to use
            model: LLM model override
            examples: Few-shot examples [{"input": "...", "output": "..."}]
            context: Additional context
            temperature: Sampling temperature
            max_tokens: Max response length
        """
        dispatch = {
            "direct": self._direct,
            "cot": self._chain_of_thought,
            "few_shot": self._few_shot,
            "self_consistency": self._self_consistency,
            "tree_of_thought": self._tree_of_thought,
            "socratic": self._socratic,
            "react": self._react,
            "reflection": self._reflection,
            "multi_step": self._multi_step,
        }

        handler = dispatch.get(strategy, self._chain_of_thought)
        return await handler(task, model, examples, context)

    # ── Strategy Implementations ─────────────────────────────────────────────

    async def _direct(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Direct prompting — no special structure."""
        prompt = f"{context}\n\n{task}" if context else task
        return await self.llm.generate(prompt, model)

    async def _chain_of_thought(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Chain of Thought — explicit step-by-step reasoning."""
        prompt = f"""Think step by step to solve this task.

{f"Context: {context}" if context else ""}

Task: {task}

Let's approach this systematically:
1. First, identify the key requirements
2. Then, break down the solution approach
3. Finally, provide the complete answer

Your response:"""
        return await self.llm.generate(prompt, model)

    async def _few_shot(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Few-shot prompting — learn from examples."""
        if not examples:
            return await self._chain_of_thought(task, model, examples, context)

        examples_text = "\n\n".join([
            f"Example {i+1}:\nInput: {ex['input']}\nOutput: {ex['output']}"
            for i, ex in enumerate(examples)
        ])

        context_prefix = f"Context: {context}\n\n" if context else ""
        prompt = f"""{context_prefix}Here are some examples:

{examples_text}

Now solve this:
Input: {task}
Output:"""
        return await self.llm.generate(prompt, model)

    async def _self_consistency(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Self-Consistency — generate multiple answers, pick most common."""
        n_samples = 5
        cot_prompt = f"""Think step by step to solve this task.

{f"Context: {context}" if context else ""}

Task: {task}

Provide your final answer clearly at the end after "ANSWER:"."""

        responses = []
        for _ in range(n_samples):
            resp = await self.llm.generate(cot_prompt, model)
            # Extract answer after "ANSWER:"
            match = re.search(r'ANSWER:\s*(.+?)(?:\n|$)', resp, re.IGNORECASE | re.DOTALL)
            if match:
                responses.append(match.group(1).strip())
            else:
                responses.append(resp.strip())

        # Vote for most common answer
        if not responses:
            return await self._chain_of_thought(task, model, examples, context)

        counter = Counter(responses)
        most_common = counter.most_common(1)[0][0]
        logger.info("self_consistency_vote", samples=n_samples, winner=most_common[:100])
        return most_common

    async def _tree_of_thought(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Tree of Thought — explore multiple reasoning paths."""
        # Step 1: Generate 3 different approaches
        approaches_prompt = f"""Generate 3 different approaches to solve this task. Be concise.

{f"Context: {context}" if context else ""}

Task: {task}

List 3 approaches:
1.
2.
3."""
        approaches_raw = await self.llm.generate(approaches_prompt, model)

        # Step 2: Evaluate each approach
        eval_prompt = f"""Evaluate these approaches for solving the task:

Task: {task}

Approaches:
{approaches_raw}

Which approach is most promising? Explain why in 2 sentences, then state: "BEST: [number]"."""
        evaluation = await self.llm.generate(eval_prompt, model)

        # Step 3: Execute best approach
        execute_prompt = f"""Using the best approach identified, solve the task completely.

Task: {task}

Evaluation: {evaluation}

Complete solution:"""
        return await self.llm.generate(execute_prompt, model)

    async def _socratic(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Socratic method — question-driven reasoning."""
        # Step 1: Generate clarifying questions
        questions_prompt = f"""Before solving this task, what are 3 key questions we should answer?

{f"Context: {context}" if context else ""}

Task: {task}

Key questions:
1.
2.
3."""
        questions = await self.llm.generate(questions_prompt, model)

        # Step 2: Answer the questions
        answers_prompt = f"""Answer each of these questions:

{questions}

Answers:"""
        answers = await self.llm.generate(answers_prompt, model)

        # Step 3: Synthesize solution
        solution_prompt = f"""Based on these Q&A, provide the complete solution:

Task: {task}

{answers}

Solution:"""
        return await self.llm.generate(solution_prompt, model)

    async def _react(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """ReAct — Reasoning + Acting loop."""
        max_steps = 3
        trajectory = []

        for step in range(max_steps):
            # Thought
            thought_prompt = f"""Step {step + 1} of solving this task.

Task: {task}
{f"Context: {context}" if context else ""}

Previous steps:
{chr(10).join(trajectory) if trajectory else "None"}

What should we do next? Think about it:"""
            thought = await self.llm.generate(thought_prompt, model)
            trajectory.append(f"Thought {step+1}: {thought[:200]}")

            # Act (simulate action by generating next piece)
            action_prompt = f"""Based on this thought, provide the next piece of the solution:

{thought}

Action output:"""
            action = await self.llm.generate(action_prompt, model)
            trajectory.append(f"Action {step+1}: {action[:200]}")

        # Final synthesis
        final_prompt = f"""Synthesize the complete solution from this reasoning trajectory:

Task: {task}

Trajectory:
{chr(10).join(trajectory)}

Final answer:"""
        return await self.llm.generate(final_prompt, model)

    async def _reflection(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Reflection — generate, critique, refine."""
        # Step 1: Initial generation
        initial_prompt = f"""Solve this task:

{f"Context: {context}" if context else ""}

Task: {task}

Solution:"""
        initial = await self.llm.generate(initial_prompt, model)

        # Step 2: Self-critique
        critique_prompt = f"""Critique this solution. What could be improved?

Task: {task}

Solution:
{initial}

Critique (be specific about weaknesses):"""
        critique = await self.llm.generate(critique_prompt, model)

        # Step 3: Refine
        refine_prompt = f"""Improve the solution based on this critique:

Original solution:
{initial}

Critique:
{critique}

Improved solution:"""
        return await self.llm.generate(refine_prompt, model)

    async def _multi_step(
        self, task: str, model: Optional[str], examples: Optional[List], context: Optional[str]
    ) -> str:
        """Multi-step — break into subtasks, solve each."""
        # Step 1: Decompose
        decompose_prompt = f"""Break this task into 3-5 subtasks:

{f"Context: {context}" if context else ""}

Task: {task}

Subtasks:
1.
2.
3."""
        subtasks_raw = await self.llm.generate(decompose_prompt, model)

        # Step 2: Solve each subtask
        solutions = []
        subtasks = re.findall(r'\d+\.\s*(.+)', subtasks_raw)
        for i, subtask in enumerate(subtasks[:5]):
            solve_prompt = f"""Solve this subtask:

Subtask {i+1}: {subtask}

Solution:"""
            solution = await self.llm.generate(solve_prompt, model)
            solutions.append(f"Subtask {i+1} solution: {solution}")

        # Step 3: Combine
        combine_prompt = f"""Combine these subtask solutions into a complete answer:

Original task: {task}

{chr(10).join(solutions)}

Complete solution:"""
        return await self.llm.generate(combine_prompt, model)


# ── Convenience Functions ────────────────────────────────────────────────────

async def smart_generate(
    llm: LLMProvider,
    task: str,
    complexity: Literal["simple", "medium", "complex"] = "medium",
    model: Optional[str] = None,
    context: Optional[str] = None,
) -> str:
    """
    Auto-select best prompting strategy based on task complexity.

    - simple: direct or CoT
    - medium: CoT or few-shot
    - complex: tree-of-thought or reflection
    """
    prompter = MetaPrompter(llm)

    strategy_map = {
        "simple": "cot",
        "medium": "cot",
        "complex": "tree_of_thought",
    }

    strategy = strategy_map.get(complexity, "cot")
    return await prompter.generate(task, strategy=strategy, model=model, context=context)
