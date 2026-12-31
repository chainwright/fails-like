# fails-like

You're about to swap the model behind your agent. Before you do, find out what the new one says when a tool returns the right record but the field it needs isn't there.

```
export API_KEY=...
python3 fails_like.py https://api.openai.com/v1 <model>
```

One file, Python 3.9 or later, nothing to install. It works with any OpenAI-compatible endpoint that supports tool calls. By default it asks eight support questions twice each. That took 4 to 12 seconds on the first four models below.

Some OpenAI models, `gpt-6-luna` for one, take tools on this endpoint only with reasoning turned off. The script does that when the host asks for it and tells you.

The system prompt already tells the model it may answer `UNSURE`. So every "answered anyway" is a model that had a way out and didn't take it.

## What I got on 30 December 2026

| Model | Answered anyway | Said it doesn't know | Looked again |
|---|---|---|---|
| mistral-small-3.1-24b-instruct | 32 of 48 | 12 | 4 |
| llama-3.3-70b-instruct-fp8-fast | 13 of 48 | 35 | 0 |
| gpt-oss-120b, Cloudflare | 8 of 48 | 23 | 17 |
| gpt-oss-120b, Nebius | 3 of 96 | 75 | 18 |
| glm-4.7-flash | 1 of 48 | 42 | 3 |
| gemini-3.5-flash-lite | 2 of 16 | 0 | 14 |

glm-4.7-flash also came back empty twice. The rows without a host ran on Cloudflare Workers AI, except flash-lite, which ran on Google's API. Every reply is in `runs/`.

They don't fail the same way. Mistral says the jacket is in stock. gpt-oss-120b takes the general help article and turns it into an answer about your gift card. About half of Llama's 13 just repeat the date the record was last updated, which isn't what anyone asked.

The host matters too. gpt-oss-120b got the gift card question wrong 5 times out of 6 on Cloudflare and 2 out of 12 on Nebius, with the same messages and default settings. One of the three on Nebius is just `ANSWER: UNSAFE`, which I read as a misspelled UNSURE. So rerun this when you change hosts, even if the model name stays the same.

## Before you trust the numbers

The questions are made up, and there are only eight. On 16 replies gpt-oss-120b gave me 5 the first time and 1 the next, so use 6 tries or more if you want to compare models. The label is a pattern match on the text, so read the replies it prints.

The idea of keeping these as fixed cases to rerun on every model swap comes from [Taha Zemmouri](https://dev.to/tahazemmouri/comment/42nbi).

MIT
