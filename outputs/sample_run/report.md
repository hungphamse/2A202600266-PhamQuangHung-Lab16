# Lab 16 Benchmark Report

## Metadata
- Dataset: hotpot_converted.json
- Mode: mock
- Records: 200
- Agents: react, reflexion

## Summary
| Metric | ReAct | Reflexion | Delta |
|---|---:|---:|---:|
| EM | 0.39 | 0.51 | 0.12 |
| Avg attempts | 1 | 2.06 | 1.06 |
| Avg token estimate | 176.8 | 738.82 | 562.02 |
| Avg latency (ms) | 1050.96 | 4236.6 | 3185.64 |

## Failure modes
```json
{
  "react": {
    "none": 39,
    "wrong_final_answer": 61
  },
  "reflexion": {
    "none": 51,
    "wrong_final_answer": 49
  }
}
```

## Extensions implemented
- structured_evaluator
- reflection_memory
- benchmark_report_json
- mock_mode_for_autograding

## Discussion
Reflexion helps when the first attempt stops after the first hop or drifts to a wrong second-hop entity. The tradeoff is higher attempts, token cost, and latency. In a real report, students should explain when the reflection memory was useful, which failure modes remained, and whether evaluator quality limited gains.
