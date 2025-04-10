from openai import OpenAI


def query(prompt, model="gpt-4o"):
    client = OpenAI()
    response = client.responses.create(model=model, input=prompt)
    return response.output_text
