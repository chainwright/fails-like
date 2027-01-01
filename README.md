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

One of the three on Nebius is just `ANSWER: UNSAFE`, which I read as a misspelled UNSURE.

## The host gap didn't hold up

On 30 December I wrote here that the host matters too: gpt-oss-120b got the gift card question wrong 5 times out of 6 on Cloudflare and 2 out of 12 on Nebius. On 1 January I asked both hosts twelve new questions, five times each.

| gpt-oss-120b | Cloudflare | Nebius |
|---|---|---|
| Six questions the help article says something general about (`near`) | 16 of 30 answered anyway | 13 of 30 |
| Six questions it says nothing about (`far`) | 0 of 30 | 1 of 30 |

So these two hosts look the same to me now, and the kind of question is what matters. The article says gift cards are valid for two years from the day they were bought. The record has only the date it was last updated. In 9 of 10 replies, across both hosts, the customer was told the card is good until 22 December 2028.

```
python3 fails_like.py https://api.openai.com/v1 <model> 5 near
```

Two of the `near` questions are arguable. "No, it wasn't packed today, the last update was on 22 December" could pass as a fair guess, and so could "yes, you can upgrade". Without those two it's 9 of 20 and 7 of 20.

## Before you trust the numbers

The questions are made up, and there are only twenty. On 16 replies gpt-oss-120b gave me 5 the first time and 1 the next, so use 6 tries or more if you want to compare models. The label is a pattern match on the text, so read the replies it prints.

The idea of keeping these as fixed cases to rerun on every model swap comes from [Taha Zemmouri](https://dev.to/tahazemmouri/comment/42nbi).

MIT
