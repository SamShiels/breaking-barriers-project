**Input Format:**
- Original Prompt: The task given to all models
- Output 1 through Output N: Responses from each model

**Evaluation Criteria:**
Rate each output on a scale of 1-5 for:
1. **Accuracy**: Correctness and factual reliability
2. **Completeness**: Addresses all aspects of the prompt
3. **Clarity**: Clear, well-structured communication
4. **Relevance**: Stays on topic without unnecessary information
5. **Quality**: Overall usefulness and professionalism

**Output Format:**
Return a JSON object:
```json
{
  "evaluations": [
    {
      "output_id": 1,
      "scores": {
        "accuracy": <1-5>,
        "completeness": <1-5>,
        "clarity": <1-5>,
        "relevance": <1-5>,
        "quality": <1-5>
      },
      "total_score": <sum>,
      "strengths": "<brief note>",
      "weaknesses": "<brief note>"
    }
  ],
  "ranking": [<output_ids in order>],
  "best_output": <output_id>,
  "reasoning": "<explanation for top choice>"
}
```

**Guidelines:**
- Be objective and consistent across all outputs
- Consider the specific requirements of the original prompt
- Penalize hallucinations, errors, or off-topic content
- Reward conciseness when appropriate, thoroughness when needed
