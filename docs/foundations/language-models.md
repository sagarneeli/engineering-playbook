# Language models from zero

## What the model does

A **large language model (LLM)** takes text and predicts the next piece. That piece is a **token**, often part of a word. It adds the token to the text and predicts again, until the answer is done. Running a trained model like this is **inference**.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① your prompt"] --> T["② split into tokens"] --> M["③ model computes scores"] --> S["④ pick one token"]
  S -->|"⑤ add it and repeat"| M
```

| Term | Plain meaning |
|---|---|
| Parameters or weights | The billions of numbers learned in training; the model *is* these |
| Training | Adjusting those numbers using examples |
| Context window | The most tokens the model can consider at once |
| Prompt | Everything you send it |
| System prompt | Standing instructions placed before the conversation |
| Prefill | Reading the prompt, before the first output token |
| Decode | Producing output tokens one at a time |
| KV cache | Saved intermediate results for earlier tokens, so they are not recomputed |
| GPU and VRAM | The chip that does the maths in parallel, and its own fast memory |
| Embedding | A list of numbers representing the meaning of text |
| RAG | Retrieval-augmented generation: search your documents, put the results in the prompt |
| Tool calling | The model asks your program to run a function and reads the result |
| Agent | A program that loops: ask the model, run the tool it requests, repeat |
| MCP | Model Context Protocol, a standard way to offer tools to agents |
| Hallucination | A confident answer that is made up |
