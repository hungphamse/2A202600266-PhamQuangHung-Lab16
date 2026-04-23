from __future__ import annotations
from dataclasses import dataclass
import json
import textwrap
from typing import Literal

from ..providers.llm_provider import LLMProvider
from .mock_runtime import FAILURE_MODE_BY_QID, actor_answer, evaluator, reflector
from .schemas import AttemptTrace, JudgeResult, QAExample, ReflectionEntry, RunRecord
from src.reflexion_lab.prompts import ACTOR_SYSTEM, REFLECTOR_SYSTEM, EVALUATOR_SYSTEM

@dataclass
class BaseAgent:
    agent_type: Literal["react", "reflexion"]
    max_attempts: int = 1
    def run(self, example: QAExample, provider: LLMProvider) -> RunRecord:
        reflection_memory: list[str] = []
        reflections: list[ReflectionEntry] = []
        traces: list[AttemptTrace] = []
        final_answer = ""
        final_score = 0
        for attempt_id in range(1, self.max_attempts + 1):
            #answer = actor_answer(example, attempt_id, self.agent_type, reflection_memory)
            prompt = example.question if not reflection_memory else textwrap.dedent(f"""
                Here are some reflections from previous attempts:
                {"\n".join(reflection_memory)}
                Based on the above reflections, provide your short answer to this question: {example.question}                      
            """)
            response = provider.generate(prompt, system_prompt=ACTOR_SYSTEM, temperature=0.3)
            answer = response["content"]
            # Provide the question, the agent's answer, and the gold answer to the evaluator to get a score and feedback
            eval_prompt = textwrap.dedent(f"""
                Question: {example.question}
                Agent's Answer: {answer}
                Gold Answer: {example.gold_answer}
                Evaluate the agent's answer compared to the gold answer and respond as exact JSON:
                {{"score": <0 or 1>, "reason": "explanation for the score, especially if 0"}}
            """)
            eval_response = provider.generate(eval_prompt, system_prompt=EVALUATOR_SYSTEM)
            eval_content_json = eval_response["content"]
            print(f"Eval response content: {eval_content_json}")
            eval_data = json.loads(eval_content_json)
            judge_score = eval_data.get("score", 0)
            judge_reason = eval_data.get("reason", "")
            judge = JudgeResult(score=judge_score, reason=judge_reason)

            token_estimate = response["usage"]["total_tokens"]
            latency_ms = response["latency_ms"]
            trace = AttemptTrace(attempt_id=attempt_id, answer=answer, score=judge.score, reason=judge.reason, token_estimate=token_estimate, latency_ms=latency_ms)
            final_answer = answer
            final_score = judge.score
            if judge.score == 1:
                traces.append(trace)
                break

            if self.agent_type == "reflexion" and attempt_id < self.max_attempts:
                reflection_response = provider.generate(textwrap.dedent(f"""
                    - Question: {example.question}
                    - Agent's Answer: {answer}
                    - Gold Answer: {example.gold_answer}
                    - Previous Reflections: {"\n".join(reflection_memory) if reflection_memory else "None"}
                    - Reason (from the evaluator): {judge.reason}
                    Provide a reflection on why the agent's answer was not correct and how to improve it, in the exact JSON format: 
                    {{"failure_reason": <"none"|"entity_drift"|"incomplete_multi_hop"|"wrong_final_answer"|"looping"|"reflection_overfit">, "lesson": "...", "strategy": "..."}}
                """), system_prompt=REFLECTOR_SYSTEM, temperature=0.3)
                reflection_dict = json.loads(reflection_response["content"])
                reflection = ReflectionEntry(
                    attempt_id=attempt_id,
                    failure_reason=reflection_dict.get("failure_reason", "None"),
                    strategy=reflection_dict.get("strategy", "None"),
                    lesson=reflection_dict.get("lesson", "None"),
                )
                reflections.append(reflection)
                reflection_memory.append(reflection.strategy)
            traces.append(trace)
        total_tokens = sum(t.token_estimate for t in traces)
        total_latency = sum(t.latency_ms for t in traces)
        failure_mode = "none" if final_score == 1 else "wrong_final_answer"
        return RunRecord(
            qid=example.qid, 
            question=example.question, 
            gold_answer=example.gold_answer, 
            agent_type=self.agent_type, 
            predicted_answer=final_answer, 
            is_correct=bool(final_score), 
            attempts=len(traces), 
            token_estimate=total_tokens, 
            latency_ms=total_latency, 
            failure_mode=failure_mode, 
            reflections=reflections, traces=traces)

class ReActAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(agent_type="react", max_attempts=1)

class ReflexionAgent(BaseAgent):
    def __init__(self, max_attempts: int = 3) -> None:
        super().__init__(agent_type="reflexion", max_attempts=max_attempts)
