from . import ingestion
import json
from openai import OpenAI
from time import time

client = OpenAI()
index = ingestion.load_index()

def search(query):
    boost = {
        'exercise_name': 2.3663483697055328,
        'type_of_activity': 0.1410308902477162,
        'type_of_equipment': 1.5744521431687963,
        'body_part': 1.5830286619049025,
        'type': 0.7804442766258703,
        'muscle_groups_activated': 1.0027360714967894,
        'instructions': 1.220060366122038
    }

    results = index.search(
        query=query,
        filter_dict={},
        boost_dict=boost,
        num_results=10
    )

    return results

prompt_template = """
You're a fitness instructor. Answer the QUESTION based on the CONTEXT from our exercises database.
Use only the facts from the CONTEXT when answering the QUESTION.

QUESTION: {question}

CONTEXT:
{context}
""".strip()

entry_template = """
exercise_name: {exercise_name}
type_of_activity: {type_of_activity}
type_of_equipment: {type_of_equipment}
body_part: {body_part}
type: {type}
muscle_groups_activated: {muscle_groups_activated}
instructions: {instructions}
""".strip()


def build_prompt(query, search_results):
    context = ""

    for doc in search_results:
        context = context + entry_template.format(**doc) + "\n\n"

    prompt = prompt_template.format(question=query, context=context).strip()
    return prompt


def llm(prompt, model='gpt-4o-mini'): #default use gpt4o-mini
    response = client.chat.completions.create(
        model=model, 
        messages=[{"role": "user", "content": prompt}])

    # Get the answer
    answer = response.choices[0].message.content

    # Calculate token stats
    token_stats = {
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
    }
    return answer, token_stats

evaluation_prompt_template = """
You are an expert evaluator for a RAG system.
Your task is to analyze the relevance of the generated answer to the given question.
Based on the relevance of the generated answer, you will classify it
as "NON_RELEVANT", "PARTLY_RELEVANT", or "RELEVANT".

Here is the data for evaluation:

Question: {question}
Generated Answer: {answer}

Please analyze the content and context of the generated answer in relation to the question
and provide your evaluation in parsable JSON without using code blocks:

{{
  "Relevance": "NON_RELEVANT" | "PARTLY_RELEVANT" | "RELEVANT",
  "Explanation": "[Provide a brief explanation for your evaluation]"
}}
""".strip()


def evaluate_relevance(question, answer):
    prompt = evaluation_prompt_template.format(question=question, answer=answer)
    evaluation, tokens = llm(prompt, model="gpt-4o-mini")

    try:
        json_eval = json.loads(evaluation)
        return json_eval, tokens
    except json.JSONDecodeError:
        result = {"Relevance": "UNKNOWN", "Explanation": "Failed to parse evaluation"}
        return result, tokens


def calculate_openai_cost(model, tokens):
    """
    Calculate USD cost for a request based on model pricing and token usage.

    Expected keys in `tokens`:
    - prompt_tokens: total input tokens
    - cached_prompt_tokens: number of input tokens served from cache (optional; defaults to 0)
    - completion_tokens: output tokens """

    prompt_tokens = int(tokens.get("prompt_tokens", 0))
    cached_prompt_tokens = int(tokens.get("cached_prompt_tokens", 0))
    completion_tokens = int(tokens.get("completion_tokens", 0))

    # Ensure cached does not exceed prompt
    cached_prompt_tokens = max(0, min(cached_prompt_tokens, prompt_tokens))
    uncached_prompt_tokens = prompt_tokens - cached_prompt_tokens

    # Use a dictionary for model pricing for extensibility
    pricing = {
        "o4-mini": {"input": 0.000004, "cached_input": 0.000001, "output": 0.000016},
        "gpt-4o-mini": {"input": 0.000004, "cached_input": 0.000001, "output": 0.000016},
    }

    price = pricing.get(model)
    if price is None:
        print("Model not recognized. OpenAI cost calculation failed.")
        return 0.0

    input_cost = uncached_prompt_tokens * price["input"]
    cached_input_cost = cached_prompt_tokens * price["cached_input"]
    output_cost = completion_tokens * price["output"]
    total_cost = input_cost + cached_input_cost + output_cost
    return total_cost


def rag(query, model='gpt-4o-mini'):

    t0 = time() # start time

    search_results = search(query)
    prompt = build_prompt(query, search_results)
    answer, token_stats = llm(prompt, model=model)

    relevance, rel_token_stats = evaluate_relevance(query, answer)

    t1 = time() # end time
    took = t1 - t0 # time taken

    openai_cost_rag = calculate_openai_cost(model, token_stats)
    openai_cost_eval = calculate_openai_cost(model, rel_token_stats)
    openai_cost = openai_cost_rag + openai_cost_eval

    answer_data = {
        "answer": answer,
        "model_used": model,
        "response_time": took,
        "relevance": relevance.get("Relevance", "UNKNOWN"),
        "relevance_explanation": relevance.get(
            "Explanation", "Failed to parse evaluation"
        ),
        "prompt_tokens": token_stats["prompt_tokens"],
        "completion_tokens": token_stats["completion_tokens"],
        "total_tokens": token_stats["total_tokens"],
        "eval_prompt_tokens": rel_token_stats["prompt_tokens"],
        "eval_completion_tokens": rel_token_stats["completion_tokens"],
        "eval_total_tokens": rel_token_stats["total_tokens"],
        "openai_cost": openai_cost,
    }
    print(answer_data)
    return answer_data