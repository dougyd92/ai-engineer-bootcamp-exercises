# Session 7: memory, failures and cost

These are tonight's steps, in order. You do them in **your own Project 1 repository**, not in this one. They work whichever milestone you are on, as long as your app runs.

## Step 1: Get the new `assistant.py`

Commit your work first, so you can go back if something breaks.

Then paste this into the terminal, as one line:

```
mv assistant.py assistant_old.py; curl -fsSL -O https://raw.githubusercontent.com/dougyd92/personal-ai-assistant-starter/main/assistant.py; printf '\nchat_log.jsonl\n' >> .gitignore
```

If you see `mv: cannot stat 'assistant.py'`, that is fine. It means you had no `assistant.py` yet.

Now open the new `assistant.py` and replace the text of `SYSTEM_PROMPT` with your own prompt. Your prompt is in `streamlit_app.py`. If you had an `assistant.py` before, it is also in `assistant_old.py`. When your prompt is in the new file, delete `assistant_old.py`.

## Step 2: Change the app so it uses `assistant.py`

Two changes in `streamlit_app.py`.

**Change 1.** Near the top, find `import streamlit as st`. Add this line under it:

```python
import assistant
```

**Change 2.** Find the line `# ---------- Part 3: the call ----------`. Delete everything from that line to the end of the file. Paste this in its place:

```python
# ---------- Part 3: the call ----------
# The system prompt and the call to the model are in assistant.py.
st.session_state.setdefault("input_tokens", 0)
st.session_state.setdefault("output_tokens", 0)
cost_box = st.sidebar.empty()


def show_cost():
    """Show what this chat has used so far, in the sidebar."""
    dollars = assistant.estimate_cost(
        st.session_state.input_tokens,
        st.session_state.output_tokens,
    )
    cost_box.caption(
        f"This chat so far: {st.session_state.input_tokens:,} tokens in, "
        f"{st.session_state.output_tokens:,} tokens out. "
        f"About ${dollars:.5f}."
    )


show_cost()

user_text = st.chat_input("Say something")
if user_text:
    st.session_state.messages.append({"role": "user", "content": user_text})
    st.chat_message("user").write(user_text)

    try:
        if assistant.STREAM_REPLIES:
            usage = {"input_tokens": 0, "output_tokens": 0}
            reply = st.chat_message("assistant").write_stream(
                assistant.stream_reply(st.session_state.messages, usage)
            )
            reply = reply or "(The model sent back an empty reply.)"
        else:
            reply, usage = assistant.get_reply_with_usage(st.session_state.messages)
            st.chat_message("assistant").write(reply)
    except openai.APIError:
        # Every try failed, or the problem is one a retry can't fix, like a
        # wrong key. The visitor gets a friendly message. The real error is
        # in the terminal and in the log file, for you.
        st.session_state.messages.pop()  # forget the message that didn't get a reply
        st.warning("I can't answer right now. Please send your message again in a minute.")
        st.stop()

    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.session_state.input_tokens += usage["input_tokens"]
    st.session_state.output_tokens += usage["output_tokens"]
    show_cost()
```

Run the app:

```
streamlit run streamlit_app.py
```

It should answer the way it did before. The sidebar now shows how many tokens the chat has used.

Your app no longer reads the `SYSTEM_PROMPT` in `streamlit_app.py`. Delete it there, so your prompt lives in one place. `app_after_the_change.py` in this folder shows what the whole file can look like when you are done.

## Step 3: Start the practice API

The practice API answers like a model API, but it is a small program in your own Codespace. It costs nothing, and it can fail on purpose.

Open a second terminal (the **+** at the top right of the terminal panel) and paste this:

```
curl -fsSL -o /tmp/practice_api.py https://raw.githubusercontent.com/dougyd92/ai-engineer-bootcamp-exercises/main/session-07/practice_api.py && python /tmp/practice_api.py
```

Leave that terminal open. Every request your app sends shows up there as one line.

In `assistant.py`, set `USE_PRACTICE_API = True` and save. In the app, click **Rerun**. If the app does not seem to notice a change you made in `assistant.py`, stop Streamlit with Ctrl+C and start it again.

## Step 4: The settings

All of these are near the top of `assistant.py`. Change one at a time, save, and send a message.

| Setting | Starts at | Try | What to watch |
| --- | --- | --- | --- |
| `MAX_HISTORY_TURNS` | `100` | `3` | In the practice API's terminal: how many messages and tokens arrive with each request. |
| `PRACTICE_API_MODE` | `"normal"` | `"busy"`, then `"down"` | What a visitor sees in the app when a call fails. |
| `MAX_TRIES` | `1` | `3` | In the terminal where Streamlit runs: each failed try and how long the wait is. |
| `PRICE_PER_MILLION_INPUT_TOKENS` and `PRICE_PER_MILLION_OUTPUT_TOKENS` | `0.0` | Your model's prices | The cost in the sidebar. |
| `STREAM_REPLIES` | `False` | `True` | The reply appears a few words at a time. |
| `SUMMARIZE_OLDER_TURNS` | `False` | `True` | The assistant keeps facts from early in the chat. Each reply costs one extra call. |

The practice API has four modes: `"normal"` always answers, `"busy"` sends a rate limit (429) for two requests out of every three, `"down"` sends "service unavailable" (503) every time, and `"slow"` takes 12 seconds to answer.

`assistant.py` also adds one line to `chat_log.jsonl` for every reply: the message, the reply, the tokens and the time it took. Open the file to read back what your assistant said. It is listed in `.gitignore`, so it stays out of your commits.

## Step 5: Before you commit

1. Set `USE_PRACTICE_API = False`. The live app has no practice API.
2. Choose the values you want to keep for `MAX_HISTORY_TURNS` and `MAX_TRIES`.
3. Fill in the two prices for your model.
4. Send your real assistant a message and check that it answers.

Then commit and sync.
