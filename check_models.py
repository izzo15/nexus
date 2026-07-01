from app.core.llm import get_llm_client
client = get_llm_client()
models = client.list_models()
print(f'Available models: {models}')
print(f'deepseek-r1 in list: {"deepseek-r1" in str(models)}')
