#!/usr/bin/env python
# coding: utf-8

# DATA INGESTION

# In[78]:


import pandas as pd

# Try reading with proper quoting handling
df = pd.read_csv('../data/data.csv', sep=',')  # quoting=1 means QUOTE_ALL
#cleaning data
#unique_data = df.drop_duplicates(subset='Exercise Name')
#unique_data.columns = unique_data.columns.str.lower().str.replace(' ', '_')
#unique_data.to_csv('data.csv', index=False) #save cleaned dataset without duplicates

documents = df.to_dict(orient='records')


# RAG PROCESS

# In[79]:


#!wget https://raw.githubusercontent.com/alexeygrigorev/minsearch/main/minsearch.py

import minsearch

index = minsearch.Index(
    text_fields = ['exercise_name','type_of_activity','type_of_equipment','body_part','type','muscle_groups_activated','instructions'],
    keyword_fields=[]
)


# In[39]:


index.fit(documents)


# In[80]:


query = "Give me leg exercises for hamstrings"
#index.search(query, num_results=10)

#function for minsearch
def search(query):
    boost = {}

    results = index.search(
        query=query,
        filter_dict={},
        boost_dict=boost,
        num_results=10
    )

    return results


# In[91]:


from openai import OpenAI

client = OpenAI()
#response = client.chat.completions.create( model='gpt-4o-mini', messages=[{"role": "user", "content": query}])
#response.choices[0].message.content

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


# In[92]:


search_results = search(query)
prompt = build_prompt(query, search_results)
#print(prompt)


# In[103]:


def llm(prompt, model='gpt-4o-mini'): #default use gpt4o-mini
    response = client.chat.completions.create(
        model=model, 
        messages=[{"role": "user", "content": prompt}])

    return response.choices[0].message.content


# In[94]:


def rag(query, model='gpt-4o-mini'):

    search_results = search(query)
    prompt = build_prompt(query, search_results)
    answer = llm(prompt, model=model)

    return answer

#answer = rag(query)
#answer = rag('give me a training plan for vo2 max training')
#print(answer)


# EVALUATION

# In[51]:


#Generation of Ground Truth Data in evaluation-data-generation.ipynb

df_question = pd.read_csv('../data/ground-truth-retrieval.csv')

ground_truth = df_question.to_dict(orient='records')


# In[52]:


df_question.head()


# In[53]:


def hit_rate(relevance_total):
    cnt = 0

    for line in relevance_total:
        if True in line:
            cnt = cnt + 1

    return cnt / len(relevance_total)

def mrr(relevance_total):
    total_score = 0.0

    for line in relevance_total:
        for rank in range(len(line)):
            if line[rank] == True:
                total_score = total_score + 1 / (rank + 1)

    return total_score / len(relevance_total)

def minsearch_search(query):
    boost = {}

    results = index.search(
        query=query,
        filter_dict={},
        boost_dict=boost,
        num_results=10
    )

    return results

def evaluate(ground_truth, search_function):
    relevance_total = []

    for q in tqdm(ground_truth):
        doc_id = q['id']
        results = search_function(q)
        relevance = [d['id'] == doc_id for d in results]
        relevance_total.append(relevance)

    return {
        'hit_rate': hit_rate(relevance_total),
        'mrr': mrr(relevance_total),
    }


# In[54]:


from tqdm.auto import tqdm

evaluate(ground_truth, lambda q: minsearch_search(q['question']))


# Parameter Optimisation

# In[55]:


df_validation = df_question[:75]
df_test = df_question[75:]


# In[56]:


import random

def simple_optimize(param_ranges, objective_function, n_iterations=10):
    best_params = None
    best_score = float('-inf')  # Assuming we're minimizing. Use float('-inf') if maximizing.

    for _ in range(n_iterations):
        # Generate random parameters
        current_params = {}
        for param, (min_val, max_val) in param_ranges.items():
            if isinstance(min_val, int) and isinstance(max_val, int):
                current_params[param] = random.randint(min_val, max_val)
            else:
                current_params[param] = random.uniform(min_val, max_val)

        # Evaluate the objective function
        current_score = objective_function(current_params)

        # Update best if current is better
        if current_score > best_score:  # Change to > if maximizing
            best_score = current_score
            best_params = current_params

    return best_params, best_score


# In[57]:


gt_val = df_validation.to_dict(orient='records')


# In[58]:


def minsearch_search(query, boost=None):
    if boost is None:
        boost = {}

    results = index.search(
        query=query,
        filter_dict={},
        boost_dict=boost,
        num_results=10
    )

    return results


# In[59]:


param_ranges = {
    'exercise_name': (0.0, 3.0),
    'type_of_activity': (0.0, 3.0),
    'type_of_equipment': (0.0, 3.0),
    'body_part': (0.0, 3.0),
    'type': (0.0, 3.0),
    'muscle_groups_activated': (0.0, 3.0),
    'instructions': (0.0, 3.0),
}

def objective(boost_params):
    def search_function(q):
        return minsearch_search(q['question'], boost_params)

    results = evaluate(gt_val, search_function)
    return results['mrr']


# In[60]:


simple_optimize(param_ranges, objective, n_iterations=20)


# In[62]:


def minsearch_improved(query):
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

evaluate(ground_truth, lambda q: minsearch_improved(q['question']))


# RAG EVALUATION

# In[68]:


prompt2_template = """
You are an expert evaluator for a RAG system.
Your task is to analyze the relevance of the generated answer to the given question.
Based on the relevance of the generated answer, you will classify it
as "NON_RELEVANT", "PARTLY_RELEVANT", or "RELEVANT".

Here is the data for evaluation:

Question: {question}
Generated Answer: {answer_llm}

Please analyze the content and context of the generated answer in relation to the question
and provide your evaluation in parsable JSON without using code blocks:

{{
  "Relevance": "NON_RELEVANT" | "PARTLY_RELEVANT" | "RELEVANT",
  "Explanation": "[Provide a brief explanation for your evaluation]"
}}
""".strip()

prompt = prompt2_template.format(question=question, answer_llm=answer_llm)
print(prompt)


# In[85]:


record = ground_truth[0]

question = record['question']

answer_llm = rag(question)
#print(answer_llm)


# In[86]:


prompt = prompt2_template.format(question=question, answer_llm=answer_llm)
#print(prompt)


# In[88]:


#llm(prompt)


# In[101]:


#Evaluation of the Ground Truth dataset
import json

df_sample = df_question.sample(n=156, random_state=1) #df_sample is a new DataFrame containing 200 rows randomly drawn from df_question

sample = df_sample.to_dict(orient='records') # converts the DataFrame into a list of dictionaries


# In[102]:


evaluations = []

for record in tqdm(sample):
    question = record['question']
    answer_llm = rag(question) 

    prompt = prompt2_template.format(
        question=question,
        answer_llm=answer_llm
    )

    evaluation = llm(prompt)
    evaluation = json.loads(evaluation)

    evaluations.append((record, answer_llm, evaluation))


# In[104]:


# Create a DataFrame from the list 'evaluations'.
# Each element in 'evaluations' is expected to be a dict with keys: 'record', 'answer', 'evaluation'.
df_eval = pd.DataFrame(evaluations, columns=['record', 'answer', 'evaluation'])

# Extract the 'id' field from each 'record' dictionary and put it into a new column 'id'.
df_eval['id'] = df_eval.record.apply(lambda d: d['id'])

# Extract the 'question' field from each 'record' dictionary and put it into a new column 'question'.
df_eval['question'] = df_eval.record.apply(lambda d: d['question'])

# Extract the 'Relevance' field from each 'evaluation' dictionary and put it into a new column 'relevance'.
df_eval['relevance'] = df_eval.evaluation.apply(lambda d: d['Relevance'])

# Extract the 'Explanation' field from each 'evaluation' dictionary and put it into a new column 'explanation'.
df_eval['explanation'] = df_eval.evaluation.apply(lambda d: d['Explanation'])

# Drop the original 'record' and 'evaluation' columns
# (since their contents are now unpacked into separate columns).
del df_eval['record']
del df_eval['evaluation']

# Count how often each value appears in 'relevance'.
# 'normalize=True' means the output is relative frequencies (proportions) instead of raw counts.
df_eval.relevance.value_counts(normalize=True)


# In[105]:


df_eval.to_csv('../data/rag-eval-gpt-4o-mini.csv', index=False)


# In[ ]:


#for gpt4o

evaluations_gpt4o = []

for record in tqdm(sample):
    question = record['question']
    answer_llm = rag(question, model='gpt-4o') 

    prompt = prompt2_template.format(
        question=question,
        answer_llm=answer_llm
    )

    evaluation = llm(prompt)
    evaluation = json.loads(evaluation)

    evaluations_gpt4o.append((record, answer_llm, evaluation))

df_eval = pd.DataFrame(evaluations_gpt4o, columns=['record', 'answer', 'evaluation'])

df_eval['id'] = df_eval.record.apply(lambda d: d['id'])
df_eval['question'] = df_eval.record.apply(lambda d: d['question'])

df_eval['relevance'] = df_eval.evaluation.apply(lambda d: d['Relevance'])
df_eval['explanation'] = df_eval.evaluation.apply(lambda d: d['Explanation'])

del df_eval['record']
del df_eval['evaluation']

df_eval.relevance.value_counts()

df_eval.relevance.value_counts(normalize=True)

df_eval.to_csv('../data/rag-eval-gpt-4o.csv', index=False)


# In[ ]:





# In[ ]:





# In[ ]:




